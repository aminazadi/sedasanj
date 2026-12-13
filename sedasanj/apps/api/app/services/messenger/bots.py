"""Bot registration: turning a pasted token into two rows and one live adapter.

A tenant saves a token; we call `getMe` **before** storing anything, because a token that the
platform rejects is not worth sealing, and because `external_id` — the platform's own bot id — is
what every later webhook is keyed on. Nothing else in the system can derive it.

Two rows are written per bot, in two databases, for two different readers:

- `messenger_bots` (control, holding the sealed token) is what the webhook resolves.
- `messenger_bot_registrations` (tenant, holding `token_hint` only) is what the panel lists.

The secret lives only in the control database. A tenant session can read every column of its own
mirror, so putting the ciphertext there would widen where a leak matters for no benefit.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import MessengerBot, MessengerBotRegistration, PlatformSetting
from app.services import platform_secrets
from app.services.messenger import registry
from app.services.messenger.base import BotIdentity, MessengerSendError, code_for
from app.services.messenger.base import MessengerBot as MessengerBotAdapter


def token_hint(token: str) -> str:
    """The last four characters, for "which token is this?" without revealing it.

    Four is enough to tell two tokens apart in a list and far too little to reconstruct one.
    """
    return token[-4:] if len(token) >= 4 else ""


def seal(token: str) -> str:
    return platform_secrets.encrypt_secret(token)


def unseal(secret: str) -> str:
    return platform_secrets.decrypt_secret(secret)


def adapter_for(platform: str, token: str) -> MessengerBotAdapter:
    """Build the adapter, or refuse with the platform code rather than a bare failure."""
    bot = registry.build_bot(platform, token)
    if bot is None:
        raise ApiError(
            "messenger_platform_unsupported",
            "این پیام‌رسان در این نسخهٔ صداسنج فعال نیست؛ پیام‌رسان دیگری را انتخاب کنید",
        )
    return bot


async def validate_token(platform: str, token: str) -> BotIdentity:
    """Ask the platform whose token this is.

    Returns the identity on success. Raises `messenger_bot_token_invalid` for a rejected token and
    `messenger_provider_unreachable` when the platform could not be reached — two very different
    things for the person pasting the token, who in the first case has the wrong token and in the
    second only a proxy problem.
    """
    bot = adapter_for(platform, token)
    try:
        return await bot.get_me()
    except MessengerSendError as exc:
        raise ApiError(code_for(exc.reason), _token_message(exc.reason)) from exc


def _token_message(reason: str) -> str:
    if reason == "token_invalid":
        return "توکن ربات پذیرفته نشد؛ توکن را از BotFather دوباره بگیرید و با دقت وارد کنید"
    if reason == "provider_unreachable":
        return (
            "اتصال به پیام‌رسان برقرار نشد؛ دسترسی شبکه و پروکسی این پیام‌رسان را بررسی کنید "
            "و دوباره تلاش کنید"
        )
    if reason == "timeout_unknown":
        return "پیام‌رسان به‌موقع پاسخ نداد؛ چند لحظه بعد دوباره تلاش کنید"
    return "پیام‌رسان درخواست را نپذیرفت؛ توکن و تنظیمات را بررسی کنید"


async def register(
    control: AsyncSession,
    *,
    tenant_id: UUID,
    platform: str,
    token: str,
    label: str | None,
    created_by: UUID | None,
) -> tuple[MessengerBot, BotIdentity]:
    """Validate, seal and store a tenant's own bot. Idempotent on `(platform, external_id)`."""
    identity = await validate_token(platform, token)
    if not identity.external_id:
        # A platform that answers `getMe` without an id would leave us unable to route a webhook.
        raise ApiError(
            "messenger_bot_token_invalid",
            "این توکن شناسهٔ ربات برنگرداند؛ توکن ربات (نه توکن کاربر) را وارد کنید",
        )
    existing = (
        await control.execute(
            select(MessengerBot).where(
                MessengerBot.platform == platform,
                MessengerBot.external_id == identity.external_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None and existing.tenant_id is None:
        # The platform-default bot belongs to the whole deployment, not to whoever pasted its
        # token: claiming it would give one organization every other organization's traffic.
        raise ApiError(
            "messenger_bot_token_invalid",
            "این توکن به ربات پیش‌فرض پلتفرم تعلق دارد؛ توکن ربات اختصاصی سازمان را وارد کنید",
        )
    if existing is not None and existing.tenant_id != tenant_id:
        # `getMe` reported a bot already owned elsewhere. Re-binding it would silently take over
        # another organization's chat routing.
        raise ApiError(
            "messenger_bot_token_invalid",
            "این ربات قبلاً در سازمان دیگری ثبت شده است؛ برای این سازمان یک ربات تازه بسازید",
        )
    resolved_label = (label or "").strip() or identity.display_name or identity.username
    if existing is None:
        existing = MessengerBot(
            tenant_id=tenant_id,
            platform=platform,
            external_id=identity.external_id,
            label=resolved_label,
            token_secret=seal(token),
            token_hint=token_hint(token),
            status="active",
            created_by=created_by,
        )
        control.add(existing)
    else:
        # Re-saving a rotated token for the same bot: replace the secret, keep the row's identity.
        existing.token_secret = seal(token)
        existing.token_hint = token_hint(token)
        existing.label = resolved_label
        existing.status = "active"
    await control.flush()
    return existing, identity


async def list_bots(control: AsyncSession, tenant_id: UUID) -> list[MessengerBot]:
    return list(
        (
            await control.execute(
                select(MessengerBot)
                .where(MessengerBot.tenant_id == tenant_id)
                .order_by(MessengerBot.created_at)
            )
        ).scalars()
    )


async def get_bot(control: AsyncSession, tenant_id: UUID, bot_id: UUID) -> MessengerBot:
    bot = await control.get(MessengerBot, bot_id)
    if bot is None or bot.tenant_id != tenant_id:
        raise ApiError("not_found", "ربات پیدا نشد؛ فهرست ربات‌ها را تازه کنید")
    return bot


async def mirror(tenant: AsyncSession, bot: MessengerBot) -> MessengerBotRegistration:
    """Keep the tenant-visible copy in step with the control row."""
    row = (
        await tenant.execute(
            select(MessengerBotRegistration).where(
                MessengerBotRegistration.tenant_id == bot.tenant_id,
                MessengerBotRegistration.control_bot_id == bot.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = MessengerBotRegistration(
            tenant_id=bot.tenant_id,
            control_bot_id=bot.id,
            platform=bot.platform,
            external_id=bot.external_id,
            label=bot.label,
            token_hint=bot.token_hint,
            status=bot.status,
            created_by=bot.created_by,
        )
        tenant.add(row)
    else:
        row.label = bot.label
        row.token_hint = bot.token_hint
        row.status = bot.status
        row.external_id = bot.external_id
    await tenant.flush()
    return row


async def mirror_status(tenant: AsyncSession, control_bot_id: UUID, status: str) -> None:
    row = (
        await tenant.execute(
            select(MessengerBotRegistration).where(
                MessengerBotRegistration.control_bot_id == control_bot_id
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        row.status = status


async def set_webhook(bot: MessengerBot, public_base_url: str, secret: str | None) -> str:
    """Register our webhook with the platform and return the secret-free path it will call.

    Telegram documents `secret_token`, so the adapter sends it in the body. The other platforms do
    not: their secret is embedded in the registered URL. Passing it to the adapter as well would
    send an unsupported field and, worse, leave the route with nothing to compare when the platform
    calls back without a header.
    """
    adapter = adapter_for(bot.platform, unseal(bot.token_secret))
    path = registry.webhook_path(bot.platform, bot.external_id)
    spec = registry.get_platform(bot.platform)
    adapter_secret = secret if spec is not None and spec.documented_webhook_secret else None
    url = registry.webhook_url(public_base_url, bot.platform, bot.external_id, secret)
    try:
        await adapter.set_webhook(url, adapter_secret)
    except MessengerSendError as exc:
        raise ApiError(code_for(exc.reason), _token_message(exc.reason)) from exc
    return path


async def delete_webhook(bot: MessengerBot) -> None:
    """Best effort. A revoked token must not stop the tenant disabling the bot locally."""
    adapter = adapter_for(bot.platform, unseal(bot.token_secret))
    try:
        await adapter.delete_webhook()
    except MessengerSendError:
        return


# --------------------------------------------------------------------------------- platform default
#
# One bot per platform may be tenant-less (`tenant_id IS NULL`). It is the fallback a chat can pair
# with when an organization runs no bot of its own, so it is deployed and trusted by a super-admin
# and never writable by a tenant — `register` refuses it for exactly that reason.


async def list_defaults(control: AsyncSession) -> list[MessengerBot]:
    """Every tenant-less bot, disabled ones included.

    Disabled rows stay in the list on purpose: an admin needs to see "this platform's bot was
    disabled" rather than an empty slot that looks like it was never set up.
    """
    return list(
        (
            await control.execute(
                select(MessengerBot)
                .where(MessengerBot.tenant_id.is_(None))
                .order_by(MessengerBot.platform)
            )
        ).scalars()
    )


async def set_default(
    control: AsyncSession,
    *,
    platform: str,
    token: str,
    label: str | None,
    created_by: UUID | None,
) -> MessengerBot:
    """Save or rotate the deployment's default bot for one platform.

    1. Validate first, as `register` does — a token the platform rejects is never sealed.
    2. Refuse a token whose bot is already owned by a *tenant*: taking it would break that
       organization's delivery, and the correct fix is for the admin to point at a different bot.
    3. Rotate the existing default if there is one (same `(platform, external_id)`), otherwise
       insert the tenant-less row. The partial unique index in `0175` is the backstop.
    """
    identity = await validate_token(platform, token)
    if not identity.external_id:
        raise ApiError(
            "messenger_bot_token_invalid",
            "این توکن شناسهٔ ربات برنگرداند؛ توکن ربات (نه توکن کاربر) را وارد کنید",
        )
    existing = (
        await control.execute(
            select(MessengerBot).where(
                MessengerBot.platform == platform,
                MessengerBot.external_id == identity.external_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None and existing.tenant_id is not None:
        raise ApiError(
            "messenger_bot_token_invalid",
            "این ربات متعلق به یک سازمان است؛ نمی‌توان آن را ربات پیش‌فرض کرد. "
            "از BotFather یک ربات تازه بسازید",
        )
    resolved_label = (label or "").strip() or identity.display_name or identity.username
    if existing is None:
        existing = MessengerBot(
            tenant_id=None,
            platform=platform,
            external_id=identity.external_id,
            label=resolved_label,
            token_secret=seal(token),
            token_hint=token_hint(token),
            status="active",
            created_by=created_by,
        )
        control.add(existing)
    else:
        existing.token_secret = seal(token)
        existing.token_hint = token_hint(token)
        existing.label = resolved_label
        existing.status = "active"
    await control.flush()
    return existing


async def get_default(control: AsyncSession, bot_id: UUID) -> MessengerBot:
    """Load a default bot by id, refusing a tenant-owned row.

    The `tenant_id IS NULL` test is part of the load so an admin handler cannot be handed a
    tenant's bot by guessing its id.
    """
    bot = await control.get(MessengerBot, bot_id)
    if bot is None or bot.tenant_id is not None:
        raise ApiError("not_found", "ربات پیش‌فرض پیدا نشد؛ فهرست را تازه کنید")
    return bot


async def default_status_view(bot: MessengerBot, *, enabled: bool) -> dict[str, Any]:
    """`view()` plus the per-platform enable flag, which is the only admin-only field."""
    return {**view(bot), "enabled": enabled}


# The enable flag lives beside the proxy settings, in `platform_settings`, because it is one small
# deployment-wide boolean per platform — not a row worth a table of its own.
ENABLED_PREFIX = "messenger.default.enabled."


async def enabled_platforms(control: AsyncSession) -> dict[str, bool]:
    """Read every per-platform flag in one query. Absent means disabled: a platform is switched on
    deliberately, never by accident."""
    rows = await control.execute(
        select(PlatformSetting).where(PlatformSetting.key.like(f"{ENABLED_PREFIX}%"))
    )
    truthy = {"1", "true", "yes", "on"}
    present = {
        row.key.removeprefix(ENABLED_PREFIX): row.value.strip().lower() in truthy
        for row in rows.scalars()
    }
    return {platform: present.get(platform, False) for platform in registry.PLATFORM_ORDER}


async def set_platform_enabled(control: AsyncSession, platform: str, enabled: bool) -> None:
    key = f"{ENABLED_PREFIX}{platform}"
    row = await control.get(PlatformSetting, key)
    value = "true" if enabled else "false"
    if row is None:
        control.add(PlatformSetting(key=key, value=value))
    else:
        row.value = value
    await control.flush()


# -------------------------------------------------------------------------------------- diagnosis
#
# "The proxy answers but the bot never replies" has four different causes — the platform switch,
# the token, the webhook registration, or the network path the platform itself takes back to us.
# A diagnosis names which one it is, using only values that are safe to show an admin: never the
# token, never a webhook secret, and never the provider's raw body.


def _safe_provider_text(value: object, secrets: tuple[str, ...]) -> str | None:
    """A provider message with every secret it might echo replaced."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()[:300]
    for secret in secrets:
        if secret:
            text = text.replace(secret, "***")
    return text


async def diagnose(
    bot: MessengerBot,
    *,
    platform_enabled: bool,
    public_base_url: str,
) -> dict[str, Any]:
    """A structured answer to "why doesn't the bot answer?", safe to return to the browser."""
    token = unseal(bot.token_secret) if bot.token_secret else ""
    adapter = registry.build_bot(bot.platform, token) if token else None
    result: dict[str, Any] = {
        "platform": bot.platform,
        "platform_available": registry.is_enabled(bot.platform),
        "platform_enabled": platform_enabled,
        "bot_status": bot.status,
        "webhook_secret_stored": bool(bot.webhook_secret),
        "public_base_url": public_base_url,
        "public_base_url_set": bool(public_base_url.strip()),
        "token": {"ok": False, "detail": "adapter is not available for this platform"},
        "webhook": {"supported": False},
    }
    if adapter is None:
        return result

    try:
        identity = await adapter.get_me()
    except MessengerSendError as exc:
        result["token"] = {"ok": False, "code": code_for(exc.reason), "detail": exc.detail}
    else:
        result["token"] = {
            "ok": True,
            "external_id": identity.external_id,
            "username": identity.username,
        }

    get_info = getattr(adapter, "get_webhook_info", None)
    if get_info is None:
        result["webhook"] = {
            "supported": False,
            "detail": (
                "این پیام‌رسان اطلاعات وبهوک را برنمی‌گرداند؛ دسترسی عمومی آدرس "
                "PUBLIC_BASE_URL و ثبت وبهوک را دستی بررسی کنید."
            ),
        }
        return result

    expected = registry.webhook_url(
        public_base_url, bot.platform, bot.external_id, bot.webhook_secret
    )
    try:
        info = await get_info()
    except MessengerSendError as exc:
        result["webhook"] = {
            "supported": True,
            "ok": False,
            "code": code_for(exc.reason),
            "detail": exc.detail,
        }
        return result

    actual = info.get("url") if isinstance(info.get("url"), str) else ""
    pending = info.get("pending_update_count")
    result["webhook"] = {
        "supported": True,
        "ok": bool(actual) and actual == expected,
        "registered": bool(actual),
        "url_matches_expected": actual == expected,
        "pending_update_count": pending if isinstance(pending, int) else None,
        "last_error_message": _safe_provider_text(
            info.get("last_error_message"), (token, bot.webhook_secret or "")
        ),
        # The message alone cannot tell a current failure from one from days ago; the date can.
        "last_error_date": (
            datetime.fromtimestamp(info["last_error_date"], UTC).isoformat()
            if isinstance(info.get("last_error_date"), int)
            else None
        ),
        "path": registry.webhook_path(bot.platform, bot.external_id),
    }
    return result


def view(bot: MessengerBot) -> dict[str, Any]:
    return {
        "id": str(bot.id),
        "platform": bot.platform,
        "label": bot.label,
        "token_hint": bot.token_hint,
        "external_id": bot.external_id,
        "status": bot.status,
        "webhook_registered": bool(bot.webhook_secret),
    }
