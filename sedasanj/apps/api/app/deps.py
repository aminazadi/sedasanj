from __future__ import annotations

import hmac
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

import jwt
from fastapi import Depends, Header, Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import session_scope
from app.errors import ApiError
from app.logging import log_context
from app.metrics import db_stage_seconds
from app.models import ApiKey, StaffUser, Tenant, User
from app.security import API_KEY_PREFIX, decode_access_token, hash_api_key
from app.services import audit, panel_access, ratelimit
from app.services.api_scopes import ip_allowed

logger = logging.getLogger(__name__)

LAST_USED_WRITE_INTERVAL = timedelta(seconds=60)

PrincipalKind = Literal["user", "staff", "api_key"]


@dataclass(frozen=True)
class Principal:
    kind: PrincipalKind
    id: UUID
    tenant_id: UUID | None
    role: str
    mobile_number: str | None = None
    extension: str | None = None
    scopes: frozenset[str] = frozenset()
    # Set only for personal mobile tokens (api_keys.kind = 'mobile').
    user_id: UUID | None = None
    key_kind: str | None = None
    panel_permissions: frozenset[str] | None = None


def settings_dep() -> Settings:
    return get_settings()


SettingsDep = Annotated[Settings, Depends(settings_dep)]


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ApiError("unauthorized", "missing bearer token")
    return authorization.split(" ", 1)[1].strip()


async def current_user(
    request: Request, authorization: Annotated[str | None, Header()] = None
) -> Principal:
    auth_started = time.perf_counter()
    if (
        authorization is None
        and request.method == "GET"
        and request.url.path.endswith("/audio/content")
        and request.url.path.startswith("/v1/calls/")
    ):
        token = request.cookies.get("call_audio_access", "")
    else:
        token = _bearer(authorization)
    try:
        claims = decode_access_token(token)
    except jwt.PyJWTError as exc:
        raise ApiError("unauthorized", "invalid or expired token") from exc
    if claims.get("actor") != "user" or not claims.get("tenant_id"):
        raise ApiError("unauthorized", "tenant token required")

    tenant_id = UUID(str(claims["tenant_id"]))
    async with session_scope(None, staff=True) as session:
        user = await session.get(User, UUID(str(claims["sub"])))
        if user is None or user.tenant_id != tenant_id:
            raise ApiError("unauthorized", "user no longer exists")
        await _assert_tenant_active(tenant_id, session)
        principal = Principal(
            kind="user",
            id=user.id,
            tenant_id=tenant_id,
            role=user.role,
            mobile_number=user.mobile_number,
            extension=user.extension,
            panel_permissions=frozenset(
                panel_access.effective_sections(user.role, user.panel_permissions)
            ),
        )
    log_context(tenant_id=str(principal.tenant_id))
    request.state.principal = principal
    panel_access.assert_request_access(principal, request.url.path, request.method)
    db_stage_seconds.labels(stage="auth").observe(time.perf_counter() - auth_started)
    await _enforced_rate_limit(f"user:{principal.id}", get_settings().rate_limit_reads_per_minute)
    return principal


async def current_staff(
    request: Request, authorization: Annotated[str | None, Header()] = None
) -> Principal:
    token = _bearer(authorization)
    try:
        claims = decode_access_token(token)
    except jwt.PyJWTError as exc:
        raise ApiError("unauthorized", "invalid or expired token") from exc
    if claims.get("actor") != "staff":
        raise ApiError("forbidden", "staff token required")

    staff_id = UUID(str(claims["sub"]))
    async with session_scope(None, staff=True) as session:
        staff = await session.get(StaffUser, staff_id)
        if staff is None or staff.disabled_at is not None:
            raise ApiError("unauthorized", "staff user no longer exists")
        # The role is read from the database, never trusted from the token, so a demotion
        # takes effect immediately instead of when the access token expires.
        staff_role = str(staff.role)
    principal = Principal(kind="staff", id=staff_id, tenant_id=None, role=staff_role)
    request.state.principal = principal
    return principal


async def current_api_key(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header()] = None,
) -> Principal:
    auth_started = time.perf_counter()
    secret: str | None = None
    if authorization and authorization.lower().startswith("bearer "):
        secret = authorization.split(" ", 1)[1].strip() or None
    if not secret and x_api_key:
        secret = x_api_key.strip() or None
    if not secret:
        raise ApiError("unauthorized", "missing api key")
    key_hash = hash_api_key(secret)
    async with session_scope(None, staff=True) as session:
        api_key = (
            await session.execute(
                select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.revoked_at.is_(None))
            )
        ).scalar_one_or_none()
        if api_key is None:
            raise ApiError("unauthorized", "invalid api key")
        source_ip = client_ip(request)
        now = datetime.now(UTC)
        denial: ApiError | None = None
        if api_key.expires_at is not None and api_key.expires_at <= now:
            denial = ApiError(
                "api_key_expired",
                "این کلید API منقضی شده است؛ در بخش کلیدهای API کلید جدید بسازید",
            )
        elif not ip_allowed(list(api_key.allowed_cidrs), source_ip):
            denial = ApiError(
                "ip_not_allowed",
                "آدرس درخواست‌دهنده مجاز نیست؛ فهرست IPهای کلید را اصلاح کنید",
            )
        if denial is not None:
            await audit.record(
                session,
                actor_type="api_key",
                actor_id=api_key.id,
                tenant_id=api_key.tenant_id,
                action=f"api_key.denied.{denial.code}",
                payload={"api_key_id": str(api_key.id)},
                ip=source_ip,
            )
            await session.commit()
            raise denial
        # Throttle the hot-path write: one update per key per minute is enough for "last used".
        if api_key.last_used_at is None or now - api_key.last_used_at >= LAST_USED_WRITE_INTERVAL:
            await session.execute(
                update(ApiKey)
                .where(ApiKey.id == api_key.id)
                .values(last_used_at=now, last_used_ip=source_ip)
            )
        tenant_id = api_key.tenant_id
        await _assert_tenant_active(tenant_id, session)
        key_id = api_key.id
        scopes = frozenset(api_key.scopes)
        key_user_id = api_key.user_id
        key_kind = api_key.kind
        key_panel_permissions = None
        if key_kind == "mobile":
            owner = await session.get(User, key_user_id)
            if owner is None or owner.tenant_id != tenant_id:
                raise ApiError("unauthorized", "mobile token owner no longer exists")
            key_panel_permissions = frozenset(
                panel_access.effective_sections(owner.role, owner.panel_permissions)
            )

    log_context(tenant_id=str(tenant_id))
    principal = Principal(
        kind="api_key",
        id=key_id,
        tenant_id=tenant_id,
        role="agent",
        scopes=scopes,
        user_id=key_user_id,
        key_kind=key_kind,
        panel_permissions=key_panel_permissions,
    )
    panel_access.assert_request_access(principal, request.url.path, request.method)
    request.state.principal = principal
    db_stage_seconds.labels(stage="auth").observe(time.perf_counter() - auth_started)
    return principal


async def _deny_scope(request: Request, principal: Principal, scope: str) -> ApiError:
    async with session_scope(None, staff=True) as session:
        await audit.record(
            session,
            actor_type="api_key",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="api_key.denied.api_key_scope_denied",
            payload={"scope": scope, "path": request.url.path},
            ip=client_ip(request),
        )
    return ApiError(
        "api_key_scope_denied",
        f"این کلید دسترسی {scope} ندارد؛ آن را به کلید اضافه کنید",
    )


async def _enforced_rate_limit(bucket: str, limit: int) -> None:
    started = time.perf_counter()
    try:
        await ratelimit.enforce(bucket, limit)
    finally:
        db_stage_seconds.labels(stage="rate_limit").observe(time.perf_counter() - started)


async def _enforce_scope(request: Request, principal: Principal, scope: str) -> Principal:
    if scope not in principal.scopes:
        raise await _deny_scope(request, principal, scope)
    # Reads and writes have separate budgets so a polling CRM cannot starve call uploads.
    # Module update checks are their own budget: they run on every module page load and
    # poll, and they used to share the 30/min ingest bucket, so opening the admin page
    # could make the PBX's call uploads (and its outage backlog) hit 429.
    settings = get_settings()
    if scope == "module:sync":
        bucket, limit = f"key-module:{principal.id}", settings.rate_limit_reads_per_minute
    elif scope.endswith(":read"):
        bucket, limit = f"key-read:{principal.id}", settings.rate_limit_reads_per_minute
    else:
        bucket, limit = f"key:{principal.id}", settings.rate_limit_uploads_per_minute
    await _enforced_rate_limit(bucket, limit)
    return principal


def require_scope(scope: str) -> Callable[..., Awaitable[Principal]]:
    """API-key route guard. A key without `scope` is refused and the refusal is audited."""

    async def dependency(
        request: Request, principal: Annotated[Principal, Depends(current_api_key)]
    ) -> Principal:
        return await _enforce_scope(request, principal, scope)

    return dependency


async def _enforce_mobile(request: Request, principal: Principal, scope: str) -> Principal:
    """Personal mobile-token guard: right scope, a `mobile` key and the user it belongs to."""
    if scope not in principal.scopes or principal.key_kind != "mobile" or principal.user_id is None:
        # The reason is logged (never the token) so a 403 on the app can be traced to its cause.
        logger.warning(
            "mobile_key_denied path=%s scope=%s scope_ok=%s kind=%s has_user=%s key_id=%s",
            request.url.path,
            scope,
            scope in principal.scopes,
            principal.key_kind,
            principal.user_id is not None,
            principal.id,
        )
        raise await _deny_scope(request, principal, scope)
    # One budget per device token, separate from integration-key traffic.
    await _enforced_rate_limit(
        f"meeting-chunk:{principal.id}", get_settings().rate_limit_meeting_chunks_per_minute
    )
    return principal


def require_mobile_scope(scope: str) -> Callable[..., Awaitable[Principal]]:
    """Like `require_scope`, but only for personal mobile tokens (api_keys.kind = 'mobile')."""

    async def dependency(
        request: Request, principal: Annotated[Principal, Depends(current_api_key)]
    ) -> Principal:
        return await _enforce_mobile(request, principal, scope)

    return dependency


async def current_meeting_actor(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header()] = None,
) -> Principal:
    """Panel JWT or the app's personal token; used by routes both clients read."""
    bearer = (
        authorization.split(" ", 1)[1].strip()
        if (authorization and authorization.lower().startswith("bearer "))
        else ""
    )
    if x_api_key or bearer.startswith(API_KEY_PREFIX):
        key_principal = await current_api_key(request, authorization, x_api_key)
        return await _enforce_mobile(request, key_principal, "meetings:write")
    return await current_user(request, authorization)


def _check_tenant_status(tenant: Tenant | None) -> None:
    """Same refusals for every caller, whether the row was loaded in its own or a shared session."""
    if tenant is None:
        raise ApiError("unauthorized", "tenant not found")
    if tenant.status == "maintenance_readonly":
        raise ApiError(
            "tenant_database_maintenance",
            "دیتابیس سازمان در حال نگهداری است. چند لحظه بعد دوباره تلاش کنید.",
            retryable=True,
            retry_after=30,
        )
    if tenant.status != "active":
        raise ApiError("tenant_suspended", f"tenant is {tenant.status}")


async def _assert_tenant_active(tenant_id: UUID, session: AsyncSession | None = None) -> None:
    """Refuse work for a tenant that is not active.

    Reuses the caller's session when given, so the check adds no transaction
    of its own on the request path.
    """
    if session is not None:
        _check_tenant_status(await session.get(Tenant, tenant_id))
        return
    async with session_scope(None, staff=True) as staff_session:
        _check_tenant_status(await staff_session.get(Tenant, tenant_id))


def require_roles(*roles: str) -> Callable[[Principal], Principal]:
    def dependency(principal: Annotated[Principal, Depends(current_user)]) -> Principal:
        if principal.role not in roles:
            raise ApiError("forbidden", f"role {principal.role} may not perform this action")
        return principal

    return dependency


def require_staff_roles(*roles: str) -> Callable[[Principal], Principal]:
    """§12: `support` may operate tenants but not reshape the platform."""

    def dependency(principal: Annotated[Principal, Depends(current_staff)]) -> Principal:
        if principal.role not in roles:
            raise ApiError("forbidden", f"staff role {principal.role} may not perform this action")
        return principal

    return dependency


async def tenant_session(
    principal: Annotated[Principal, Depends(current_user)],
) -> AsyncIterator[AsyncSession]:
    async with session_scope(principal.tenant_id) as session:
        yield session


async def metered_session(
    principal: Annotated[Principal, Depends(current_api_key)],
) -> AsyncIterator[AsyncSession]:
    from app.services.api_pricing import charge, rate

    tenant = principal.tenant_id
    assert tenant
    async with session_scope(None, staff=True) as control:
        policy = await rate(control, tenant)
    async with session_scope(tenant) as session:
        yield session
        await charge(session, tenant, policy, principal.id)


MeteredSession = Annotated[AsyncSession, Depends(metered_session, scope="function")]


async def api_key_session(
    principal: Annotated[Principal, Depends(current_api_key)],
) -> AsyncIterator[AsyncSession]:
    async with session_scope(principal.tenant_id) as session:
        yield session


async def staff_session(
    principal: Annotated[Principal, Depends(current_staff)],
) -> AsyncIterator[AsyncSession]:
    async with session_scope(None, staff=True) as session:
        yield session


async def public_session() -> AsyncIterator[AsyncSession]:
    """Used by login/refresh, which must look users up before a tenant is known."""
    async with session_scope(None, staff=True) as session:
        yield session


async def control_session(
    principal: Annotated[Principal, Depends(current_user)],
) -> AsyncIterator[AsyncSession]:
    async with session_scope(None, staff=True) as session:
        yield session


UserDep = Annotated[Principal, Depends(current_user)]
OrgAdminDep = Annotated[Principal, Depends(require_roles("org_admin"))]
OperatorDep = Annotated[Principal, Depends(require_roles("org_admin", "operator"))]
StaffDep = Annotated[Principal, Depends(current_staff)]
SuperAdminDep = Annotated[Principal, Depends(require_staff_roles("super_admin"))]
ApiKeyDep = Annotated[Principal, Depends(current_api_key)]
IngestKeyDep = Annotated[Principal, Depends(require_scope("ingest:write"))]
CrmKeyDep = Annotated[Principal, Depends(require_scope("crm:write"))]
ModuleKeyDep = Annotated[Principal, Depends(require_scope("module:sync"))]
CallAudioKeyDep = Annotated[Principal, Depends(require_scope("calls:audio:read"))]
CallTranscriptKeyDep = Annotated[Principal, Depends(require_scope("calls:transcript:read"))]
CallsReadKeyDep = Annotated[Principal, Depends(require_scope("calls:read"))]
ContactsReadKeyDep = Annotated[Principal, Depends(require_scope("contacts:read"))]
MeetingsKeyDep = Annotated[Principal, Depends(require_mobile_scope("meetings:write"))]
MeetingActorDep = Annotated[Principal, Depends(current_meeting_actor)]
TenantSession = Annotated[AsyncSession, Depends(tenant_session)]
ApiKeySession = Annotated[AsyncSession, Depends(api_key_session)]
StaffSession = Annotated[AsyncSession, Depends(staff_session)]
PublicSession = Annotated[AsyncSession, Depends(public_session)]
ControlSession = Annotated[AsyncSession, Depends(control_session)]


def client_ip(request: Request) -> str | None:
    # uvicorn --proxy-headers already resolves X-Forwarded-For from trusted proxies.
    return request.client.host if request.client else None


async def internal_logs_access(request: Request, settings: SettingsDep) -> str:
    presented = request.headers.get("x-internal-token")
    configured = settings.mcp_internal_token
    if not configured or not presented or not hmac.compare_digest(presented, configured):
        raise ApiError("unauthorized", "check that the API and MCP use the same MCP_INTERNAL_TOKEN")
    return "internal"


InternalLogsDep = Annotated[str, Depends(internal_logs_access)]
