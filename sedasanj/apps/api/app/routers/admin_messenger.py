"""Super-admin settings for outbound messenger connectivity.

Iranian deployments reach Telegram only through a SOCKS5 proxy, while the Iranian-operated
platforms (Bale, Rubika, Soroush) are sometimes reachable directly and sometimes not.  The proxy is
therefore configured per *route*, and each route has its own reachability test — an operator must
be able to prove the proxy works before enabling messenger features on top of it.
"""

from __future__ import annotations

import secrets
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.config import get_settings
from app.deps import StaffDep, StaffSession, SuperAdminDep, client_ip
from app.errors import ApiError
from app.services import audit, messenger_proxy
from app.services.messenger import bots as bot_service
from app.services.messenger import registry
from app.services.messenger_proxy import ProxyState

router = APIRouter(prefix="/v1/admin/messenger", tags=["admin"])


class ProxyUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    enabled: bool | None = None
    scheme: Literal["socks5", "socks5h", "http", "https"] | None = None
    host: str | None = Field(default=None, max_length=253)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = Field(default=None, max_length=128)
    # Write-only: an empty string clears it, `null` (omitted) leaves the stored password alone.
    password: str | None = Field(default=None, max_length=256)


class ProxyTest(BaseModel):
    model_config = {"extra": "forbid"}
    platform: Literal["telegram", "bale", "rubika", "soroush"]


def _view(state: ProxyState) -> dict[str, Any]:
    """Everything the admin form needs, and nothing it must not have."""
    return {
        "route": state.route,
        "label": messenger_proxy.ROUTES[state.route],
        "enabled": state.enabled,
        "scheme": state.scheme,
        "host": state.host,
        "port": state.port,
        "username": state.username,
        "has_password": bool(state.password),
        "configured": state.configured,
        "usable": state.usable,
        # host:port only — the URL with credentials must never reach the browser.
        "hint": state.hint(),
        "platforms": [
            platform
            for platform, route in messenger_proxy.PLATFORM_ROUTE.items()
            if route == state.route
        ],
    }


@router.get("/proxy")
async def list_proxy(_: StaffDep, session: StaffSession) -> list[dict[str, Any]]:
    states = await messenger_proxy.load_with(session)
    return [_view(states[route]) for route in messenger_proxy.ROUTES]


@router.patch("/proxy/{route}")
async def update_proxy(
    route: str,
    payload: ProxyUpdate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    if route not in messenger_proxy.ROUTES:
        raise ApiError("not_found", "مسیر پروکسی پیدا نشد.")
    state = await messenger_proxy.save(
        session,
        route,
        enabled=payload.enabled,
        scheme=payload.scheme,
        host=payload.host,
        port=payload.port,
        username=payload.username,
        password=payload.password,
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="messenger.proxy.update",
        payload={
            "route": route,
            "enabled": state.enabled,
            "scheme": state.scheme,
            # The host is recorded so an incident can be traced; the credentials are not.
            "host": state.host,
            "port": state.port,
            "password_changed": bool(payload.password),
        },
        ip=client_ip(request),
    )
    return _view(state)


@router.post("/proxy/{route}/test")
async def test_proxy(
    route: str,
    payload: ProxyTest,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    """Dial the platform's own host through this route and report the outcome."""
    del session
    if route not in messenger_proxy.ROUTES:
        raise ApiError("not_found", "مسیر پروکسی پیدا نشد.")
    if messenger_proxy.PLATFORM_ROUTE[payload.platform] != route:
        raise ApiError(
            "messenger_proxy_invalid",
            "این پیام‌رسان از این مسیر عبور نمی‌کند؛ مسیر درست را آزمایش کنید.",
        )
    result = await messenger_proxy.probe(route, payload.platform)
    return {
        "ok": result.ok,
        "latency_ms": result.latency_ms,
        "detail": result.detail,
        "platform": payload.platform,
        "route": route,
    }


# ------------------------------------------------------------------------------------ default bots
#
# One tenant-less bot per platform. A super-admin deploys and trusts it; a tenant may only pair a
# chat with it, never edit it. `bots.register` already refuses to let a tenant claim one, so these
# handlers are the only writable path and they are super-admin only.

_DEFAULT_TOKEN_MAX = 200


def _platform_or_422(platform: str) -> registry.PlatformSpec:
    """The platform, or a 422 that names the supported set.

    An unknown code is a client error with a fix, not a 500: the admin page can only send the four
    codes it renders, so anything else came from a hand-written call.
    """
    spec = registry.get_platform(platform)
    if spec is None:
        raise ApiError(
            "messenger_platform_unsupported",
            "این پیام‌رسان پشتیبانی نمی‌شود؛ یکی از پیام‌رسان‌های فهرست را انتخاب کنید",
        )
    return spec


class DefaultBotSave(BaseModel):
    model_config = {"extra": "forbid"}
    token: str = Field(min_length=10, max_length=_DEFAULT_TOKEN_MAX)
    label: str | None = Field(default=None, max_length=120)


class PlatformEnable(BaseModel):
    model_config = {"extra": "forbid"}
    enabled: bool


@router.get("/default-bots")
async def list_default_bots(staff: SuperAdminDep, session: StaffSession) -> list[dict[str, Any]]:
    """Every platform, whether or not a default bot is configured for it.

    A platform with no row still appears, with `configured: false`, so the admin sees it is
    available but unset — omission would look like the platform does not exist.
    """
    flags = await bot_service.enabled_platforms(session)
    bots = {bot.platform: bot for bot in await bot_service.list_defaults(session)}
    out: list[dict[str, Any]] = []
    for spec in (registry.PLATFORMS[code] for code in registry.enabled_platforms()):
        bot = bots.get(spec.code)
        item: dict[str, Any] = {
            "platform": spec.code,
            "label": spec.label,
            "enabled": flags.get(spec.code, False),
            "configured": bot is not None and bot.status == "active",
            "token_help": spec.token_help,
        }
        if bot is not None:
            item.update(
                {
                    "id": str(bot.id),
                    "bot_label": bot.label,
                    "token_hint": bot.token_hint,
                    "external_id": bot.external_id,
                    "status": bot.status,
                    "webhook_registered": bool(bot.webhook_secret),
                }
            )
        out.append(item)
    return out


@router.put("/default-bots/{platform}")
async def save_default_bot(
    platform: str,
    payload: DefaultBotSave,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    """Validate with `getMe`, seal, store. The token itself is never returned or audited."""
    spec = _platform_or_422(platform)
    bot = await bot_service.set_default(
        session,
        platform=spec.code,
        token=payload.token.strip(),
        label=payload.label,
        created_by=staff.id,
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=None,
        action="messenger.default_bot.save",
        payload={"platform": bot.platform, "external_id": bot.external_id},
        ip=client_ip(request),
    )
    flags = await bot_service.enabled_platforms(session)
    return await bot_service.default_status_view(bot, enabled=flags.get(bot.platform, False))


@router.post("/default-bots/{bot_id}/set-webhook")
async def set_default_webhook(
    bot_id: UUID, request: Request, staff: SuperAdminDep, session: StaffSession
) -> dict[str, Any]:
    bot = await bot_service.get_default(session, bot_id)
    settings = get_settings()
    if not settings.public_base_url:
        raise ApiError(
            "invalid_request",
            "برای ثبت وبهوک، ابتدا PUBLIC_BASE_URL را در تنظیمات سرور تنظیم کنید",
        )
    secret = secrets.token_urlsafe(32)
    path = await bot_service.set_webhook(bot, settings.public_base_url, secret)
    bot.webhook_secret = secret
    await session.flush()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=None,
        action="messenger.default_bot.set_webhook",
        payload={"bot_id": str(bot.id), "path": path},
        ip=client_ip(request),
    )
    return {"ok": True, "path": path}


@router.delete("/default-bots/{bot_id}")
async def delete_default_bot(
    bot_id: UUID, request: Request, staff: SuperAdminDep, session: StaffSession
) -> dict[str, Any]:
    """Disable, drop the webhook and clear the secret. The row stays so the history and the token
    hint remain visible to an admin deciding what to do next."""
    bot = await bot_service.get_default(session, bot_id)
    await bot_service.delete_webhook(bot)
    bot.status = "disabled"
    bot.webhook_secret = None
    await session.flush()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=None,
        action="messenger.default_bot.delete",
        payload={"bot_id": str(bot.id), "platform": bot.platform},
        ip=client_ip(request),
    )
    flags = await bot_service.enabled_platforms(session)
    return await bot_service.default_status_view(bot, enabled=flags.get(bot.platform, False))


@router.put("/platforms/{platform}")
async def set_platform_flag(
    platform: str,
    payload: PlatformEnable,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    """Turn a platform on or off deployment-wide.

    Disabling does not delete a bot or unlink chats — it is the off-switch for a platform that is
    misbehaving, and it must be reversible without losing the setup.
    """
    spec = _platform_or_422(platform)
    await bot_service.set_platform_enabled(session, spec.code, payload.enabled)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=None,
        action="messenger.platform.toggle",
        payload={"platform": spec.code, "enabled": payload.enabled},
        ip=client_ip(request),
    )
    return {"platform": spec.code, "enabled": payload.enabled}
