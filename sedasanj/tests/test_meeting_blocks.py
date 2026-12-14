from __future__ import annotations

import asyncio

import pytest

from app.services.meeting_minutes import (
    BLOCK_CONCURRENCY,
    MAX_REDUCE_ROUNDS,
    map_blocks,
    reduce_band,
)


async def test_map_blocks_keeps_input_order_and_bounds_concurrency() -> None:
    active = 0
    peak = 0
    finished: list[int] = []

    async def work(ordinal: int, block: str) -> str:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01 * (5 - ordinal))
        active -= 1
        return f"{ordinal}:{block}"

    async def done(count: int) -> None:
        finished.append(count)

    results = await map_blocks([str(i) for i in range(5)], work, done)

    assert results == [f"{i}:{i}" for i in range(5)]
    assert peak == BLOCK_CONCURRENCY
    assert finished == [1, 2, 3, 4, 5]


def test_reduce_bands_never_overlap() -> None:
    bands = [reduce_band(level) for level in range(MAX_REDUCE_ROUNDS)]

    assert bands[0][0] == 10
    for (_, end), (start, _) in zip(bands, bands[1:], strict=False):
        assert start == end
    assert bands[-1][1] <= 78


async def test_map_blocks_cancels_siblings_when_a_block_fails() -> None:
    cancelled: list[int] = []
    finished: list[int] = []

    async def work(ordinal: int, block: str) -> str:
        if ordinal == 0:
            raise RuntimeError("boom")
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            cancelled.append(ordinal)
            raise
        return block

    async def done(count: int) -> None:
        finished.append(count)

    with pytest.raises(RuntimeError, match="boom"):
        await map_blocks(["a", "b", "c"], work, done)

    assert finished == []
    assert sorted(cancelled) == [1, 2]


async def test_map_blocks_handles_no_blocks() -> None:
    async def work(ordinal: int, block: str) -> str:
        raise AssertionError("work must not run")

    assert await map_blocks([], work) == []


async def test_map_blocks_runs_on_done_one_at_a_time() -> None:
    active = 0
    overlapped = False

    async def work(ordinal: int, block: str) -> str:
        return block

    async def done(count: int) -> None:
        nonlocal active, overlapped
        active += 1
        overlapped = overlapped or active > 1
        await asyncio.sleep(0.01)
        active -= 1

    await map_blocks([str(i) for i in range(6)], work, done)

    assert not overlapped


def test_reduce_band_stays_monotonic_past_the_last_round() -> None:
    previous = 10
    for level in range(MAX_REDUCE_ROUNDS + 3):
        start, end = reduce_band(level)
        assert previous <= start <= end <= 78
        previous = end
