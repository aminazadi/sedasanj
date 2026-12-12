"""Account linking and platform-managed social authentication settings."""

import re
from typing import Any, Literal
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Request
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import MeetingsKeyDep, PublicSession, StaffDep, SuperAdminDep, UserDep, client_ip
from app.errors import ApiError
from app.models import SocialAuthLink, StaffUser, Tenant, User
from app.routers import phone_auth
from app.routers.social_auth import Code, Proof, _limit, _totp
from app.security import verify_password_async
from app.services import audit, jalase_accounts, messenger_proxy
from app.services import social_auth as flow_service
from app.services import social_providers as providers
from app.services.phone_identity import normalize_mobile

router = APIRouter(prefix="/v1", tags=["social-auth"])


class OwnerChange(BaseModel):
    password: SecretStr | None = None
    mobile_grant: str | None = Field(default=None, max_length=128)
    totp: Code | None = None


class OwnerConnect(Proof, OwnerChange):
    pass


class ProviderSettings(BaseModel):
    client_id: str = Field(max_length=256)
    secret: SecretStr | None = None
    surfaces: list[providers.Surface] = Field(max_length=len(providers.SURFACES))


class EmailSettings(BaseModel):
    sender: EmailStr
    smtp_url: SecretStr | None = None


class ConfirmProvider(OwnerChange, ProviderSettings):
    pass


class ConfirmEmail(OwnerChange, EmailSettings):
    pass


class SocialProxyUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    enabled: bool | None = None
    scheme: Literal["socks5", "socks5h", "http", "https"] | None = None
    host: str | None = Field(default=None, max_length=253)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = Field(default=None, max_length=128)
    # Write-only: an empty string clears it, `null` (omitted) leaves the stored password alone.
    password: str | None = Field(default=None, max_length=256)


class SocialProxyTest(BaseModel):
    model_config = {"extra": "forbid"}
    platform: Literal["telegram", "bale"]


# Social sign-in has its own proxy routes, separate from the messenger bot egress.
SOCIAL_PROXY_LABELS = {"telegram": "ورود با تلگرام", "iran": "ورود با بله"}
SOCIAL_PROXY_PLATFORMS = {"telegram": "telegram", "iran": "bale"}


def _proxy_view(state: messenger_proxy.ProxyState) -> dict[str, Any]:
    """Everything the admin form needs, and nothing it must not have."""
    return {
        "route": state.route,
        "label": SOCIAL_PROXY_LABELS[state.route],
        "platform": SOCIAL_PROXY_PLATFORMS[state.route],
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
    }


async def _step_up(
    session: AsyncSession, request: Request, actor: User | StaffUser, form: OwnerChange
) -> None:
    await _limit(request, f"account:{actor.id}", 10)
    if isinstance(actor, StaffUser) and actor.disabled_at is not None:
        raise ApiError("unauthorized", "با حساب فعال کارکنان وارد شوید.")
    if form.mobile_grant and isinstance(actor, User) and actor.mobile_number:
        await phone_auth.consume_verified_mobile(
            session, form.mobile_grant, normalize_mobile(actor.mobile_number)
        )
    elif not form.password or not await verify_password_async(
        actor.password_hash, form.password.get_secret_value()
    ):
        raise ApiError("unauthorized", "برای ادامه، گذرواژه یا شمارهٔ حساب را تأیید کنید.")
    _totp(actor, form.totp)


async def _owner_links(
    session: AsyncSession, *, user: UUID | None = None, staff: UUID | None = None
) -> dict[str, Any]:
    condition = SocialAuthLink.user_id == user if user else SocialAuthLink.staff_id == staff
    rows = (await session.scalars(select(SocialAuthLink.provider).where(condition))).all()
    return {"providers": list(rows)}


async def _owner_connect(
    session: AsyncSession,
    request: Request,
    actor: User | StaffUser,
    payload: OwnerConnect,
    scope: str,
) -> None:
    flow = await flow_service.load(session, payload.flow_id, payload.proof)
    await _step_up(session, request, actor, payload)
    if flow_service.realm(flow.surface) != scope:
        raise flow_service.expired()
    await flow_service.connect(session, flow, actor.id)
    await session.delete(flow)
    await audit.record(
        session,
        actor_type="staff" if scope == "staff" else "user",
        actor_id=actor.id,
        tenant_id=actor.tenant_id if isinstance(actor, User) else None,
        action="social.link",
        payload={"provider": flow.provider},
        ip=client_ip(request),
    )


async def _owner_disconnect(
    session: AsyncSession,
    request: Request,
    actor: User | StaffUser,
    provider: providers.Provider,
    payload: OwnerChange,
) -> None:
    await _step_up(session, request, actor, payload)
    condition = (
        SocialAuthLink.user_id == actor.id
        if isinstance(actor, User)
        else SocialAuthLink.staff_id == actor.id
    )
    await session.execute(
        delete(SocialAuthLink).where(condition, SocialAuthLink.provider == provider)
    )
    await audit.record(
        session,
        actor_type="user" if isinstance(actor, User) else "staff",
        actor_id=actor.id,
        tenant_id=actor.tenant_id if isinstance(actor, User) else None,
        action="social.unlink",
        payload={"provider": provider},
        ip=client_ip(request),
    )


@router.get("/auth/social-links")
async def customer_links(principal: UserDep, session: PublicSession) -> dict[str, Any]:
    return await _owner_links(session, user=principal.id)


@router.post("/auth/social-links", status_code=204)
async def customer_connect(
    payload: OwnerConnect, request: Request, principal: UserDep, session: PublicSession
) -> None:
    actor = await session.get(User, principal.id, with_for_update=True)
    if not actor:
        raise flow_service.expired()
    tenant = await session.get(Tenant, actor.tenant_id)
    if not tenant or tenant.product != "sedasanj":
        raise flow_service.expired()
    await _owner_connect(session, request, actor, payload, tenant.product)


@router.post("/auth/social-links/{provider}/disconnect", status_code=204)
async def customer_disconnect(
    provider: providers.Provider,
    payload: OwnerChange,
    request: Request,
    principal: UserDep,
    session: PublicSession,
) -> None:
    actor = await session.get(User, principal.id, with_for_update=True)
    if not actor:
        raise flow_service.expired()
    await _owner_disconnect(session, request, actor, provider, payload)


@router.get("/admin/auth/social-links")
async def staff_links(principal: StaffDep, session: PublicSession) -> dict[str, Any]:
    return await _owner_links(session, staff=principal.id)


@router.post("/admin/auth/social-links", status_code=204)
async def staff_connect(
    payload: OwnerConnect, request: Request, principal: StaffDep, session: PublicSession
) -> None:
    actor = await session.get(StaffUser, principal.id, with_for_update=True)
    if not actor:
        raise flow_service.expired()
    await _owner_connect(session, request, actor, payload, "staff")


@router.post("/admin/auth/social-links/{provider}/disconnect", status_code=204)
async def staff_disconnect(
    provider: providers.Provider,
    payload: OwnerChange,
    request: Request,
    principal: StaffDep,
    session: PublicSession,
) -> None:
    actor = await session.get(StaffUser, principal.id, with_for_update=True)
    if not actor:
        raise flow_service.expired()
    await _owner_disconnect(session, request, actor, provider, payload)


async def _personal_owner(principal: MeetingsKeyDep, session: PublicSession) -> User:
    actor = (
        await session.get(User, principal.user_id, with_for_update=True)
        if principal.user_id
        else None
    )
    tenant = await session.get(Tenant, actor.tenant_id) if actor else None
    if (
        not actor
        or not tenant
        or tenant.product != jalase_accounts.PRODUCT
        or tenant.status != "active"
    ):
        raise ApiError("unauthorized", "ابتدا وارد حساب شخصی جلسه‌نگار شوید.")
    return actor


@router.get("/jalase-negar/auth/social-links")
async def personal_links(principal: MeetingsKeyDep, session: PublicSession) -> dict[str, Any]:
    actor = await _personal_owner(principal, session)
    return await _owner_links(session, user=actor.id)


@router.post("/jalase-negar/auth/social-links", status_code=204)
async def personal_connect(
    payload: OwnerConnect,
    request: Request,
    principal: MeetingsKeyDep,
    session: PublicSession,
) -> None:
    actor = await _personal_owner(principal, session)
    await _owner_connect(session, request, actor, payload, jalase_accounts.PRODUCT)


@router.post("/jalase-negar/auth/social-links/{provider}/disconnect", status_code=204)
async def personal_disconnect(
    provider: providers.Provider,
    payload: OwnerChange,
    request: Request,
    principal: MeetingsKeyDep,
    session: PublicSession,
) -> None:
    actor = await _personal_owner(principal, session)
    await _owner_disconnect(session, request, actor, provider, payload)


@router.get("/admin/social-auth")
async def read_settings(_principal: SuperAdminDep, session: PublicSession) -> dict[str, Any]:
    result = {}
    for key in providers.PROVIDERS:
        config = await providers.setting(session, key)
        result[key] = {
            "client_id": config.get("client_id", ""),
            "surfaces": config.get("surfaces", []),
            "configured": bool(config.get("secret")),
            "callback": providers.callback_url(key) if key in providers.OAUTH else None,
        }
    email = await providers.setting(session, "email")
    proxy = await messenger_proxy.load_with(session, namespace="social")
    return {
        "providers": result,
        "email": {
            "sender": email.get("sender", ""),
            "configured": bool(email.get("secret")),
        },
        "proxy": [_proxy_view(proxy[route]) for route in messenger_proxy.ROUTES],
    }


@router.put("/admin/social-auth/proxy/{route}")
async def set_proxy(
    route: str,
    payload: SocialProxyUpdate,
    request: Request,
    principal: SuperAdminDep,
    session: PublicSession,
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
        namespace="social",
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=principal.id,
        action="social.proxy.update",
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
    return _proxy_view(state)


@router.post("/admin/social-auth/proxy/{route}/test")
async def test_proxy(
    route: str,
    payload: SocialProxyTest,
    _principal: SuperAdminDep,
) -> dict[str, Any]:
    """Dial the provider's OAuth host through this route and report the outcome."""
    if route not in messenger_proxy.ROUTES:
        raise ApiError("not_found", "مسیر پروکسی پیدا نشد.")
    if SOCIAL_PROXY_PLATFORMS[route] != payload.platform:
        raise ApiError(
            "messenger_proxy_invalid",
            "این سرویس از این مسیر عبور نمی‌کند؛ مسیر درست را آزمایش کنید.",
        )
    result = await messenger_proxy.probe(route, payload.platform, namespace="social")
    return {
        "ok": result.ok,
        "latency_ms": result.latency_ms,
        "detail": result.detail,
        "platform": payload.platform,
        "route": route,
    }


@router.post("/admin/social-auth/{provider}/test")
async def test_provider(
    provider: providers.Provider,
    request: Request,
    _principal: SuperAdminDep,
    session: PublicSession,
) -> dict[str, bool]:
    await _limit(request, "provider-test", 10)
    stored = await providers.setting(session, provider)
    if not stored.get("client_id") or not stored.get("secret"):
        raise ApiError("invalid_request", "شناسه و کلید سرویس را ابتدا ذخیره کنید.")
    addresses = {
        "google": providers.OAUTH["google"].jwks,
        "github": "https://api.github.com/meta",
        "telegram": providers.OAUTH["telegram"].jwks,
        "bazaar": providers.OAUTH["bazaar"].authorization,
    }
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            if provider == "bale":
                token = providers.secret(stored["secret"])
                answer = await client.get(f"https://tapi.bale.ai/bot{token}/getMe")
                answer.raise_for_status()
                result = answer.json()
                if (
                    result.get("ok") is not True
                    or result.get("result", {}).get("username", "").lower() != stored["client_id"]
                ):
                    raise providers.failure()
            else:
                answer = await client.get(addresses[provider])
                answer.raise_for_status()
    except (httpx.HTTPError, ValueError):
        raise providers.failure() from None
    return {"reachable": True}


@router.put("/admin/social-auth/email", status_code=204)
async def set_email(
    payload: ConfirmEmail, request: Request, principal: SuperAdminDep, session: PublicSession
) -> None:
    actor = await session.get(StaffUser, principal.id, with_for_update=True)
    if not actor:
        raise flow_service.expired()
    await _step_up(session, request, actor, payload)
    current = await providers.setting(session, "email")
    if payload.smtp_url:
        value = payload.smtp_url.get_secret_value().strip()
        address = urlsplit(value)
        if address.scheme not in {"smtp", "smtps"} or not address.hostname:
            raise ApiError("invalid_request", "یک نشانی SMTP معتبر با TLS وارد کنید.")
        current["secret"] = providers.protected(value)
    await providers.save_setting(session, "email", {**current, "sender": str(payload.sender)})
    await audit.record(
        session, actor_type="staff", actor_id=actor.id, action="social.email_settings"
    )


@router.put("/admin/social-auth/{provider}", status_code=204)
async def set_provider(
    provider: providers.Provider,
    payload: ConfirmProvider,
    request: Request,
    principal: SuperAdminDep,
    session: PublicSession,
) -> None:
    actor = await session.get(StaffUser, principal.id, with_for_update=True)
    if not actor:
        raise flow_service.expired()
    await _step_up(session, request, actor, payload)
    config = await providers.setting(session, provider)
    current_id = config.get("client_id")
    client_id = (
        payload.client_id.strip().removeprefix("@").lower()
        if provider == "bale"
        else payload.client_id.strip()
    )
    if current_id and client_id != current_id:
        existing = await session.scalar(
            select(SocialAuthLink.id).where(SocialAuthLink.provider == provider).limit(1)
        )
        if existing:
            raise flow_service.conflict()
    if payload.secret and payload.secret.get_secret_value().strip():
        raw_secret = payload.secret.get_secret_value().strip()
        if provider == "bale" and not re.fullmatch(r"[a-zA-Z0-9_:-]{10,256}", raw_secret):
            raise ApiError("invalid_request", "توکن دریافتی از بازوی بله را بررسی کنید.")
        config["secret"] = providers.protected(raw_secret)
    if payload.surfaces and (not client_id or not config.get("secret")):
        raise ApiError("invalid_request", "شناسه و کلید سرویس را در تنظیمات وارد کنید.")
    if provider == "bale" and payload.surfaces:
        token = providers.secret(config["secret"])
        if not re.fullmatch(r"[a-zA-Z0-9_]{3,64}", client_id) or not re.fullmatch(
            r"[a-zA-Z0-9_:-]{10,256}", token
        ):
            raise ApiError("invalid_request", "نام بازو و توکن دریافتی از بله را بررسی کنید.")
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                ident = await client.get(f"https://tapi.bale.ai/bot{token}/getMe")
                hook = await client.get(f"https://tapi.bale.ai/bot{token}/getWebhookInfo")
                if (
                    ident.json().get("result", {}).get("username", "").lower() != client_id.lower()
                    or hook.json().get("ok") is not True
                    or hook.json().get("result", {}).get("url")
                ):
                    raise providers.failure()
        except (httpx.HTTPError, ValueError):
            raise providers.failure() from None
    await providers.save_setting(
        session,
        provider,
        {
            **config,
            "client_id": client_id,
            "surfaces": list(dict.fromkeys(payload.surfaces)),
            "revision": uuid4().hex,
        },
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=actor.id,
        action="social.provider_settings",
        payload={"provider": provider, "surfaces": payload.surfaces},
    )
