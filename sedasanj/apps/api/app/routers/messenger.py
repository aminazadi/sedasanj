"""Tenant messenger bots: token registration, webhook setup, pairing codes and linked chats.

Every handler here is org-admin only. Registering a bot hands an organization's report delivery to a
chat, and minting a pairing code hands an organization's data to whoever redeems it, so both are
administrative acts rather than personal settings.

Session choice is deliberate and is the one thing to read carefully in this file:

- The **bot token** lives in the control database, which requires a staff-scoped session. Handlers
  that need it open one with `control_session_scope()` themselves, after verifying ownership with a
  plain query. They do not take `ControlSession`, because that dependency runs *before* the handler
  and would open a staff session for every request that ends in `forbidden`.
- The **mirror rows** live in the tenant database and go through `session_scope(tenant_id)`.
"""

from __future__ import annotations

import json
import secrets
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope, session_scope
from app.deps import OrgAdminDep, UserDep, client_ip
from app.errors import ApiError
from app.models import MessengerBot, MessengerChatLink, MessengerLink, User
from app.services import audit, ratelimit
from app.services.messenger import bots as bot_service
from app.services.messenger import ingress, registry
from app.services.messenger import links as link_service
from app.services.messenger.base import code_for
from app.services.messenger.chunking import clean_text

router = APIRouter(prefix="/v1/messenger", tags=["messenger"])

# A bot token is short. Anything much longer is a paste accident, and we do not want to seal or
# log a megabyte of someone's clipboard.
_TOKEN_MAX = 200
# Issuing pairing codes is cheap for us and dangerous if looped, so it is capped per admin.
_PAIRING_ISSUE_LIMIT = 5
_PAIRING_ISSUE_WINDOW = 600


class BotCreate(BaseModel):
    model_config = {"extra": "forbid"}
    platform: str = Field(min_length=2, max_length=16)
    token: str = Field(min_length=10, max_length=_TOKEN_MAX)
    label: str | None = Field(default=None, max_length=120)


class BotUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    label: str | None = Field(default=None, max_length=120)
    # Write-only. Omitted leaves the stored token alone; present replaces it after `getMe`.
    token: str | None = Field(default=None, min_length=10, max_length=_TOKEN_MAX)
    status: str | None = Field(default=None, pattern="^(active|disabled)$")


class PairingCodeCreate(BaseModel):
    model_config = {"extra": "forbid"}
    platform: str = Field(min_length=2, max_length=16)
    bot_id: UUID | None = None


def _platform_or_422(platform: str) -> registry.PlatformSpec:
    spec = registry.get_platform(platform)
    if spec is None:
        raise ApiError(
            "messenger_platform_unsupported",
            "این پیام‌رسان در این نسخهٔ صداسنج فعال نیست؛ یکی از پیام‌رسان‌های فهرست را انتخاب کنید",
        )
    return spec


def _tenant_id(principal: Any) -> UUID:
    if principal.tenant_id is None:
        raise ApiError("forbidden", "این عملیات به حساب سازمانی نیاز دارد")
    return UUID(str(principal.tenant_id))


async def _owned_bot(control: AsyncSession, tenant_id: UUID, bot_id: UUID) -> MessengerBot:
    bot = await control.get(MessengerBot, bot_id)
    if bot is None or bot.tenant_id != tenant_id:
        raise ApiError("not_found", "ربات پیدا نشد؛ فهرست ربات‌ها را تازه کنید")
    return bot


# ---------------------------------------------------------------------------------------- platforms


@router.get("/platforms")
async def list_platforms(_: UserDep) -> list[dict[str, Any]]:
    """The platforms this deployment can actually serve, with the onboarding hint for each."""
    return [
        {
            "platform": spec.code,
            "label": spec.label,
            "token_help": spec.token_help,
            "documented_webhook_secret": spec.documented_webhook_secret,
            "max_text_chars": spec.capabilities.max_text_chars,
            "max_file_bytes": spec.capabilities.max_file_bytes,
        }
        for spec in (registry.PLATFORMS[code] for code in registry.enabled_platforms())
    ]


# --------------------------------------------------------------------------------------------- bots


@router.post("/bots", status_code=status.HTTP_201_CREATED)
async def create_bot(
    payload: BotCreate, request: Request, principal: OrgAdminDep
) -> dict[str, Any]:
    """Save a tenant's own bot token, after `getMe` proves whose token it is.

    The ordering matters: validation happens before anything is written, so a rejected token leaves
    no row that would make the panel claim a working bot.
    """
    tenant_id = _tenant_id(principal)
    _platform_or_422(payload.platform)
    await ratelimit.enforce(f"messenger-bot-save:{principal.id}", 10, 600)
    async with control_session_scope() as control:
        bot, _ = await bot_service.register(
            control,
            tenant_id=tenant_id,
            platform=payload.platform,
            token=payload.token.strip(),
            label=payload.label,
            created_by=principal.id,
        )
        await audit.record(
            control,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="messenger.bot.create",
            payload={"platform": bot.platform, "external_id": bot.external_id},
            ip=client_ip(request),
        )
    async with session_scope(tenant_id) as tenant:
        await bot_service.mirror(tenant, bot)
    return bot_service.view(bot)


@router.get("/bots")
async def list_bots(principal: OrgAdminDep) -> list[dict[str, Any]]:
    """Own bots only. `view()` carries `token_hint` and never the token."""
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        rows = await bot_service.list_bots(control, tenant_id)
    return [bot_service.view(bot) for bot in rows]


@router.patch("/bots/{bot_id}")
async def update_bot(
    bot_id: UUID, payload: BotUpdate, request: Request, principal: OrgAdminDep
) -> dict[str, Any]:
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        bot = await _owned_bot(control, tenant_id, bot_id)
        if payload.token is not None:
            # A rotated token must be re-validated, not trusted: sealing a typo would break delivery
            # silently and only surface as failures much later.
            token = payload.token.strip()
            identity = await bot_service.validate_token(bot.platform, token)
            if identity.external_id != bot.external_id:
                raise ApiError(
                    "messenger_bot_token_invalid",
                    "این توکن به ربات دیگری تعلق دارد؛ توکن همین ربات را وارد کنید",
                )
            bot.token_secret = bot_service.seal(token)
            bot.token_hint = bot_service.token_hint(token)
        if payload.label is not None:
            bot.label = payload.label.strip() or None
        if payload.status is not None:
            bot.status = payload.status
        await control.flush()
        await audit.record(
            control,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="messenger.bot.update",
            payload={
                "bot_id": str(bot.id),
                "token_rotated": payload.token is not None,
                "status": bot.status,
            },
            ip=client_ip(request),
        )
    async with session_scope(tenant_id) as tenant:
        await bot_service.mirror(tenant, bot)
    return bot_service.view(bot)


@router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: UUID, request: Request, principal: OrgAdminDep) -> dict[str, Any]:
    """Disable the bot, drop its webhook and revoke every chat linked to it.

    `deleteWebhook` is called *before* the local disable: while the token still works the platform
    can be told to stop calling us. If the token is already revoked the call simply fails and we
    carry on — the local claim is what matters.
    """
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        bot = await _owned_bot(control, tenant_id, bot_id)
        await bot_service.delete_webhook(bot)
        revoked = await revoke_bot_links(control, tenant_id, bot.id)
        bot.status = "disabled"
        bot.webhook_secret = None
        await control.flush()
        await audit.record(
            control,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="messenger.bot.delete",
            payload={"bot_id": str(bot.id), "revoked_links": len(revoked)},
            ip=client_ip(request),
        )
    async with session_scope(tenant_id) as tenant:
        await bot_service.mirror(tenant, bot)
        await revoke_tenant_links(tenant, revoked)
    return bot_service.view(bot)


async def revoke_bot_links(control: AsyncSession, tenant_id: UUID, bot_id: UUID) -> list[UUID]:
    """Revoke every control link for one bot and return their ids.

    The ids are the join key to the tenant mirror: `messenger_chat_links` deliberately stores no
    bot id (a tenant has no business knowing control-plane primary keys), so the mirror is revoked
    by `control_link_id` from this list rather than by bot.
    """
    revoked = await control.execute(
        update(MessengerLink)
        .where(
            MessengerLink.tenant_id == tenant_id,
            MessengerLink.bot_id == bot_id,
            MessengerLink.status == "linked",
        )
        .values(status="revoked", revoked_at=datetime.now(UTC))
        .returning(MessengerLink.id)
    )
    return list(revoked.scalars().all())


async def revoke_tenant_links(tenant: AsyncSession, control_link_ids: list[UUID]) -> int:
    """Revoke the tenant-visible copies of just-revoked control links."""
    if not control_link_ids:
        return 0
    revoked = await tenant.execute(
        update(MessengerChatLink)
        .where(
            MessengerChatLink.control_link_id.in_(control_link_ids),
            MessengerChatLink.status == "linked",
        )
        .values(status="revoked", revoked_at=datetime.now(UTC))
        .returning(MessengerChatLink.id)
    )
    return len(revoked.scalars().all())


@router.post("/bots/{bot_id}/set-webhook")
async def set_webhook(bot_id: UUID, request: Request, principal: OrgAdminDep) -> dict[str, Any]:
    """Register our webhook path with the platform, under a freshly generated secret."""
    tenant_id = _tenant_id(principal)
    settings = get_settings()
    if not settings.public_base_url:
        raise ApiError(
            "invalid_request",
            "آدرس عمومی سرویس تنظیم نشده است؛ ابتدا PUBLIC_BASE_URL را در تنظیمات سرور مشخص کنید",
        )
    async with control_session_scope() as control:
        bot = await _owned_bot(control, tenant_id, bot_id)
        if bot.status != "active":
            raise ApiError(
                "invalid_request",
                "این ربات غیرفعال است؛ ابتدا آن را فعال کنید و بعد وبهوک را تنظیم کنید",
            )
        # A fresh secret on every registration, so a leaked one can be replaced by re-running this.
        webhook_secret = secrets.token_urlsafe(32)
        path = await bot_service.set_webhook(bot, settings.public_base_url, webhook_secret)
        bot.webhook_secret = webhook_secret
        await control.flush()
        await audit.record(
            control,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="messenger.bot.set_webhook",
            payload={"bot_id": str(bot.id), "path": path},
            ip=client_ip(request),
        )
    async with session_scope(tenant_id) as tenant:
        await bot_service.mirror(tenant, bot)
    return {"ok": True, "path": path, "webhook_registered": True}


# ------------------------------------------------------------------------------------------ pairing


@router.post("/pairing-codes", status_code=status.HTTP_201_CREATED)
async def create_pairing_code(
    payload: PairingCodeCreate, request: Request, principal: OrgAdminDep
) -> dict[str, Any]:
    """Mint a `/start` code. The plaintext is returned once and never stored or logged."""
    tenant_id = _tenant_id(principal)
    _platform_or_422(payload.platform)
    await ratelimit.enforce(
        f"messenger-pair:{principal.id}", _PAIRING_ISSUE_LIMIT, _PAIRING_ISSUE_WINDOW
    )
    async with control_session_scope() as control:
        if payload.bot_id is not None:
            bot = await _owned_bot(control, tenant_id, payload.bot_id)
            if bot.platform != payload.platform:
                raise ApiError(
                    "invalid_request",
                    "پیام‌رسان انتخابی با این ربات نمی‌خواند؛ ربات درست را انتخاب کنید",
                )
        code, expires_at = await link_service.issue_code(
            control,
            tenant_id=tenant_id,
            user_id=principal.id,
            platform=payload.platform,
            bot_id=payload.bot_id,
        )
        await audit.record(
            control,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="messenger.pairing.create",
            # The code itself is never recorded: it is a short-lived credential.
            payload={"platform": payload.platform, "expires_at": expires_at.isoformat()},
            ip=client_ip(request),
        )
    settings = get_settings()
    spec = _platform_or_422(payload.platform)
    return {
        "code": code,
        "expires_at": expires_at.isoformat(),
        "ttl_minutes": link_service.PAIRING_TTL_MINUTES,
        "instructions": f"در {spec.label} به ربات ما پیام بدهید و بنویسید: /start {code}",
        "help_url": f"{settings.public_base_url.rstrip('/')}/account-settings?tab=messenger",
    }


# -------------------------------------------------------------------------------------------- links


@router.get("/links")
async def list_links(principal: OrgAdminDep) -> list[dict[str, Any]]:
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        rows = await link_service.list_links(control, tenant_id)
        bot_ids = {row.bot_id for row in rows}
        labels: dict[UUID, str | None] = {}
        if bot_ids:
            for bot in (
                await control.execute(select(MessengerBot).where(MessengerBot.id.in_(bot_ids)))
            ).scalars():
                labels[bot.id] = bot.label
    if not rows:
        return []
    async with session_scope(tenant_id) as tenant:
        title_rows = await tenant.execute(
            select(MessengerChatLink.control_link_id, MessengerChatLink.title).where(
                MessengerChatLink.tenant_id == tenant_id,
                MessengerChatLink.control_link_id.in_([row.id for row in rows]),
                MessengerChatLink.status == "linked",
            )
        )
        titles = dict(title_rows.tuples().all())
        user_rows = await tenant.execute(
            select(User.id, User.display_name).where(
                User.tenant_id == tenant_id,
                User.id.in_({row.user_id for row in rows}),
            )
        )
        user_names = {user_id: (name or "").strip() or None for user_id, name in user_rows.tuples()}
    return [
        link_service.link_view(
            row,
            labels.get(row.bot_id),
            title=titles.get(row.id),
            user_display_name=user_names.get(row.user_id),
        )
        for row in rows
    ]


@router.delete("/links/{link_id}")
async def delete_link(link_id: UUID, request: Request, principal: OrgAdminDep) -> dict[str, Any]:
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        async with session_scope(tenant_id) as tenant:
            link = await link_service.revoke(control, tenant, tenant_id, link_id)
        await audit.record(
            control,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="messenger.link.revoke",
            payload={"link_id": str(link.id), "platform": link.platform},
            ip=client_ip(request),
        )
    return link_service.link_view(link)


# --------------------------------------------------------------------------------------- test send


class MessengerTest(BaseModel):
    model_config = {"extra": "forbid"}
    bot_id: UUID
    chat_id: str = Field(min_length=1, max_length=64)
    text: str | None = Field(default=None, max_length=1500)


class TestMessage(BaseModel):
    """The link-scoped test accepts only text: the destination is the link, not the caller."""

    model_config = {"extra": "forbid"}
    text: str | None = Field(default=None, max_length=1500)


@router.post("/test")
async def send_test(
    payload: MessengerTest, request: Request, principal: OrgAdminDep
) -> dict[str, Any]:
    """Send one message to a chat, so an operator can prove the whole path works.

    Only a chat already linked to this tenant is allowed. Otherwise this endpoint would be an
    authenticated way to make our server send arbitrary text to an arbitrary chat id — a spam relay
    wearing a test button.

    The panel cannot use this one: `link_view` never ships a raw `chat_id`, so the button calls
    the link-scoped route below. This remains for scripted and API callers that do hold a chat id.
    """
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        bot = await _owned_bot(control, tenant_id, payload.bot_id)
        linked = await link_service.find_link(
            control, platform=bot.platform, bot_id=bot.id, chat_id=payload.chat_id
        )
        if linked is None:
            raise ApiError(
                "messenger_not_linked",
                "این گفتگو به سازمان شما متصل نیست؛ ابتدا با کد اتصال آن را متصل کنید",
            )
        return await _dispatch_test_send(
            control, request, principal, tenant_id, bot, payload.chat_id, payload.text
        )


@router.post("/links/{link_id}/test")
async def send_test_to_link(
    link_id: UUID, payload: TestMessage, request: Request, principal: OrgAdminDep
) -> dict[str, Any]:
    """The panel's test button: the chat id comes from the link row, never from the request.

    This is what makes "only a linked chat" structural rather than a comparison an endpoint could
    forget: there is no chat id in the input to be wrong. The link's own `bot_id` and `platform`
    decide which bot sends, so a test cannot be aimed at a bot the link does not belong to.
    """
    tenant_id = _tenant_id(principal)
    async with control_session_scope() as control:
        link = await link_service.owned_link(control, tenant_id, link_id)
        bot = await _owned_bot(control, tenant_id, link.bot_id)
        return await _dispatch_test_send(
            control, request, principal, tenant_id, bot, link.chat_id, payload.text
        )


async def _dispatch_test_send(
    control: AsyncSession,
    request: Request,
    principal: UserDep,
    tenant_id: UUID,
    bot: MessengerBot,
    chat_id: str,
    text: str | None,
) -> dict[str, Any]:
    """The send itself, shared by both test routes so their behaviour cannot drift apart."""
    if bot.status != "active":
        raise ApiError(
            "invalid_request",
            "ربات غیرفعال است؛ ابتدا آن را فعال کنید و بعد ارسال آزمایشی بزنید",
        )
    adapter = bot_service.adapter_for(bot.platform, bot_service.unseal(bot.token_secret))
    body = clean_text(text or "") or "پیام آزمایشی از صداسنج: اتصال ربات درست کار می‌کند."
    result = await adapter.send_text(chat_id, body)
    await audit.record(
        control,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=tenant_id,
        action="messenger.test",
        payload={"bot_id": str(bot.id), "chat_id": link_service.masked_chat_id(chat_id)},
        ip=client_ip(request),
    )
    if not result.ok:
        raise ApiError(
            code_for(result.reason),
            "ارسال آزمایشی ناموفق بود؛ تنظیمات ربات و گفتگو را بررسی کنید",
        )
    return {"ok": True, "message_id": result.message_id}


# ----------------------------------------------------------------------------------------- webhook


@router.post("/webhook/{platform}/{bot_key}", include_in_schema=False)
async def messenger_webhook(platform: str, bot_key: str, request: Request) -> JSONResponse:
    """Inbound updates from a messenger platform. Not a panel route, and not authenticated.

    The caller is the platform, so there is no `UserDep` here and nothing in the body is trusted.
    The path carries only the platform and the bot's own id — never the token, because the path is
    what ends up in the platform's configuration and in our own access trail.

    Every outcome except a bad secret answers 200. That is not politeness: Telegram and Bale
    redeliver any non-2xx, so a 404 for an unknown bot or a 4xx for a malformed update would become
    a retry loop that never ends. The bad secret is the exception because it must be loud, and
    because repeated failures there correctly make the platform disable the webhook.

    The body is read as raw JSON with a size guard rather than as a Pydantic model: a model that
    rejects a shape returns 422 through the app's error handler, and 422 is exactly the response
    that makes the platform retry forever.
    """
    settings = get_settings()
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > settings.max_json_body_bytes:
        # An oversized body is dropped before it is parsed, and the platform is told "handled" so
        # it stops: no legitimate update is anywhere near this size.
        return JSONResponse({"ok": True, "status": "ignored"}, status_code=200)

    raw = await request.body()
    if len(raw) > settings.max_json_body_bytes:
        return JSONResponse({"ok": True, "status": "ignored"}, status_code=200)
    try:
        payload = json.loads(raw or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        # Not JSON at all. There is no bot to attribute it to and no update id to dedupe on, so it
        # is answered and dropped rather than stored.
        return JSONResponse({"ok": True, "status": "ignored"}, status_code=200)
    if not isinstance(payload, dict):
        return JSONResponse({"ok": True, "status": "ignored"}, status_code=200)

    outcome = await ingress.receive(
        platform=platform,
        bot_key=bot_key,
        presented_secret=ingress.presented_secret(
            platform,
            header=request.headers.get(ingress.SECRET_HEADER),
            query=request.query_params.get(ingress.SECRET_QUERY_KEY),
        ),
        payload=payload,
    )
    return JSONResponse(outcome.content, status_code=outcome.status_code)
