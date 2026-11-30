"""Stop hammering a bot whose token the platform has stopped accepting.

A revoked or rotated token fails every send the same way, and nothing in the send path can fix it:
the only cure is an admin pasting a new token. So three consecutive authentication failures disable
the bot, revoke the chats it routed, and leave an audit row the panel and the alert can both see.

Why the counter lives in the control database rather than in a module-level dict: the API and two
worker processes each send, and a per-process count of three would mean nine failures before anyone
noticed, or three before a single restart forgets them. `messenger_bots.auth_failures` is one number
all three agree on.

**Only authentication failures count.** A chat the bot was kicked from, a rate limit or a provider
outage says nothing about the token, and disabling a healthy bot over one of those would be a worse
failure than the one it reacted to.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MessengerBot, MessengerLink
from app.services import audit
from app.services.messenger.base import code_for

logger = logging.getLogger(__name__)

# Three is the plan's number, and it is deliberately small: a rotated token does not intermittently
# work, so a fourth attempt buys nothing but a fourth failed send.
FAILURES_BEFORE_DISABLE = 3

TOKEN_INVALID = "messenger_bot_token_invalid"


async def record_auth_failure(control: AsyncSession, bot_id: UUID, *, code: str) -> bool:
    """Count one authentication failure and disable the bot on the third. Returns whether it did.

    The caller passes an already-final code, but a bare send reason (`token_invalid`) is accepted
    too: the adapters speak reasons and the ledger speaks codes, and this is the seam between them.
    """
    if (code if code.startswith("messenger_") else code_for(code)) != TOKEN_INVALID:
        return False
    bot = await control.get(MessengerBot, bot_id)
    if bot is None or bot.status != "active":
        return False
    bot.auth_failures = int(bot.auth_failures or 0) + 1
    if bot.auth_failures < FAILURES_BEFORE_DISABLE:
        return False
    await _disable(control, bot)
    return True


async def record_success(control: AsyncSession, bot_id: UUID) -> None:
    """A send that worked clears the streak: three failures must be *consecutive* ones."""
    bot = await control.get(MessengerBot, bot_id)
    if bot is not None and int(bot.auth_failures or 0):
        bot.auth_failures = 0


async def record_send(*, platform: str, bot_id: UUID, ok: bool, reason: str) -> bool:
    """Book one send outcome in its own control transaction; returns whether the bot was disabled.

    Its own transaction, and its own `try`, because health bookkeeping is not part of the send: a
    delivery must not fail because the counter could not be written, and the caller is usually
    between two other pieces of work already.
    """
    from app.db import control_session_scope
    from app.metrics import messenger_bot_disabled_total

    try:
        async with control_session_scope() as control:
            if ok:
                await record_success(control, bot_id)
                return False
            disabled = await record_auth_failure(control, bot_id, code=reason)
            if disabled:
                messenger_bot_disabled_total.labels(platform=platform).inc()
            return disabled
    except Exception:  # noqa: BLE001 - a counter is never worth failing a send over
        logger.warning(
            "messenger bot health was not recorded",
            extra={"extra_fields": {"platform": platform, "reason": reason}},
        )
        return False


async def _disable(control: AsyncSession, bot: MessengerBot) -> None:
    """Flip the switch, revoke what it routed, and audit it — in the caller's transaction."""
    links = list(
        (
            await control.execute(
                select(MessengerLink).where(
                    MessengerLink.bot_id == bot.id, MessengerLink.status == "linked"
                )
            )
        ).scalars()
    )
    revoked_at = datetime.now(UTC)
    for link in links:
        link.status = "revoked"
        link.revoked_at = revoked_at
    bot.status = "disabled"
    # `bots.mirror_status` is not called here on purpose: this runs inside whatever transaction the
    # send already holds, and opening a second database session under a lock is how deadlocks start.
    # The panel badges the control row; the tenant mirror is what lags, and it catches up on the
    # next write to the bot.
    await audit.record(
        control,
        actor_type="system",
        action="messenger.bot.disabled",
        tenant_id=bot.tenant_id,
        payload={
            "bot_id": str(bot.id),
            "platform": bot.platform,
            "reason": TOKEN_INVALID,
            "auth_failures": int(bot.auth_failures or 0),
            "revoked_links": len(links),
        },
    )
    logger.error(
        "messenger bot disabled after repeated authentication failures",
        extra={
            "extra_fields": {
                "code": TOKEN_INVALID,
                "platform": bot.platform,
                "bot_key": bot.external_id,
                "revoked_links": len(links),
            }
        },
    )
