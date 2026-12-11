"""Back-to-back messages: the newest arrival wins, regardless of which job started first."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.services.messenger.turns import KEY_TTL_SECONDS, ChatTurns


class _ZSetRedis:
    """The sorted-set surface `ChatTurns` uses, with Redis's ordering semantics."""

    def __init__(self) -> None:
        self.sets: dict[str, dict[str, float]] = {}
        self.ttl: dict[str, int] = {}

    async def zadd(self, key: str, mapping: dict[str, float]) -> None:
        self.sets.setdefault(key, {}).update(mapping)

    async def zremrangebyrank(self, key: str, start: int, end: int) -> None:
        ordered = sorted(self.sets.get(key, {}).items(), key=lambda item: item[1])
        for member, _score in ordered[start : end + 1 if end != -1 else None]:
            del self.sets[key][member]

    async def expire(self, key: str, seconds: int) -> None:
        self.ttl[key] = seconds

    async def zrevrange(self, key: str, start: int, end: int, withscores: bool = False):
        ordered = sorted(self.sets.get(key, {}).items(), key=lambda item: item[1], reverse=True)
        window = ordered[start : end + 1]
        return window if withscores else [member for member, _score in window]


class _BrokenRedis:
    async def zadd(self, *_args, **_kwargs):
        raise ConnectionError("down")

    async def zremrangebyrank(self, *_args, **_kwargs):
        raise ConnectionError("down")

    async def expire(self, *_args, **_kwargs):
        raise ConnectionError("down")

    async def zrevrange(self, *_args, **_kwargs):
        raise ConnectionError("down")


_BOT = uuid4()


def _turn(redis, received_at: datetime, *, chat_id: str = "c-1") -> ChatTurns:
    return ChatTurns(
        redis,
        platform="telegram",
        bot_id=_BOT,
        chat_id=chat_id,
        ledger_id=uuid4(),
        received_at=received_at,
    )


def _at(offset_ms: int) -> datetime:
    return datetime(2026, 12, 11, 12, 0, tzinfo=UTC) + timedelta(milliseconds=offset_ms)


@pytest.mark.asyncio
async def test_a_later_message_supersedes_an_earlier_one() -> None:
    redis = _ZSetRedis()
    older, newer = _turn(redis, _at(0)), _turn(redis, _at(500))
    await older.register()
    await newer.register()

    assert await older.superseded() is True
    assert await newer.superseded() is False


@pytest.mark.asyncio
async def test_arrival_time_wins_even_when_jobs_start_out_of_order() -> None:
    """ARQ may run the newer job first; the older one must still yield when it finally runs."""
    redis = _ZSetRedis()
    older, newer = _turn(redis, _at(0)), _turn(redis, _at(500))
    await newer.register()
    await older.register()

    assert await older.superseded() is True
    assert await newer.superseded() is False


@pytest.mark.asyncio
async def test_two_messages_at_the_same_instant_do_not_cancel_each_other() -> None:
    redis = _ZSetRedis()
    first, second = _turn(redis, _at(0)), _turn(redis, _at(0))
    await first.register()
    await second.register()

    assert await first.superseded() is False
    assert await second.superseded() is False


@pytest.mark.asyncio
async def test_chats_do_not_see_each_other() -> None:
    redis = _ZSetRedis()
    mine, other = _turn(redis, _at(0)), _turn(redis, _at(500), chat_id="c-2")
    await mine.register()
    await other.register()

    assert await mine.superseded() is False


@pytest.mark.asyncio
async def test_the_registry_expires_and_keeps_only_the_newest_five() -> None:
    redis = _ZSetRedis()
    turns = [_turn(redis, _at(index)) for index in range(8)]
    for turn in turns:
        await turn.register()

    key = next(iter(redis.sets))
    assert len(redis.sets[key]) == 5
    assert redis.ttl[key] == KEY_TTL_SECONDS


@pytest.mark.asyncio
async def test_a_broken_registry_never_cancels_and_never_raises() -> None:
    turn = _turn(_BrokenRedis(), _at(0))
    await turn.register()  # logged, not raised
    assert await turn.superseded() is False
