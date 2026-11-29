"""The analysis chain must spend a second provider only when a retry could help."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.services.llm_chain import ChainStep
from app.services.provider_errors import ProviderError
from worker_llm.main import _run_chain, deadline_after

pytestmark = pytest.mark.asyncio

_ANSWER = SimpleNamespace(summary="ok")


def _steps(*providers: str) -> list[ChainStep]:
    return [
        ChainStep(provider=provider, model=("openai/gpt-4o-mini" if "bifrost" in provider else "m"))
        for provider in providers
    ]


async def test_chain_stops_at_the_first_answering_step() -> None:
    calls: list[str] = []

    async def run_step(step: ChainStep, budget: float) -> tuple[Any, str]:
        calls.append(step.provider)
        return _ANSWER, "raw"

    outcome = await _run_chain(
        _steps("ninerouter_direct", "bifrost_direct"),
        deadline=deadline_after(600),
        run_step=run_step,
        on_failure=_never,
    )

    assert calls == ["ninerouter_direct"]
    assert outcome.step is not None and outcome.step.provider == "ninerouter_direct"
    assert outcome.result is _ANSWER and outcome.raw == "raw"
    assert outcome.attempts == []


async def test_chain_moves_to_the_fallback_after_a_gateway_failure() -> None:
    calls: list[str] = []
    recorded: list[list[dict[str, object]]] = []

    async def run_step(step: ChainStep, budget: float) -> tuple[Any, str]:
        calls.append(step.provider)
        if step.provider == "ninerouter_direct":
            raise ProviderError("gateway_unreachable", "اتصال برقرار نشد", retryable=True)
        return _ANSWER, "raw"

    async def on_failure(step: ChainStep, attempts: list[dict[str, object]]) -> None:
        recorded.append(attempts)

    outcome = await _run_chain(
        _steps("ninerouter_direct", "bifrost_direct"),
        deadline=deadline_after(600),
        run_step=run_step,
        on_failure=on_failure,
    )

    assert calls == ["ninerouter_direct", "bifrost_direct"]
    assert outcome.step is not None and outcome.step.provider == "bifrost_direct"
    assert [step["provider"] for step in recorded[0]] == ["ninerouter_direct"]
    assert recorded[0][0]["code"] == "gateway_unreachable"
    assert recorded[0][0]["mode"] == "sync"


async def test_chain_does_not_spend_a_second_provider_on_an_invalid_request() -> None:
    calls: list[str] = []

    async def run_step(step: ChainStep, budget: float) -> tuple[Any, str]:
        calls.append(step.provider)
        raise ProviderError("invalid_request", "درخواست نامعتبر است", retryable=False)

    with pytest.raises(ProviderError) as excinfo:
        await _run_chain(
            _steps("ninerouter_direct", "bifrost_direct"),
            deadline=deadline_after(600),
            run_step=run_step,
            on_failure=_never,
        )

    assert excinfo.value.code == "invalid_request"
    assert calls == ["ninerouter_direct"]


async def test_chain_raises_the_last_error_when_every_step_fails() -> None:
    calls: list[str] = []

    async def run_step(step: ChainStep, budget: float) -> tuple[Any, str]:
        calls.append(step.provider)
        raise TimeoutError("زمان پاسخ تمام شد")

    with pytest.raises(TimeoutError):
        await _run_chain(
            _steps("ninerouter_direct", "bifrost_direct"),
            deadline=deadline_after(600),
            run_step=run_step,
            on_failure=_never,
        )

    assert calls == ["ninerouter_direct", "bifrost_direct"]


async def test_durable_step_hands_over_without_calling_the_provider() -> None:
    calls: list[str] = []

    async def run_step(step: ChainStep, budget: float) -> tuple[Any, str]:
        calls.append(step.provider)
        return _ANSWER, "raw"

    outcome = await _run_chain(
        _steps("aiservice"),
        deadline=deadline_after(600),
        run_step=run_step,
        on_failure=_never,
    )

    assert calls == []
    assert outcome.durable is True
    assert outcome.step is not None and outcome.step.provider == "aiservice"
    assert outcome.result is None


async def _never(step: ChainStep, attempts: list[dict[str, object]]) -> None:
    return None
