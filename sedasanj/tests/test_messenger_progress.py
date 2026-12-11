"""The status bubble: one message, edited, throttled, and never allowed to fail a turn."""

from __future__ import annotations

import pytest

from app.services.messenger.base import SendResult
from app.services.messenger.progress import FALLBACK_SENDS, TurnProgress


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def tick(self, seconds: float = 3.0) -> None:
        self.now += seconds


class _Bot:
    platform = "telegram"

    def __init__(self, *, send_ok: bool = True, edit_ok: bool = True) -> None:
        self.sent: list[tuple[str, str]] = []
        self.edited: list[tuple[str, str, str]] = []
        self.send_ok = send_ok
        self.edit_ok = edit_ok
        self._next = 0

    async def send_text(self, chat_id: str, text: str) -> SendResult:
        self.sent.append((chat_id, text))
        if not self.send_ok:
            return SendResult(False, "failed")
        self._next += 1
        return SendResult(True, message_id=str(self._next))

    async def edit_text(self, chat_id: str, message_id: str, text: str) -> SendResult:
        self.edited.append((chat_id, message_id, text))
        return SendResult(self.edit_ok)


@pytest.mark.asyncio
async def test_the_first_stage_is_sent_and_later_stages_edit_the_same_message() -> None:
    bot, clock = _Bot(), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)

    await progress.start("در حال بررسی درخواست…")
    clock.tick()
    await progress.update("در حال تحلیل سؤال…")
    clock.tick()
    await progress.update("در حال آماده‌سازی پاسخ…")

    assert bot.sent == [("c-1", "در حال بررسی درخواست…")]
    assert [text for _, _, text in bot.edited] == ["در حال تحلیل سؤال…", "در حال آماده‌سازی پاسخ…"]
    assert {message_id for _, message_id, _ in bot.edited} == {"1"}


@pytest.mark.asyncio
async def test_a_repeat_or_a_too_soon_stage_is_not_sent() -> None:
    bot, clock = _Bot(), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)
    await progress.start("الف")
    clock.tick()
    await progress.update("ب")
    await progress.update("ب")  # identical: nothing to say
    await progress.update("ج")  # inside the throttle window
    clock.tick()
    await progress.update("ج")

    assert [text for _, _, text in bot.edited] == ["ب", "ج"]


@pytest.mark.asyncio
async def test_finish_is_not_throttled() -> None:
    bot, clock = _Bot(), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)
    await progress.start("الف")
    await progress.finish("پاسخ آماده شد")

    assert bot.edited[-1][2] == "پاسخ آماده شد"


@pytest.mark.asyncio
async def test_a_rejected_edit_falls_back_to_bounded_sends() -> None:
    bot, clock = _Bot(edit_ok=False), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)
    await progress.start("الف")
    for index in range(FALLBACK_SENDS + 3):
        clock.tick()
        await progress.update(f"مرحله {index}")

    # The failed edit is not retried; the fallback sends are throttled and capped.
    assert len(bot.edited) == 1
    assert len(bot.sent) == 1 + FALLBACK_SENDS


@pytest.mark.asyncio
async def test_a_short_answer_takes_over_the_status_message() -> None:
    bot, clock = _Bot(), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)
    await progress.start("در حال آماده‌سازی پاسخ…")

    assert await progress.try_replace("پاسخ") is True
    assert bot.edited[-1][2] == "پاسخ"
    # Consumed: a later stage would have to send a new message, not edit the answer.
    assert progress.message_id is None


@pytest.mark.asyncio
async def test_no_edit_yet_means_the_answer_must_be_sent_normally() -> None:
    progress = TurnProgress(_Bot(), "c-1", clock=_Clock())
    assert await progress.try_replace("پاسخ") is False


@pytest.mark.asyncio
async def test_a_failed_send_never_raises_and_the_next_stage_tries_again() -> None:
    bot, clock = _Bot(send_ok=False), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)
    await progress.start("الف")
    clock.tick()
    await progress.update("ب")

    assert len(bot.sent) == 2
    assert progress.message_id is None


@pytest.mark.asyncio
async def test_an_edit_that_raises_is_a_fallback_not_an_error() -> None:
    class _Raising(_Bot):
        async def edit_text(self, chat_id: str, message_id: str, text: str) -> SendResult:
            raise RuntimeError("provider exploded")

    bot, clock = _Raising(), _Clock()
    progress = TurnProgress(bot, "c-1", clock=clock)
    await progress.start("الف")
    clock.tick()
    await progress.update("ب")

    assert bot.sent[-1] == ("c-1", "ب")
