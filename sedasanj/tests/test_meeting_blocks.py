from __future__ import annotations

import asyncio

from app.services.meeting_minutes import BLOCK_CONCURRENCY, map_blocks, reduce_band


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
    bands = [reduce_band(level) for level in range(3)]

    assert bands[0][0] == 10
    for (_, end), (start, _) in zip(bands, bands[1:], strict=False):
        assert start == end
    assert bands[-1][1] <= 78
