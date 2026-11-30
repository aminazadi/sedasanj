"""Auto-disable after repeated token rejections, and the digest rules that go with it.

The property worth more than any coverage number: **a healthy bot is never disabled by a failure
that says nothing about its token.** A chat the bot was kicked from, a rate limit and a provider
outage are all real failures and none of them is evidence the token is wrong, so none of them may
count toward the three that disable it.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.messenger import health


class _Session:
    """Just enough of an `AsyncSession` for the counter: a `get` and a `select` result."""

    def __init__(self, bot, links=()):
        self.bot = bot
        self.links = list(links)
        self.added: list[object] = []
        self.flushed = 0

    async def get(self, model, key):
        return self.bot if self.bot is not None and key == self.bot.id else None

    async def execute(self, _statement):
        return _Scalars(self.links)

    def add(self, item):
        self.added.append(item)

    async def flush(self):
        self.flushed += 1


class _Scalars:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def __iter__(self):
        return iter(self._rows)


def _bot(status="active", failures=0):
    return SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        platform="telegram",
        external_id="42",
        status=status,
        auth_failures=failures,
    )


def _link(bot_id):
    return SimpleNamespace(bot_id=bot_id, status="linked", revoked_at=None)


@pytest.mark.asyncio
async def test_three_consecutive_token_rejections_disable_the_bot() -> None:
    bot = _bot()
    session = _Session(bot, links=[_link(bot.id)])

    # The return value is "was it disabled", so the first two answer False.
    assert not await health.record_auth_failure(session, bot.id, code="messenger_bot_token_invalid")
    assert not await health.record_auth_failure(session, bot.id, code="token_invalid")
    assert not session.added  # two rejections are not enough, and nothing is written yet
    assert bot.status == "active"
    assert await health.record_auth_failure(session, bot.id, code="messenger_bot_token_invalid")

    assert bot.status == "disabled"
    assert session.links[0].status == "revoked"
    # Audited in the caller's transaction, not a second session: a lock held across two databases
    # is how deadlocks start.
    assert session.flushed == 1


@pytest.mark.asyncio
async def test_a_failure_that_says_nothing_about_the_token_never_counts() -> None:
    """A blocked chat, a rate limit or an outage is not evidence the token is wrong."""
    bot = _bot()
    session = _Session(bot)
    for code in (
        "messenger_chat_unreachable",
        "messenger_rate_limited",
        "messenger_provider_unreachable",
        "messenger_send_timeout",
        "messenger_file_too_large",
    ):
        assert not await health.record_auth_failure(session, bot.id, code=code)
    assert bot.auth_failures == 0
    assert bot.status == "active"


@pytest.mark.asyncio
async def test_a_successful_send_clears_the_streak() -> None:
    """Three failures must be *consecutive*: two, then a success, then two more is not three."""
    bot = _bot(failures=2)
    session = _Session(bot)
    await health.record_success(session, bot.id)
    assert bot.auth_failures == 0
    counted = await health.record_auth_failure(session, bot.id, code="messenger_bot_token_invalid")
    assert not counted
    assert bot.status == "active"


@pytest.mark.asyncio
async def test_an_already_disabled_bot_is_not_counted_again() -> None:
    bot = _bot(status="disabled", failures=3)
    session = _Session(bot)
    assert not await health.record_auth_failure(session, bot.id, code="messenger_bot_token_invalid")
    assert bot.auth_failures == 3
    assert not session.added


@pytest.mark.asyncio
async def test_a_missing_bot_is_a_no_op() -> None:
    session = _Session(None)
    disabled = await health.record_auth_failure(
        session, uuid4(), code="messenger_bot_token_invalid"
    )
    assert not disabled
