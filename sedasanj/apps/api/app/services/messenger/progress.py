"""One status message per turn, rewritten in place while the assistant works.

A chat is a conversation, not a log: without editing, every stage would become another bubble and
the answer would drown in "still working" lines. The reporter keeps a single message, edits it as
the turn advances, and degrades to throttled sends on platforms that reject edits.

Nothing here may raise. Progress is cosmetic: a refused edit or a dead network must leave the turn
running and the answer unsent-but-deliverable, never abort it.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from app.services.messenger.base import MessengerBot, SendResult

logger = logging.getLogger(__name__)

# One rewrite per stage is enough to look alive. Faster only burns the platform's rate limit and
# gives the reader nothing: stages do not change that quickly.
MIN_INTERVAL_SECONDS = 2.5
# After the first rejected edit the platform is treated as edit-less. Each later stage may still
# send one plain message, but a turn has few stages, so the stack stays short and bounded.
FALLBACK_SENDS = 4


class TurnProgress:
    """The single status bubble of one bot turn."""

    def __init__(
        self,
        bot: MessengerBot,
        chat_id: str,
        *,
        min_interval: float = MIN_INTERVAL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._bot = bot
        self._chat_id = chat_id
        self._min_interval = min_interval
        self._clock = clock
        self._message_id: str | None = None
        self._last_text = ""
        self._last_at = 0.0
        self._edits_ok = True
        self._fallback_left = FALLBACK_SENDS

    @property
    def message_id(self) -> str | None:
        return self._message_id

    async def start(self, text: str) -> None:
        """Send the first status line. Later stages edit this message."""
        await self._show(text, force=True)

    async def update(self, text: str) -> None:
        """Show a stage, unless it is a repeat or arrives too soon after the last rewrite."""
        await self._show(text, force=False)

    async def finish(self, text: str) -> None:
        """Show the last stage even if it arrives inside the throttle window."""
        await self._show(text, force=True)

    async def try_replace(self, text: str) -> bool:
        """Edit the status message into the final answer. False means: send it normally.

        Reusing the bubble is what keeps a one-message answer from leaving a stale
        "در حال آماده‌سازی پاسخ…" line above it.
        """
        if self._message_id is None or not self._edits_ok:
            return False
        result = await self._edit(text)
        if not result.ok:
            self._edits_ok = False
            self._log_fallback(result)
            return False
        self._message_id = None
        self._remember(text, self._clock())
        return True

    async def _show(self, text: str, *, force: bool) -> None:
        if not text or text == self._last_text:
            return
        now = self._clock()
        if not force and now - self._last_at < self._min_interval:
            return
        if self._message_id is not None and self._edits_ok:
            result = await self._edit(text)
            if result.ok:
                self._remember(text, now)
                return
            self._edits_ok = False
            self._log_fallback(result)
        if self._message_id is None:
            await self._send(text, now)
        elif self._fallback_left > 0 and (force or now - self._last_at >= self._min_interval):
            self._fallback_left -= 1
            await self._send(text, now)

    async def _send(self, text: str, now: float) -> None:
        try:
            result = await self._bot.send_text(self._chat_id, text)
        except Exception:  # noqa: BLE001 - progress must never fail the turn
            logger.warning(
                "messenger progress send raised",
                extra={
                    "extra_fields": {
                        "code": "messenger_progress_send_failed",
                        "platform": self._bot.platform,
                    }
                },
            )
            return
        if not result.ok:
            logger.info(
                "messenger progress send rejected",
                extra={
                    "extra_fields": {
                        "code": "messenger_progress_send_failed",
                        "platform": self._bot.platform,
                        "reason": result.reason,
                    }
                },
            )
            return
        if result.message_id:
            self._message_id = result.message_id
        self._remember(text, now)

    async def _edit(self, text: str) -> SendResult:
        try:
            return await self._bot.edit_text(self._chat_id, self._message_id or "", text)
        except Exception:  # noqa: BLE001 - a rejected edit is a fallback, not an error
            return SendResult(False, "failed", detail="edit raised")

    def _remember(self, text: str, now: float) -> None:
        self._last_text = text
        self._last_at = now

    def _log_fallback(self, result: SendResult) -> None:
        # No chat id: the log standard keeps chat identifiers out of plain fields, and the
        # platform plus the reason are what an operator acts on.
        logger.info(
            "messenger progress edit rejected; falling back to sends",
            extra={
                "extra_fields": {
                    "code": "messenger_progress_edit_failed",
                    "platform": self._bot.platform,
                    "reason": result.reason,
                }
            },
        )


def progress_for(bot: MessengerBot | None, chat_id: str) -> TurnProgress | None:
    """A reporter for a usable adapter, or None when the platform is disabled here."""
    return TurnProgress(bot, chat_id) if bot is not None else None


__all__ = [
    "FALLBACK_SENDS",
    "MIN_INTERVAL_SECONDS",
    "TurnProgress",
    "progress_for",
]
