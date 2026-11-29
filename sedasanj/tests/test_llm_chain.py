from __future__ import annotations

import json

import pytest

from app.services.llm_chain import (
    ChainExhausted,
    ChainStep,
    capability_chain,
    deadline_after,
    fallback_step,
    ordered_steps,
    parse_chain,
    should_fallback,
    step_budget,
)
from app.services.provider_errors import ProviderError


def test_parse_chain_keeps_order_and_drops_duplicates() -> None:
    raw = json.dumps(
        [
            {"provider": "ninerouter_direct", "model": "Claude-free-opencode"},
            {"provider": "bifrost_direct", "model": "openai/gpt-4o-mini"},
            {"provider": "bifrost_direct", "model": "openai/gpt-4o-mini"},
            {"provider": "bogus", "model": "x"},
        ]
    )
    assert parse_chain(raw) == [
        ChainStep("ninerouter_direct", "Claude-free-opencode"),
        ChainStep("bifrost_direct", "openai/gpt-4o-mini"),
    ]


def test_parse_chain_is_capped_at_three_steps() -> None:
    raw = json.dumps([{"provider": "aiservice"}] * 5 + [{"provider": "bifrost_direct"}])
    assert len(parse_chain(raw)) <= 3
    assert parse_chain("[{") == []
    assert parse_chain(None) == []


def test_chain_falls_back_to_the_selected_provider() -> None:
    values = {
        "analysis_provider": "bifrost_direct",
        "bifrost_analysis_model": "openai/gpt-4o-mini",
    }
    assert capability_chain(values, "analysis") == [
        ChainStep("bifrost_direct", "openai/gpt-4o-mini")
    ]


def test_chain_prefers_stored_steps_over_the_provider_field() -> None:
    values = {
        "analysis_provider": "aiservice",
        "analysis_chain": json.dumps([{"provider": "bifrost_direct", "model": "openai/gpt-4o"}]),
    }
    assert capability_chain(values, "analysis")[0].provider == "bifrost_direct"


def test_correction_step_uses_the_first_priority_model() -> None:
    step = fallback_step(
        {
            "correction_provider": "ninerouter_direct",
            "ninerouter_correction_models": json.dumps(["a", "b"]),
        },
        "correction",
    )
    assert step == ChainStep("ninerouter_direct", "a")


def test_local_step_runs_in_the_queue() -> None:
    step = fallback_step({"analysis_provider": "aiservice"}, "analysis")
    assert step.mode == "durable"
    assert ChainStep("bifrost_direct", "openai/gpt-4o").mode == "sync"


def test_ordered_steps_resumes_at_a_pinned_provider() -> None:
    values = {
        "analysis_chain": json.dumps(
            [
                {"provider": "ninerouter_direct", "model": "m1"},
                {"provider": "bifrost_direct", "model": "m2"},
                {"provider": "aiservice"},
            ]
        )
    }
    assert [step.provider for step in ordered_steps(values, "analysis")] == [
        "ninerouter_direct",
        "bifrost_direct",
        "aiservice",
    ]
    assert [step.provider for step in ordered_steps(
        values, "analysis", resume_from="bifrost_direct"
    )] == ["bifrost_direct", "aiservice"]
    # An unknown pin always restarts from the primary step.
    assert ordered_steps(values, "analysis", resume_from="aiservice")[-1].provider == "aiservice"


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ProviderError("ninerouter_unreachable", "boom"), True),
        (ProviderError("ninerouter_quota", "no credit", retryable=False), True),
        (ProviderError("invalid_request", "bad"), False),
        (ProviderError("ninerouter_model_missing", "no model", retryable=False), True),
        (ProviderError("llm_provider_response", "empty", retryable=False), True),
        (ProviderError("llm_provider_response", "cut", stop_reason="length"), False),
        (TimeoutError("slow"), True),
        (ConnectionError("refused"), True),
        (RuntimeError("llm json invalid after repair: …"), True),
        (RuntimeError("something else"), False),
        (ChainExhausted("analysis", []), False),
    ],
)
def test_should_fallback_matrix(error: BaseException, expected: bool) -> None:
    assert should_fallback(error) is expected


def test_budget_shrinks_as_the_deadline_approaches() -> None:
    now = 1000.0
    deadline = deadline_after(180, now=now)
    assert deadline == pytest.approx(now + 120)
    assert step_budget(deadline, 2, now=now) == pytest.approx(60)
    assert step_budget(deadline, 1, now=now + 100) == pytest.approx(20)
    with pytest.raises(TimeoutError):
        step_budget(deadline, 1, now=now + 500)


def test_chain_exhausted_names_every_attempt() -> None:
    error = ChainExhausted(
        "analysis",
        [
            {"provider": "ninerouter_direct", "label": "9Router", "detail": "timeout"},
            {"provider": "bifrost_direct", "label": "Bifrost", "detail": "503"},
        ],
    )
    assert error.code == "llm_chain_exhausted"
    assert "9Router، Bifrost" in str(error)
    assert "503" in str(error)
