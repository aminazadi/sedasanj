"""Correction requests must fit the model's output ceiling.

A long call asks the model to repeat its whole transcript back as JSON. When that body
does not fit ``max_tokens`` the provider cuts the answer, which used to fail the model
and then the call. The fix bisects the segment list; these tests pin both the split and
the last resort for a single segment that is still too large.
"""

from __future__ import annotations

from typing import Any

import pytest

from app.config import Settings
from app.services import transcript_corrections as tc
from app.services.provider_errors import ProviderError


def _segments(count: int, chars: int) -> list[dict[str, Any]]:
    return [{"id": str(index), "text": "ا" * chars} for index in range(count)]


def _answer(batch: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "segments": [
            {"id": row["id"], "corrected_text": f"{row['text']}!", "uncertain": False}
            for row in batch
        ],
        "uncertain_items": [],
    }


def test_output_budget_has_a_floor_above_the_llm_default() -> None:
    # The default llm_max_tokens (1200) cannot hold a long correction answer; the
    # correction path gets a floor of 4096 and never exceeds the truncation ceiling.
    runtime = Settings(environment="development", llm_max_tokens=1200)
    assert tc.correction_output_budget(runtime) == 4096
    bigger = Settings(environment="development", llm_max_tokens=8192)
    assert tc.correction_output_budget(bigger) == tc.TRUNCATION_RETRY_CAP


@pytest.mark.asyncio
async def test_long_batch_is_split_into_requests_that_fit() -> None:
    segments = _segments(40, 400)
    batches: list[list[int]] = []

    async def ask(batch: list[dict[str, Any]]) -> dict[str, Any]:
        batches.append([row["id"] for row in batch])
        return _answer(batch)

    result = await tc._complete_in_batches(segments, budget=2000, ask=ask)  # noqa: SLF001

    assert [row["id"] for row in result["segments"]] == [str(index) for index in range(40)]
    assert [row["corrected_text"] for row in result["segments"]] == [
        f"{row['text']}!" for row in segments
    ]
    assert all(len(batch) < 40 for batch in batches)
    assert sum(len(batch) for batch in batches) == 40


@pytest.mark.asyncio
async def test_a_cut_batch_is_bisected_instead_of_failing_the_call() -> None:
    segments = _segments(4, 20)
    sizes: list[int] = []

    async def ask(batch: list[dict[str, Any]]) -> dict[str, Any]:
        sizes.append(len(batch))
        if len(batch) > 2:
            raise ProviderError(
                "llm_provider_response",
                "پاسخ مدل به‌دلیل محدودیت خروجی کامل نشد.",
                retryable=False,
                stop_reason="length",
            )
        return _answer(batch)

    result = await tc._complete_in_batches(segments, budget=100_000, ask=ask)  # noqa: SLF001

    assert sizes[0] == 4
    assert sorted(sizes[1:]) == [2, 2]
    assert [row["id"] for row in result["segments"]] == ["0", "1", "2", "3"]


@pytest.mark.asyncio
async def test_one_oversized_segment_keeps_its_source_text_flagged() -> None:
    segments = _segments(1, 30)

    async def ask(_batch: list[dict[str, Any]]) -> dict[str, Any]:
        raise ProviderError(
            "llm_provider_response",
            "پاسخ مدل به‌دلیل محدودیت خروجی کامل نشد.",
            retryable=False,
            stop_reason="length",
        )

    result = await tc._complete_in_batches(segments, budget=10, ask=ask)  # noqa: SLF001

    assert result["normalized_from"] == "source_text"
    assert result["segments"] == [{"id": "0", "corrected_text": "ا" * 30, "uncertain": True}]
    assert result["uncertain_items"][0]["segment_id"] == "0"


@pytest.mark.asyncio
async def test_other_provider_errors_are_not_swallowed() -> None:
    segments = _segments(2, 10)

    async def ask(_batch: list[dict[str, Any]]) -> dict[str, Any]:
        raise ProviderError("llm_provider_timeout", "timeout", retryable=True)

    with pytest.raises(ProviderError) as caught:
        await tc._complete_in_batches(segments, budget=100_000, ask=ask)  # noqa: SLF001
    assert caught.value.code == "llm_provider_timeout"


def test_merged_output_validates_against_the_source() -> None:
    segments = _segments(6, 10)
    merged = tc._merge_results([_answer(segments[:3]), _answer(segments[3:])])  # noqa: SLF001
    validated, uncertain = tc.validate_result(segments, merged, max_uncertain_ratio=0.5)
    assert [row["id"] for row in validated] == ["0", "1", "2", "3", "4", "5"]
    assert uncertain == []
    assert merged["validation_metrics"]["uncertain_ratio"] == 0
