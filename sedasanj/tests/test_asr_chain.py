"""The ASR engine chain: fall back to the next provider only when the failure is theirs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from app.services.llm_chain import ChainStep
from app.services.provider_errors import ProviderError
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


def _builder_from(engines: list[AsrEngine]):
    async def build(step: ChainStep) -> AsrEngine:
        return engines.pop(0)

    return build


def test_invalid_request_is_not_retried_on_another_provider() -> None:
    assert should_fallback_asr(ProviderError("invalid_request", "بدنهٔ نامعتبر")) is False
    assert should_fallback_asr(ProviderError("gateway_unreachable", "قطعی")) is True
    assert should_fallback_asr(ProviderError("asr_no_speech", "سکوت")) is False
