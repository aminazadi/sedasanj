"""The ASR engine chain: fall back to the next provider only when the failure is theirs."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.config import Settings
from app.services.llm_chain import ChainStep, ordered_steps
from app.services.provider_errors import ProviderError
from worker_asr import main
from worker_asr.engine import AsrEngine, AsrSegment, ChainedAsrEngine, should_fallback_asr


class _Engine(AsrEngine):
    def __init__(self, name: str, result: list[AsrSegment] | BaseException) -> None:
        self.model_name = name
        self.model_version = "v1"
        self._result = result
        self.calls = 0

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        self.calls += 1
        if isinstance(self._result, BaseException):
            raise self._result
        return self._result


def _segment(text: str) -> AsrSegment:
    return AsrSegment(t_start_ms=0, t_end_ms=1_000, text=text)


def _steps(*providers: str) -> list[ChainStep]:
    return [ChainStep(provider=provider) for provider in providers]


async def _run(primary: AsrEngine, steps: list[ChainStep], built: list[AsrEngine]) -> Any:
    async def builder(step: ChainStep) -> AsrEngine:
        engine = built.pop(0)
        return engine

    chained = ChainedAsrEngine(primary, steps, builder)
    return await chained.transcribe(Path("call.wav"))


@pytest.mark.asyncio
async def test_primary_success_never_builds_a_fallback() -> None:
    primary = _Engine("local", [_segment("سلام")])
    chained = ChainedAsrEngine(primary, _steps("aiservice", "ninerouter_direct"), _no_builder)

    rows = await chained.transcribe(Path("call.wav"))

    assert [row.text for row in rows] == ["سلام"]
    assert chained.attempts == []


async def _no_builder(step: ChainStep) -> AsrEngine:  # pragma: no cover - must not run
    raise AssertionError(f"unexpected fallback to {step.provider}")


@pytest.mark.asyncio
async def test_gateway_failure_falls_back_to_the_next_step() -> None:
    primary = _Engine("local", ProviderError("gateway_unreachable", "9Router پاسخ نداد"))
    fallback = _Engine("bifrost", [_segment("متن دوم")])

    steps = _steps("aiservice", "ninerouter_direct", "bifrost_direct")
    rows = await _run(primary, steps, [fallback])

    assert [row.text for row in rows] == ["متن دوم"]
    assert fallback.calls == 1


@pytest.mark.asyncio
async def test_silent_recording_does_not_spend_a_second_provider() -> None:
    primary = _Engine("local", ProviderError("asr_no_speech", "گفتاری تشخیص داده نشد"))
    built: list[AsrEngine] = [_Engine("bifrost", [_segment("نباید اجرا شود")])]

    with pytest.raises(ProviderError):
        await _run(primary, _steps("aiservice", "bifrost_direct"), built)

    assert built  # the fallback engine was never built


@pytest.mark.asyncio
async def test_every_step_failing_raises_the_last_error() -> None:
    primary = _Engine("local", ProviderError("gateway_unreachable", "اول"))
    second = _Engine("9router", ProviderError("gateway_unreachable", "دوم"))
    third = _Engine("bifrost", TimeoutError("سوم"))

    with pytest.raises(TimeoutError):
        steps = _steps("aiservice", "ninerouter_direct", "bifrost_direct")
        await _run(primary, steps, [second, third])


@pytest.mark.asyncio
async def test_attempts_record_every_failed_provider() -> None:
    primary = _Engine("local", ProviderError("gateway_unreachable", "اول"))
    second = _Engine("9router", ProviderError("quota_exceeded", "دوم"))
    third = _Engine("bifrost", [_segment("سوم")])
    chained = ChainedAsrEngine(
        primary,
        _steps("aiservice", "ninerouter_direct", "bifrost_direct"),
        _builder_from([second, third]),
    )

    await chained.transcribe(Path("call.wav"))

    assert [row["code"] for row in chained.attempts] == ["gateway_unreachable", "quota_exceeded"]


async def test_failure_to_build_a_fallback_still_allows_the_last_step() -> None:
    primary = _Engine("local", ProviderError("gateway_unreachable", "First provider is down"))
    last = _Engine("bifrost", [_segment("آخرین مسیر")])
    builder = AsyncMock(side_effect=[ProviderError("ninerouter_configuration", "No key"), last])
    chain = ChainedAsrEngine(
        primary, _steps("aiservice", "ninerouter_direct", "bifrost_direct"), builder
    )

    rows = await chain.transcribe(Path("call.wav"))

    assert rows[0].text == "آخرین مسیر"
    assert [attempt["provider"] for attempt in chain.attempts] == ["aiservice", "ninerouter_direct"]


def _builder_from(engines: list[AsrEngine]):
    async def build(step: ChainStep) -> AsrEngine:
        return engines.pop(0)

    return build


def test_invalid_request_is_not_retried_on_another_provider() -> None:
    assert should_fallback_asr(ProviderError("invalid_request", "بدنهٔ نامعتبر")) is False
    assert should_fallback_asr(ProviderError("gateway_unreachable", "قطعی")) is True
    assert should_fallback_asr(ProviderError("asr_no_speech", "سکوت")) is False


# --- the configured first step is the one the worker builds ---------------------------------


def _runtime(provider: str) -> Settings:
    return Settings(
        asr_engine="whisper",
        whisper_model="gateway-asr",
        active_ai_provider=provider,
    )


async def _job_engine(
    monkeypatch: pytest.MonkeyPatch,
    steps: list[ChainStep],
    pinned: str | None,
    *,
    unavailable: str | None = None,
):
    """Run ``_engine_for_job`` against a configured chain, without a database."""
    built: list[Settings] = []
    values = {"asr_chain": json.dumps([{"provider": s.provider, "model": s.model} for s in steps])}

    async def chain(session: object, resume_from: str | None = None) -> list[ChainStep]:
        return ordered_steps(values, "asr", resume_from=resume_from)

    async def resolve(session: object, **kwargs: object) -> Settings:
        provider = str(kwargs["provider_override"])
        if provider == unavailable:
            raise ProviderError("ninerouter_model_missing", "No model", retryable=False)
        return _runtime(provider)

    @asynccontextmanager
    async def session_scope(*args: object, **kwargs: object):
        yield object()

    def build(settings: Settings) -> _Engine:
        built.append(settings)
        result = (
            ProviderError("asr_provider_credit", "First provider has no credit", retryable=False)
            if settings.active_ai_provider == "ninerouter_direct"
            else [_segment("متن مسیر پشتیبان")]
        )
        return _Engine(settings.whisper_model, result)

    monkeypatch.setattr(main, "_asr_chain_steps", chain)
    monkeypatch.setattr(main, "resolve_provider_settings", resolve)
    monkeypatch.setattr(main, "build_engine", build)
    monkeypatch.setattr(main, "session_scope", session_scope)
    engine, _preprocessing, _used = await main._engine_for_job(
        {},
        object(),
        pinned,
        None,
        None,  # type: ignore[arg-type]
    )
    return engine, built


async def test_the_first_configured_step_runs_first(monkeypatch: pytest.MonkeyPatch) -> None:
    # The job's provider snapshot used to build the primary engine, so a chain whose first
    # step was a gateway ran the local engine instead and silently skipped that gateway.
    steps = [
        ChainStep(provider="ninerouter_direct", model="openai/whisper-1"),
        ChainStep(provider="bifrost_direct", model="openai/whisper-1"),
    ]

    engine, built = await _job_engine(monkeypatch, steps, "aiservice")

    assert [settings.active_ai_provider for settings in built] == ["ninerouter_direct"]
    assert isinstance(engine, main.ChainedAsrEngine)

    rows = await engine.transcribe(Path("call.wav"))

    assert rows[0].text == "متن مسیر پشتیبان"
    assert rows[0].metadata == {"asr_model": "openai/whisper-1"}
    assert [settings.active_ai_provider for settings in built] == [
        "ninerouter_direct",
        "bifrost_direct",
    ]
    assert [attempt["provider"] for attempt in engine.attempts] == ["ninerouter_direct"]


async def test_invalid_primary_configuration_allows_another_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    steps = _steps("ninerouter_direct", "bifrost_direct")
    engine, built = await _job_engine(monkeypatch, steps, None, unavailable="ninerouter_direct")

    assert (await engine.transcribe(Path("call.wav")))[0].text == "متن مسیر پشتیبان"
    assert [settings.active_ai_provider for settings in built] == ["bifrost_direct"]


async def test_a_retranscription_resumes_at_the_provider_it_was_queued_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    steps = [
        ChainStep(provider="aiservice"),
        ChainStep(provider="bifrost_direct", model="openai/whisper-1"),
    ]

    engine, built = await _job_engine(monkeypatch, steps, "bifrost_direct")

    assert [settings.active_ai_provider for settings in built] == ["bifrost_direct"]
    assert not isinstance(engine, main.ChainedAsrEngine)


async def test_a_stale_aiservice_snapshot_does_not_pin_the_chain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Every job row carries asr_ai_provider="aiservice" by default; that snapshot must not
    # outrank the configured chain, or the admin's primary gateway never runs.
    steps = [ChainStep(provider="bifrost_direct", model="openai/whisper-1")]

    _engine, built = await _job_engine(monkeypatch, steps, "aiservice")

    assert [settings.active_ai_provider for settings in built] == ["bifrost_direct"]


def test_a_gateway_step_never_runs_the_aiservice_snapshot_model() -> None:
    gateway = ChainStep(provider="ninerouter_direct")
    assert main._step_model(gateway, "asr-snapshot", legacy=True) == ""
    # The AISERVICE path has no per-provider model, so the queued snapshot still applies.
    assert main._step_model(ChainStep(provider="aiservice"), "asr-snapshot", legacy=True) == (
        "asr-snapshot"
    )
    assert main._step_model(ChainStep(provider="aiservice"), "asr-snapshot", legacy=False) == ""
    assert main._step_model(ChainStep(provider="aiservice", model="chosen"), None, legacy=True) == (
        "chosen"
    )
