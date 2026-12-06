"""Chat links: the only thing that grants a messenger chat access to an organization's data.

Nothing an inbound message says is trusted. A chat is served because a `messenger_links` row exists,
and such a row is created in exactly one way: a code issued from an authenticated panel session,
sent to the bot, redeemed once. See `pairing` below for the redemption side.

Two databases, two readers again:

- `messenger_links` (control) is the routing index a webhook consults before any tenant session
  exists, and it carries the owning `user_id`.
- `messenger_chat_links` (tenant) is the list the panel shows and the destination list a scheduled
  report may name.
"""

from __future__ import annotations

import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import MessengerChatLink, MessengerLink, MessengerPairCode
from app.security import hash_api_key

# No 0/O/1/I: a user retypes this code from a phone into a chat window.
PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAIRING_CODE_LENGTH = 8
PAIRING_TTL_MINUTES = 15


def normalize_code(raw: str) -> str:
    """Strip what a phone keyboard and a copy-paste add, so `/start ab-cd 12` still works."""
    return re.sub(r"[\s\-_]+", "", raw or "").upper()


def new_code() -> str:
    return "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(PAIRING_CODE_LENGTH))


def hash_code(code: str) -> str:
    """Salted like an API key so a database dump alone cannot be replayed against a bot.

    Reusing `hash_api_key` matters beyond convenience: one hashing scheme with one pepper means one
    place to rotate and one thing to reason about during an incident. It is a plain sha256 of
    `code + pepper`, which is enough here because the code lives 15 minutes and is rate-limited.
    """
    return hash_api_key(normalize_code(code))


def masked_chat_id(chat_id: str) -> str:
    """The last four characters only — a chat id is a credential for sending to that chat."""
    return f"…{chat_id[-4:]}" if len(chat_id) > 4 else chat_id


async def issue_code(
    control: AsyncSession,
    *,
    tenant_id: UUID,
    user_id: UUID,
    platform: str,
    bot_id: UUID | None,
    ttl_minutes: int = PAIRING_TTL_MINUTES,
) -> tuple[str, datetime]:
    """Mint a one-time code. The plaintext is returned once and never stored."""
    code = new_code()
    expires_at = datetime.now(UTC) + timedelta(minutes=ttl_minutes)
    control.add(
        MessengerPairCode(
            tenant_id=tenant_id,
            user_id=user_id,
            platform=platform,
            bot_id=bot_id,
            code_hash=hash_code(code),
            expires_at=expires_at,
        )
    )
    await control.flush()
    return code, expires_at


async def find_link(
    control: AsyncSession, *, platform: str, bot_id: UUID, chat_id: str
) -> MessengerLink | None:
    """The routing lookup. Returns only an active link — a revoked one must route nowhere."""
    row = (
        await control.execute(
            select(MessengerLink).where(
                MessengerLink.platform == platform,
                MessengerLink.bot_id == bot_id,
                MessengerLink.chat_id == chat_id,
                MessengerLink.status == "linked",
            )
        )
    ).scalar_one_or_none()
    return row


async def list_links(control: AsyncSession, tenant_id: UUID) -> list[MessengerLink]:
    return list(
        (
            await control.execute(
                select(MessengerLink)
                .where(MessengerLink.tenant_id == tenant_id, MessengerLink.status == "linked")
                .order_by(MessengerLink.linked_at.desc())
            )
        ).scalars()
    )


async def owned_link(control: AsyncSession, tenant_id: UUID, link_id: UUID) -> MessengerLink:
    """Load a link the calling tenant owns, or refuse.

    Returning an `ApiError` rather than `None` keeps the tenant check inseparable from the load:
    an endpoint cannot fetch a link and forget to compare `tenant_id`. Another tenant's link is
    `not_found`, not `forbidden`, so its existence is not confirmed to a stranger.
    """
    link = await control.get(MessengerLink, link_id)
    if link is None or link.tenant_id != tenant_id or link.status != "linked":
        raise ApiError("not_found", "گفتگو پیدا نشد؛ فهرست گفتگوها را تازه کنید")
    return link


async def revoke(
    control: AsyncSession, tenant: AsyncSession, tenant_id: UUID, link_id: UUID
) -> MessengerLink:
    """Unlink a chat in both databases. The control row routes, the tenant row is displayed."""
    link = await control.get(MessengerLink, link_id)
    if link is None or link.tenant_id != tenant_id:
        raise ApiError("not_found", "گفتگو پیدا نشد؛ فهرست گفتگوها را تازه کنید")
    link.status = "revoked"
    link.revoked_at = datetime.now(UTC)
    mirror = (
        await tenant.execute(
            select(MessengerChatLink).where(
                MessengerChatLink.control_link_id == link.id,
                MessengerChatLink.status == "linked",
            )
        )
    ).scalar_one_or_none()
    if mirror is not None:
        mirror.status = "revoked"
        mirror.revoked_at = link.revoked_at
    await control.flush()
    return link


def link_view(
    link: MessengerLink,
    bot_label: str | None = None,
    *,
    title: str | None = None,
    user_display_name: str | None = None,
) -> dict[str, Any]:
    """The panel's view of a link. `chat_id` is deliberately absent — only its masked tail ships.

    `bot_id` *is* included, because the panel needs it to speak about the right bot (a test send,
    a per-bot badge) without ever learning the raw chat id. Everything that must write to the chat
    goes through a link-scoped endpoint that reads `chat_id` from the row server-side.
    """
    return {
        "id": str(link.id),
        "platform": link.platform,
        "bot_id": str(link.bot_id),
        "bot_label": bot_label,
        "title": title,
        "user_display_name": user_display_name,
        "chat_id_masked": masked_chat_id(link.chat_id),
        "chat_type": link.chat_type,
        "status": link.status,
        "linked_at": link.linked_at.isoformat() if link.linked_at else None,
    }


# ------------------------------------------------------------------------------------- redeeming


async def _claim_code(control: AsyncSession, code_hash: str) -> MessengerPairCode | None:
    """Consume a code in one conditional update, so two simultaneous messages cannot both win.

    A plain `SELECT` followed by a write would let two webhook workers redeem the same code; the
    `used_at IS NULL` guard inside the UPDATE is what makes redemption exactly-once.
    """
    now = datetime.now(UTC)
    claimed = await control.execute(
        update(MessengerPairCode)
        .where(
            MessengerPairCode.code_hash == code_hash,
            MessengerPairCode.used_at.is_(None),
            MessengerPairCode.expires_at > now,
        )
        .values(used_at=now)
        .returning(MessengerPairCode.id)
    )
    if claimed.scalar_one_or_none() is None:
        return None
    return (
        await control.execute(
            select(MessengerPairCode).where(MessengerPairCode.code_hash == code_hash)
        )
    ).scalar_one()


async def redeem(
    control: AsyncSession,
    *,
    raw_code: str,
    platform: str,
    bot_id: UUID,
    chat_id: str,
    chat_type: str,
) -> MessengerPairCode:
    """Turn `/start <code>` into a link. Raises `messenger_pairing_invalid` for anything unusable.

    The code carries the tenant and the user. The chat carries neither, which is the point: an
    attacker who guesses a chat id still has no way to name a tenant.
    """
    invalid = ApiError(
        "messenger_pairing_invalid",
        "کد اتصال نامعتبر یا منقضی است؛ در پنل صداسنج کد تازه بسازید",
    )
    normalized = normalize_code(raw_code)
    if not normalized:
        raise invalid
    row = await _claim_code(control, hash_code(normalized))
    if row is None:
        raise invalid
    if row.platform != platform:
        # A Telegram code pasted into Bale. The code is already burned, which is correct: a code
        # that was tried on the wrong platform is not something to leave live.
        raise invalid
    if row.bot_id is not None and row.bot_id != bot_id:
        raise invalid

    existing = await find_link(control, platform=platform, bot_id=bot_id, chat_id=chat_id)
    if existing is not None:
        # Re-pairing the same chat, possibly by a different member of the same org.
        existing.user_id = row.user_id
        existing.linked_at = datetime.now(UTC)
        row.chat_id = chat_id
        await control.flush()
        return row

    control.add(
        MessengerLink(
            tenant_id=row.tenant_id,
            user_id=row.user_id,
            platform=platform,
            bot_id=bot_id,
            chat_id=chat_id,
            chat_type=chat_type,
            status="linked",
        )
    )
    row.chat_id = chat_id
    await control.flush()
    return row


async def mirror_link(
    tenant: AsyncSession,
    *,
    link: MessengerLink,
    title: str | None,
    user_id: UUID | None,
) -> MessengerChatLink:
    """Write the tenant-visible copy of a freshly redeemed link."""
    row = MessengerChatLink(
        tenant_id=link.tenant_id,
        user_id=user_id,
        control_link_id=link.id,
        platform=link.platform,
        chat_id=link.chat_id,
        chat_type=link.chat_type,
        title=(title or "").strip()[:200] or None,
        status="linked",
    )
    tenant.add(row)
    await tenant.flush()
    return row
