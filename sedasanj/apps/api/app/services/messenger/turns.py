"""Which turn owns a chat right now, shared across workers through Redis.

Bot messages arrive back-to-back: a user sends a second question while the first is still being
answered. The web assistant cancels the running answer and starts the new one; a bot has no client
to press "stop", so the newest message cancels the older turns itself.

Ordering comes from the webhook's `received_at`, not from job start order: ARQ may start the jobs
out of order, but the message that arrived last must win. Every turn registers itself in one
per-chat sorted set and stops at its next checkpoint when a newer member exists. The per-chat
advisory lock in `conversation_for` already serialises the database work, so no second lock is
kept here.

Coordination is best effort: if Redis misbehaves the turn keeps its old, sequential behaviour
rather than failing an answer the user is waiting for.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)

# A chat with no message for half an hour has no turn worth cancelling; the key expires then.
KEY_TTL_SECONDS = 1800


class ChatTurns:
    """The newest message seen in one chat, and whether this turn is still it."""

    def __init__(
        self,
        redis: Any,
        *,
        platform: str,
        bot_id: UUID | str,
        chat_id: str,
        ledger_id: UUID,
        received_at: datetime,
    ) -> None:
        self._redis = redis
        self._ledger = str(ledger_id)
        # Microseconds, so two messages a millisecond apart still order correctly. `timestamp()`
        # of an aware datetime is exact enough for this; the value is only ever compared.
        self._ts = int(received_at.timestamp() * 1_000_000)
        self._key = f"messenger:turn-latest:{platform}:{bot_id}:{chat_id}"

    async def register(self) -> None:
        """Record this message as a candidate for newest. Older jobs may run later; the score
        (arrival time), not the insertion order, decides."""
        try:
            await self._redis.zadd(self._key, {self._ledger: self._ts})
            # Keep the five newest: an always-busy chat would otherwise grow this set for the
            # whole TTL. Five is more than any out-of-order ARQ window needs.
            await self._redis.zremrangebyrank(self._key, 0, -6)
            await self._redis.expire(self._key, KEY_TTL_SECONDS)
        except Exception:  # noqa: BLE001 - coordination must never fail a turn
            logger.warning(
                "messenger turn registry unavailable",
                extra={"extra_fields": {"code": "messenger_turn_registry_unavailable"}},
            )

    async def superseded(self) -> bool:
        """Whether a message that arrived later than this one is already registered."""
        try:
            newest = await self._redis.zrevrange(self._key, 0, 0, withscores=True)
        except Exception:  # noqa: BLE001 - never cancel on an unreadable registry
            return False
        if not newest:
            return False
        member, score = newest[0]
        if isinstance(member, bytes):
            member = member.decode()
        # Strictly newer: a tie is two views of the same instant and both may run.
        return member != self._ledger and int(score) > self._ts


__all__ = ["ChatTurns", "KEY_TTL_SECONDS"]
