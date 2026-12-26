from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Annotated, Any, cast
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from fastapi import APIRouter, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import and_, case, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings, normalize_api_key
from app.db import (
    operational_tenant_ids,
    resolve_tenant_for_job,
    routable_tenant_ids,
    session_scope,
)
from app.deps import PublicSession, StaffDep, StaffSession, SuperAdminDep, client_ip
from app.errors import ApiError
from app.models import (
    AnalysisRun,
    AuditEvent,
    Call,
    CallKnowledge,
    Job,
    JobOutbox,
    LedgerEntry,
    Package,
    Plan,
    PlanVersion,
    PlatformSetting,
    StaffRefreshToken,
    StaffUser,
    Subscription,
    Tenant,
    TenantBackup,
    TenantBalanceCache,
    TenantDatabaseRegistry,
    TenantDataMigration,
    TenantProvisioningJob,
    TokenGrant,
    Transcript,
    TranscriptChunk,
    TranscriptRevision,
    User,
)
from app.schemas import (
    AuditEventOut,
    BifrostConnectionInput,
    DeepSeekConnectionInput,
    JobOut,
    JobsRequeueBulk,
    KnowledgeRetryRequest,
    LoginRequest,
    LoginStep,
    NineRouterConnectionInput,
    OpenAIConnectionInput,
    PackageCreate,
    PackageOut,
    PackageUpdate,
    PlatformKpis,
    ProviderModelOut,
    RefreshRequest,
    SettingsUpdate,
    StaffCreate,
    StaffPasswordReset,
    StaffRoleUpdate,
    StaffSensitiveAction,
    TenantCreate,
    TenantDetail,
    TenantOut,
    TenantUpdate,
    TokenPair,
    TopupCreate,
    TotpCheck,
    TotpDisable,
    TotpSetup,
    TotpStatus,
    UserOut,
)
from app.security import (
    create_access_token,
    generate_refresh_token,
    generate_totp_secret,
    hash_password_async,
    hash_refresh_token,
    totp_uri,
    verify_password_async,
    verify_totp,
)
from app.services import (
    analysis_runs,
    audit,
    auth_cookies,
    billing,
    entitlements,
    knowledge,
    maintenance,
    org_knowledge,
    outbox,
    processing_events,
    progress,
    queue,
    ratelimit,
    storage_gifts,
    token_quota,
)
from app.services.audio import DENOISER_MODELS, ENHANCEMENT_MODELS
from app.services.commerce_settings import get_commerce_settings
from app.services.llm_chain import CHAIN_KEYS, ChainStep, capability_chain
from app.services.ninerouter import (
    BIFROST,
    DEEPSEEK,
    NINE_ROUTER,
    OPENAI,
    BifrostClient,
    DeepSeekClient,
    GatewayClient,
    NineRouterClient,
    OpenAIClient,
    is_direct,
)
from app.services.platform import (
    COACH_PROMPT_KEY,
    CONTACT_SUMMARY_PROMPT_KEY,
    DEFAULT_TINYASR_MODEL,
    EXTRACT_PROMPT_KEY,
    MEETING_PROMPT_KEY,
    PUBLIC_ASSISTANT_INSTRUCTIONS_KEY,
    assert_provider_host_public,
    effective_models,
    normalize_provider_base_url,
    resolve_provider_settings,
    settings_public_view,
    validate_local_asr,
)
from app.services.platform_secrets import decrypt_secret, encrypt_secret
from app.services.provider_errors import ProviderError
from app.services.storage_inventory import (
    StaffStorageUsage,
    StorageObservation,
    storage_observation,
    storage_usage,
)
from app.services.tenant_backup_restore import VERIFIED_RESTORE_ACTION
from app.services.tenant_backups import backup_error_info
from app.services.tenant_provisioning import migration_error_info, rollback_tenant
from app.services.transcript_corrections import CorrectionClient, validate_result
from app.services.voicesanj import VoiceSanjClient
from worker_llm.client import available_prompt_versions

router = APIRouter(prefix="/v1/admin", tags=["admin"])
logger = logging.getLogger(__name__)

QUEUE_BY_KIND = {
    "asr": (queue.QUEUE_ASR, queue.JOB_ASR),
    "correction": (queue.QUEUE_LLM, queue.JOB_CORRECTION),
    "emotion": (queue.QUEUE_EMOTION, queue.JOB_EMOTION),
    "llm": (queue.QUEUE_LLM, queue.JOB_LLM),
    "notify": (queue.QUEUE_NOTIFY, queue.JOB_NOTIFY),
}


async def _verify_sensitive_staff_action(
    session: AsyncSession, principal: Any, current_password: str, totp_code: str | None
) -> StaffUser:
    account = await session.get(StaffUser, principal.id)
    password_ok = account is not None and await verify_password_async(
        account.password_hash, current_password
    )
    if account is None or not password_ok:
        raise ApiError("unauthorized", "current password is invalid")
    if account.totp_secret and not verify_totp(account.totp_secret, totp_code):
        raise ApiError("unauthorized", "two-factor code is invalid")
    return account


@router.post("/auth/check", response_model=LoginStep)
async def check_login(payload: LoginRequest, session: PublicSession) -> LoginStep:
    await ratelimit.enforce(f"staff-login-check:{payload.email.lower()}", 10)
    staff = (
        await session.execute(select(StaffUser).where(StaffUser.email == payload.email))
    ).scalar_one_or_none()
    password_ok = staff is not None and await verify_password_async(
        staff.password_hash, payload.password
    )
    if staff is None or staff.disabled_at is not None or not password_ok:
        raise ApiError("unauthorized", "email or password is incorrect")

    return LoginStep(requires_totp=bool(staff.totp_secret))


@router.get("/auth/totp", response_model=TotpStatus)
async def totp_status(session: StaffSession, principal: StaffDep) -> TotpStatus:
    account = await session.get(StaffUser, principal.id)
    return TotpStatus(enabled=bool(account and account.totp_secret))


@router.post("/auth/totp/setup", response_model=TotpSetup)
async def totp_setup(session: StaffSession, principal: StaffDep) -> TotpSetup:
    account = await session.get(StaffUser, principal.id, with_for_update=True)
    if account is None or account.totp_secret:
        raise ApiError("invalid_request", "two-factor authentication is already enabled")
    account.totp_pending_secret = generate_totp_secret()
    return TotpSetup(
        secret=account.totp_pending_secret, uri=totp_uri(account.totp_pending_secret, account.email)
    )


@router.post("/auth/totp/enable", response_model=TotpStatus)
async def totp_enable(payload: TotpCheck, session: StaffSession, principal: StaffDep) -> TotpStatus:
    account = await session.get(StaffUser, principal.id, with_for_update=True)
    if account is None or account.totp_secret or not account.totp_pending_secret:
        raise ApiError("invalid_request", "start two-factor setup first")
    if not verify_totp(account.totp_pending_secret, payload.code):
        raise ApiError("unauthorized", "two-factor code is invalid")
    account.totp_secret = account.totp_pending_secret
    account.totp_pending_secret = None
    return TotpStatus(enabled=True)


@router.post("/auth/totp/disable", response_model=TotpStatus)
async def totp_disable(
    payload: TotpDisable, session: StaffSession, principal: StaffDep
) -> TotpStatus:
    account = await session.get(StaffUser, principal.id, with_for_update=True)
    password_ok = account is not None and await verify_password_async(
        account.password_hash, payload.password
    )
    if (
        account is None
        or not account.totp_secret
        or not password_ok
        or not verify_totp(account.totp_secret, payload.code)
    ):
        raise ApiError("unauthorized", "password or two-factor code is invalid")
    account.totp_secret = None
    account.totp_pending_secret = None
    return TotpStatus(enabled=False)


@router.post("/auth/login", response_model=TokenPair)
async def staff_login(
    payload: LoginRequest, request: Request, response: Response, session: PublicSession
) -> TokenPair:
    await ratelimit.enforce(f"staff-login:{payload.email.lower()}", 10)
    staff = (
        await session.execute(select(StaffUser).where(StaffUser.email == payload.email))
    ).scalar_one_or_none()
    password_ok = staff is not None and await verify_password_async(
        staff.password_hash, payload.password
    )
    if staff is None or staff.disabled_at is not None or not password_ok:
        raise ApiError("unauthorized", "email or password is incorrect")

    if staff.totp_secret and not verify_totp(staff.totp_secret, payload.totp_code):
        raise ApiError("unauthorized", "two-factor code is invalid")

    return await issue_staff_session(session, staff, request, response)


async def issue_staff_session(
    session: AsyncSession, staff: StaffUser, request: Request, response: Response
) -> TokenPair:
    settings = get_settings()
    token, token_hash = generate_refresh_token()
    session.add(
        StaffRefreshToken(
            staff_user_id=staff.id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.login",
        ip=client_ip(request),
    )
    access = create_access_token(subject=staff.id, tenant_id=None, role=staff.role, actor="staff")
    return auth_cookies.deliver_pair(
        request,
        response,
        TokenPair(
            access_token=access,
            refresh_token=token,
            expires_in=settings.access_token_ttl_minutes * 60,
        ),
        name=auth_cookies.STAFF_COOKIE,
        path=auth_cookies.STAFF_PATH,
    )


@router.post("/auth/refresh", response_model=TokenPair)
async def staff_refresh(
    payload: RefreshRequest, request: Request, response: Response, session: PublicSession
) -> TokenPair:
    presented = auth_cookies.refresh_token_from(
        request, payload.refresh_token, name=auth_cookies.STAFF_COOKIE
    )
    token_hash = hash_refresh_token(presented)
    stored = (
        await session.execute(
            select(StaffRefreshToken)
            .where(StaffRefreshToken.token_hash == token_hash)
            .with_for_update()
        )
    ).scalar_one_or_none()
    now = datetime.now(UTC)
    if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
        raise ApiError("unauthorized", "refresh token is not usable")
    staff = await session.get(StaffUser, stored.staff_user_id)
    if staff is None or staff.disabled_at is not None:
        raise ApiError("unauthorized", "staff user no longer exists")

    settings = get_settings()
    stored.revoked_at = now
    token, new_hash = generate_refresh_token()
    session.add(
        StaffRefreshToken(
            staff_user_id=staff.id,
            token_hash=new_hash,
            expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    return auth_cookies.deliver_pair(
        request,
        response,
        TokenPair(
            access_token=create_access_token(
                subject=staff.id, tenant_id=None, role=staff.role, actor="staff"
            ),
            refresh_token=token,
            expires_in=settings.access_token_ttl_minutes * 60,
        ),
        name=auth_cookies.STAFF_COOKIE,
        path=auth_cookies.STAFF_PATH,
    )


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def staff_logout(
    payload: RefreshRequest, request: Request, response: Response, session: PublicSession
) -> None:
    presented = payload.refresh_token or (
        request.cookies.get(auth_cookies.STAFF_COOKIE, "")
        if auth_cookies.cookie_mode(request)
        else ""
    )
    if presented:
        await session.execute(
            update(StaffRefreshToken)
            .where(StaffRefreshToken.token_hash == hash_refresh_token(presented))
            .values(revoked_at=datetime.now(UTC))
        )
    auth_cookies.clear_cookie(
        response, name=auth_cookies.STAFF_COOKIE, path=auth_cookies.STAFF_PATH
    )


@router.get("/kpis", response_model=PlatformKpis)
async def kpis(staff: StaffDep, session: StaffSession) -> PlatformKpis:
    since = datetime.now(UTC) - timedelta(days=1)
    tenants_active = int(
        (
            await session.execute(select(func.count(Tenant.id)).where(Tenant.status == "active"))
        ).scalar_one()
    )
    calls_today = 0
    minutes_ms = 0
    calls_failed = 0
    jobs_failed = 0
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            tenant_calls, tenant_minutes = (
                await tenant_session.execute(
                    select(
                        func.count(Call.id),
                        func.coalesce(func.sum(Call.duration_ms), 0),
                    ).where(
                        Call.tenant_id == tenant_id,
                        Call.created_at >= since,
                    )
                )
            ).one()
            calls_today += int(tenant_calls)
            minutes_ms += int(tenant_minutes)
            calls_failed += int(
                (
                    await tenant_session.execute(
                        select(func.count(Call.id)).where(
                            Call.tenant_id == tenant_id,
                            Call.created_at >= since,
                            Call.status.in_(("failed_terminal", "failed_retryable")),
                        )
                    )
                ).scalar_one()
            )
            jobs_failed += int(
                (
                    await tenant_session.execute(
                        select(func.count(Job.id)).where(
                            Job.tenant_id == tenant_id,
                            Job.status == "failed_retryable",
                        )
                    )
                ).scalar_one()
            )
    q = queue.get_queue()
    depth = {
        "q:asr": await q.depth(queue.QUEUE_ASR),
        "q:emotion": await q.depth(queue.QUEUE_EMOTION),
        "q:llm": await q.depth(queue.QUEUE_LLM),
        "q:assistant": await q.depth(queue.QUEUE_ASSISTANT),
        "q:notify": await q.depth(queue.QUEUE_NOTIFY),
    }
    return PlatformKpis(
        tenants_active=tenants_active,
        calls_today=int(calls_today),
        calls_failed_today=calls_failed,
        minutes_today=round(int(minutes_ms) / 60000, 1),
        queue_depth=depth,
        jobs_failed_retryable=jobs_failed,
    )


@router.get("/tenants")
async def list_tenants(
    staff: StaffDep,
    session: StaffSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
) -> dict[str, Any]:
    base = select(Tenant).where(Tenant.status != "deleted")
    total = int(
        (await session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    )
    rows = (
        (await session.execute(base.order_by(Tenant.created_at.desc()).offset(offset).limit(limit)))
        .scalars()
        .all()
    )
    items: list[TenantOut] = []
    for row in rows:
        output = TenantOut.model_validate(row)
        try:
            async with session_scope(row.id) as tenant_session:
                value = await entitlements.effective(tenant_session, row.id)
                output.price_per_minute_toman = value.price_per_minute_toman
        except RuntimeError:
            # One tenant whose database is not ready (failed/provisioning/migrating) must
            # not take down the whole list; fall back to the platform default price.
            logger.warning("tenant_list_database_not_ready", extra={"tenant_id": str(row.id)})
            output.price_per_minute_toman = (
                await get_commerce_settings(session)
            ).default_price_per_minute_toman
        items.append(output)
    next_cursor = str(offset + len(rows)) if offset + len(rows) < total else None
    return {"items": items, "total": total, "next_cursor": next_cursor}


@router.get("/tenants/{tenant_id}/storage")
async def get_tenant_storage_usage(
    tenant_id: UUID, staff: StaffDep, scan: bool = False
) -> StaffStorageUsage:
    await ratelimit.enforce(f"tenant-storage:{staff.id}", 10)
    return await storage_usage(tenant_id, staff=True, scan=scan)


@router.get("/tenants/{tenant_id}/storage/observation")
async def get_tenant_storage_observation(tenant_id: UUID, staff: StaffDep) -> StorageObservation:
    await ratelimit.enforce(f"tenant-storage-observation:{staff.id}", 10)
    return await storage_observation(tenant_id)


@router.get("/tenant-databases")
async def list_tenant_databases(
    staff: StaffDep,
    session: StaffSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
) -> dict[str, Any]:
    total = int(
        (
            await session.execute(select(func.count(Tenant.id)).where(Tenant.status != "deleted"))
        ).scalar_one()
    )
    rows = (
        await session.execute(
            select(Tenant, TenantDatabaseRegistry, TenantDataMigration)
            .outerjoin(TenantDatabaseRegistry, TenantDatabaseRegistry.tenant_id == Tenant.id)
            .outerjoin(TenantDataMigration, TenantDataMigration.tenant_id == Tenant.id)
            .where(Tenant.status != "deleted")
            .order_by(Tenant.created_at)
            .offset(offset)
            .limit(limit)
        )
    ).all()
    tenant_ids = [tenant.id for tenant, _, _ in rows]
    latest_backups = {
        row.tenant_id: row
        for row in (
            await session.execute(
                select(TenantBackup)
                .where(TenantBackup.tenant_id.in_(tenant_ids))
                .distinct(TenantBackup.tenant_id)
                .order_by(TenantBackup.tenant_id, TenantBackup.started_at.desc())
            )
        ).scalars()
    }
    last_healthy_backups = dict(
        (
            await session.execute(
                select(TenantBackup.tenant_id, func.max(TenantBackup.completed_at))
                .where(
                    TenantBackup.tenant_id.in_(tenant_ids),
                    TenantBackup.status == "succeeded",
                    TenantBackup.object_key.is_not(None),
                )
                .group_by(TenantBackup.tenant_id)
            )
        )
        .tuples()
        .all()
    )
    last_verified_restores = dict(
        (
            await session.execute(
                select(AuditEvent.tenant_id, func.max(AuditEvent.created_at))
                .where(
                    AuditEvent.tenant_id.in_(tenant_ids),
                    AuditEvent.action == VERIFIED_RESTORE_ACTION,
                )
                .group_by(AuditEvent.tenant_id)
            )
        )
        .tuples()
        .all()
    )
    items = [
        {
            "tenant_id": str(tenant.id),
            "tenant_name": tenant.name,
            "tenant_status": tenant.status,
            "database_name": registry.database_name if registry else None,
            "database_status": registry.status if registry else "legacy",
            "schema_revision": registry.schema_revision if registry else None,
            "last_health_at": registry.last_health_at if registry else None,
            "last_healthy_backup_at": last_healthy_backups.get(tenant.id),
            "migration_status": (
                "failed"
                if registry is not None and registry.status == "failed"
                else migration.status
                if migration
                else None
            ),
            "migration_phase": migration.phase if migration else None,
            "migration_error": migration.error_detail if migration else None,
            "migration_error_info": (
                migration_error_info(migration.error_code or "TENANT_DB_UNKNOWN")
                if migration and (migration.error_code or migration.error_detail)
                else None
            ),
            "cutover_at": migration.cutover_at if migration else None,
            "rollback_until": migration.rollback_until if migration else None,
            "backup_status": (
                latest_backups[tenant.id].status if tenant.id in latest_backups else None
            ),
            "backup_completed_at": (
                latest_backups[tenant.id].completed_at if tenant.id in latest_backups else None
            ),
            "backup_checksum": (
                latest_backups[tenant.id].checksum_sha256 if tenant.id in latest_backups else None
            ),
            "backup_id": str(latest_backups[tenant.id].id) if tenant.id in latest_backups else None,
            "backup_restore_verified_at": last_verified_restores.get(tenant.id),
            "backup_error_info": (
                {
                    **(backup_error_info(latest_backups[tenant.id].error_code) or {}),
                    "detail": latest_backups[tenant.id].error_detail or "",
                }
                if tenant.id in latest_backups
                and latest_backups[tenant.id].status == "failed"
                and latest_backups[tenant.id].error_code
                else None
            ),
        }
        for tenant, registry, migration in rows
    ]
    return {
        "items": items,
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(items) < total else None,
        "backup_interval_hours": (
            get_settings().tenant_backup_interval_hours
            if get_settings().tenant_backup_enabled
            else None
        ),
    }


@router.post("/tenants/{tenant_id}/database-migration/retry", status_code=202)
async def retry_tenant_database_migration(
    tenant_id: UUID,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, str]:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("not_found", "tenant not found")
    migration = (
        await session.execute(
            select(TenantDataMigration).where(TenantDataMigration.tenant_id == tenant_id)
        )
    ).scalar_one_or_none()
    registry = await session.get(TenantDatabaseRegistry, tenant_id, with_for_update=True)
    if tenant.status == "deleted":
        raise ApiError("not_found", "این سازمان حذف شده است.")
    if migration is None:
        migration = TenantDataMigration(tenant_id=tenant_id)
        session.add(migration)
    if not await _retry_database_operation(session, tenant, migration, registry):
        raise ApiError(
            "conflict_idempotency",
            "برای این دیتابیس عملیات ناموفق قابل تکرار وجود ندارد. وضعیت فعلی را بررسی کنید.",
        )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=tenant_id,
        action="tenant_database.migration_retry",
        payload={},
        ip=client_ip(request),
    )
    return {"status": "pending"}


async def _retry_database_operation(
    session: AsyncSession,
    tenant: Tenant,
    migration: TenantDataMigration,
    registry: TenantDatabaseRegistry | None,
) -> bool:
    if registry is not None and registry.activated_at is not None:
        if registry.status != "failed" or "fleet_source_tenant_status" not in migration.checkpoint:
            return False
        registry.status = "maintenance"
        tenant.status = "maintenance_readonly"
        return True
    if migration.status in {"running", "completed"}:
        return False
    await _requeue_migration(session, tenant, migration)
    return True


async def _requeue_migration(
    session: AsyncSession, tenant: Tenant, migration: TenantDataMigration
) -> None:
    """Reset one migration so the provision worker picks it up with a fresh attempt budget."""
    migration.status = "pending"
    migration.phase = "prechecking"
    migration.error_code = None
    migration.error_detail = None
    if tenant.status not in {"active", "suspended"}:
        tenant.status = "provisioning"
    job = (
        await session.execute(
            select(TenantProvisioningJob)
            .where(TenantProvisioningJob.tenant_id == tenant.id)
            .order_by(TenantProvisioningJob.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if job is not None:
        job.attempt = 0
        job.error_code = None
        job.error_detail = None


@router.post("/tenants/{tenant_id}/backup", status_code=202)
async def request_tenant_backup(
    tenant_id: UUID,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, str]:
    """Queue an immediate backup; the backup worker takes requested rows before scheduled ones."""
    registry = await session.get(TenantDatabaseRegistry, tenant_id, with_for_update=True)
    if registry is None or registry.status != "ready":
        raise ApiError(
            "invalid_request",
            "دیتابیس این سازمان آماده نیست؛ ابتدا انتقال دیتابیس را کامل کنید.",
        )
    pending = (
        await session.execute(
            select(TenantBackup.id)
            .where(
                TenantBackup.tenant_id == tenant_id,
                TenantBackup.status.in_(("requested", "running")),
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if pending is not None:
        return {"status": "already_queued"}
    session.add(TenantBackup(tenant_id=tenant_id, status="requested"))
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=tenant_id,
        action="tenant_database.backup_requested",
        payload={},
        ip=client_ip(request),
    )
    return {"status": "requested"}


@router.post("/tenant-databases/retry-failed", status_code=202)
async def retry_failed_tenant_database_migrations(
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, int]:
    """Requeue every failed migration; the provision worker runs them one at a time."""
    rows = (
        await session.execute(
            select(Tenant, TenantDataMigration)
            .join(TenantDataMigration, TenantDataMigration.tenant_id == Tenant.id)
            .outerjoin(TenantDatabaseRegistry, TenantDatabaseRegistry.tenant_id == Tenant.id)
            .where(
                Tenant.status != "deleted",
                (TenantDataMigration.status == "failed")
                | (TenantDatabaseRegistry.status == "failed"),
            )
            .with_for_update(of=TenantDataMigration, skip_locked=True)
        )
    ).all()
    requeued = 0
    for tenant, migration in rows:
        registry = await session.get(TenantDatabaseRegistry, tenant.id, with_for_update=True)
        if not await _retry_database_operation(session, tenant, migration, registry):
            continue
        requeued += 1
        await audit.record(
            session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=tenant.id,
            action="tenant_database.migration_retry",
            payload={"bulk": True},
            ip=client_ip(request),
        )
    return {"requeued": requeued}


@router.post("/tenants/{tenant_id}/database-migration/rollback", status_code=202)
async def rollback_tenant_database_migration(
    tenant_id: UUID,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, str]:
    try:
        await rollback_tenant(tenant_id)
    except RuntimeError as exc:
        raise ApiError("invalid_request", str(exc)) from exc
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=tenant_id,
        action="tenant_database.rollback",
        payload={},
        ip=client_ip(request),
    )
    return {"status": "rolled_back"}


@router.post("/tenants", response_model=TenantOut, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    payload: TenantCreate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> TenantOut:
    tenant = Tenant(
        name=payload.name,
        price_per_minute_toman=(
            await get_commerce_settings(session)
        ).default_price_per_minute_toman,
        timezone=payload.timezone,
        audio_retention_days=payload.audio_retention_days,
        max_concurrent_jobs=payload.max_concurrent_jobs,
        max_operators=payload.max_operators,
        call_asr_mode="inherit",
        call_asr_profile="inherit",
        status="provisioning" if get_settings().tenant_databases_enabled else "active",
    )
    session.add(tenant)
    await session.flush()
    plan_row = (
        await session.execute(
            select(Plan, PlanVersion)
            .join(PlanVersion, PlanVersion.plan_id == Plan.id)
            .where(
                Plan.code == payload.plan_code,
                Plan.active.is_(True),
                PlanVersion.status == "published",
                PlanVersion.effective_at <= datetime.now(UTC),
            )
            .order_by(PlanVersion.version.desc())
            .limit(1)
        )
    ).one_or_none()
    if plan_row is None:
        raise ApiError("not_found", "published plan not found")
    _, plan_version = plan_row
    period_start = datetime.now(UTC)
    if payload.billing_period == "legacy":
        period_end = datetime(9999, 12, 31, tzinfo=UTC)
    else:
        period_end = period_start + timedelta(days=payload.subscription_days or 365)
    tenant.max_operators = plan_version.base_operators
    tenant.price_per_minute_toman = plan_version.overage_price_per_minute_toman
    session.add(
        Subscription(
            tenant_id=tenant.id,
            plan_version_id=plan_version.id,
            status="active",
            billing_period=payload.billing_period,
            period_start=period_start,
            period_end=period_end,
            base_operators=plan_version.base_operators,
            extra_operators=0,
            price_per_minute_toman=tenant.price_per_minute_toman,
            assistant_tier=plan_version.assistant_tier,
            assistant_monthly_messages=plan_version.assistant_monthly_messages,
            assistant_source_limit=plan_version.assistant_source_limit,
            assistant_model=plan_version.assistant_model,
            llm_monthly_tokens=plan_version.llm_monthly_tokens,
        )
    )
    session.add(
        User(
            tenant_id=tenant.id,
            email=payload.admin_email,
            password_hash=await hash_password_async(payload.admin_password),
            role="org_admin",
            is_primary_admin=True,
        )
    )
    session.add(TenantBalanceCache(tenant_id=tenant.id, seconds=0, toman=0))
    if get_settings().tenant_databases_enabled:
        session.add(TenantDataMigration(tenant_id=tenant.id))
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=tenant.id,
        action="tenant.create",
        payload={"name": payload.name, "plan_code": payload.plan_code},
        ip=client_ip(request),
    )
    output = TenantOut.model_validate(tenant)
    output.price_per_minute_toman = tenant.price_per_minute_toman
    return output


@router.get("/tenants/{tenant_id}", response_model=TenantDetail)
async def get_tenant(tenant_id: UUID, staff: StaffDep, session: StaffSession) -> TenantDetail:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("not_found", "tenant not found")
    async with session_scope(tenant_id) as tenant_session:
        balance = await billing.get_balance(tenant_session, tenant_id)
        calls_total = int(
            (
                await tenant_session.execute(
                    select(func.count(Call.id)).where(Call.tenant_id == tenant_id)
                )
            ).scalar_one()
        )
    users = (await session.execute(select(User).where(User.tenant_id == tenant_id))).scalars().all()
    detail = TenantDetail.model_validate(tenant)
    async with session_scope(tenant_id) as tenant_session:
        value = await entitlements.effective(tenant_session, tenant_id)
        detail.price_per_minute_toman = value.price_per_minute_toman
        active = (
            await tenant_session.get(Subscription, value.subscription_id)
            if value.subscription_id
            else None
        )
        version = await tenant_session.get(PlanVersion, active.plan_version_id) if active else None
        detail.plan_monthly_minutes = version.intro_minutes if version else 0
    detail.balance_seconds = balance.seconds
    detail.balance_toman = balance.toman
    detail.calls_total = calls_total
    detail.users = [UserOut.model_validate(u) for u in users]
    return detail


@router.patch("/tenants/{tenant_id}", response_model=TenantOut)
async def update_tenant(
    tenant_id: UUID,
    payload: TenantUpdate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> TenantOut:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("not_found", "tenant not found")
    changes = payload.model_dump(exclude_none=True)
    for field, value in changes.items():
        setattr(tenant, field, value)
    registry_status = (
        await session.execute(
            select(TenantDatabaseRegistry.status).where(
                TenantDatabaseRegistry.tenant_id == tenant_id
            )
        )
    ).scalar_one_or_none()
    if registry_status == "ready":
        async with session_scope(tenant_id) as tenant_session:
            projection = await tenant_session.get(Tenant, tenant_id, with_for_update=True)
            if projection is None:
                raise ApiError("not_found", "tenant database identity is missing")
            for field, value in changes.items():
                setattr(projection, field, value)
            if "max_operators" in changes:
                subscription = (
                    await tenant_session.execute(
                        select(Subscription)
                        .where(
                            Subscription.tenant_id == tenant_id,
                            Subscription.status.in_(("active", "trialing")),
                        )
                        .order_by(Subscription.created_at.desc())
                        .limit(1)
                        .with_for_update()
                    )
                ).scalar_one_or_none()
                if subscription is not None and "max_operators" in changes:
                    subscription.base_operators = int(changes["max_operators"])
                    subscription.extra_operators = 0
    elif "max_operators" in changes:
        subscription = (
            await session.execute(
                select(Subscription)
                .where(
                    Subscription.tenant_id == tenant_id,
                    Subscription.status.in_(("active", "trialing")),
                )
                .order_by(Subscription.created_at.desc())
                .limit(1)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if subscription is not None and "max_operators" in changes:
            subscription.base_operators = int(changes["max_operators"])
            subscription.extra_operators = 0
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=tenant_id,
        action="tenant.update",
        payload=changes,
        ip=client_ip(request),
    )
    output = TenantOut.model_validate(tenant)
    async with session_scope(tenant_id) as tenant_session:
        value = await entitlements.effective(tenant_session, tenant_id)
        output.price_per_minute_toman = value.price_per_minute_toman
    return output


@router.get("/tenants/{tenant_id}/users")
async def tenant_users(
    tenant_id: UUID,
    staff: StaffDep,
    session: StaffSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
) -> dict[str, Any]:
    base = select(User).where(User.tenant_id == tenant_id)
    total = int(
        (await session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    )
    rows = (
        (await session.execute(base.order_by(User.created_at).offset(offset).limit(limit)))
        .scalars()
        .all()
    )
    items = [UserOut.model_validate(row) for row in rows]
    return {
        "items": items,
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(items) < total else None,
    }


@router.post("/tenants/{tenant_id}/suspend", response_model=TenantOut)
async def suspend_tenant(
    tenant_id: UUID, request: Request, staff: SuperAdminDep, session: StaffSession
) -> TenantOut:
    return await _set_tenant_status(tenant_id, "suspended", request, staff, session)


@router.post("/tenants/{tenant_id}/activate", response_model=TenantOut)
async def activate_tenant(
    tenant_id: UUID, request: Request, staff: SuperAdminDep, session: StaffSession
) -> TenantOut:
    return await _set_tenant_status(tenant_id, "active", request, staff, session)


async def _set_tenant_status(
    tenant_id: UUID, new_status: str, request: Request, staff: Any, session: Any
) -> TenantOut:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("not_found", "tenant not found")
    tenant.status = new_status
    registry_status = (
        await session.execute(
            select(TenantDatabaseRegistry.status).where(
                TenantDatabaseRegistry.tenant_id == tenant_id
            )
        )
    ).scalar_one_or_none()
    if registry_status == "ready":
        async with session_scope(tenant_id) as tenant_session:
            projection = await tenant_session.get(Tenant, tenant_id, with_for_update=True)
            if projection is not None:
                projection.status = new_status
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=tenant_id,
        action=f"tenant.{new_status}",
        ip=client_ip(request),
    )
    return TenantOut.model_validate(tenant)


class TokenGrantCreate(BaseModel):
    model_config = {"extra": "forbid"}
    tokens: int = Field(gt=0, le=10_000_000_000)
    note: str = Field(default="", max_length=300)
    idempotency_key: str | None = Field(default=None, max_length=128)


@router.post("/tenants/{tenant_id}/token-grants", status_code=status.HTTP_201_CREATED)
async def create_token_grant(
    tenant_id: UUID,
    payload: TokenGrantCreate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    """Staff-applied LLM tokens that extend the plan budget; purchases reuse the same table."""
    if await session.get(Tenant, tenant_id) is None:
        raise ApiError("not_found", "tenant not found")
    source_id = uuid5(NAMESPACE_URL, f"token-grant:{tenant_id}:{payload.idempotency_key}")
    async with session_scope(tenant_id) as tenant_session:
        await token_quota.lock_tenant(tenant_session, tenant_id)
        grant = None
        if payload.idempotency_key:
            grant = (
                await tenant_session.execute(
                    select(TokenGrant).where(
                        TokenGrant.tenant_id == tenant_id,
                        TokenGrant.source == "admin_adjustment",
                        TokenGrant.source_id == source_id,
                    )
                )
            ).scalar_one_or_none()
        if grant is None:
            grant = TokenGrant(
                tenant_id=tenant_id,
                source="admin_adjustment",
                source_id=source_id if payload.idempotency_key else None,
                total_tokens=payload.tokens,
                remaining_tokens=payload.tokens,
            )
            tenant_session.add(grant)
            await tenant_session.flush()
            await audit.record(
                tenant_session,
                actor_type="staff",
                actor_id=staff.id,
                tenant_id=tenant_id,
                action="tenant.token_grant",
                payload={"tokens": payload.tokens, "note": payload.note},
                ip=client_ip(request),
            )
        budget = await token_quota.budget(tenant_session, tenant_id)
    return {
        "grant_id": str(grant.id),
        "tokens": grant.total_tokens,
        "topup_remaining": budget.topup_remaining,
        "remaining": budget.remaining,
    }


@router.get("/tenants/{tenant_id}/token-budget")
async def tenant_token_budget(
    tenant_id: UUID, staff: StaffDep, session: StaffSession
) -> dict[str, Any]:
    """This month's LLM token use for one organization, from provider-reported counts."""
    if await session.get(Tenant, tenant_id) is None:
        raise ApiError("not_found", "tenant not found")
    async with session_scope(tenant_id) as tenant_session:
        budget = await token_quota.budget(tenant_session, tenant_id)
    return {
        "unlimited": budget.unlimited,
        "limit": budget.limit,
        "used": budget.used,
        "plan_remaining": budget.plan_remaining,
        "topup_remaining": budget.topup_remaining,
        "unavailable_events": budget.unavailable_events,
        "period_start": budget.period_start,
    }


@router.post("/tenants/{tenant_id}/topups", status_code=status.HTTP_201_CREATED)
async def create_topup(
    tenant_id: UUID,
    payload: TopupCreate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    """Staff-applied credit (§10). PSP integration later reuses this ledger kind."""
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("not_found", "tenant not found")
    key = payload.idempotency_key or f"topup:{uuid4()}"
    async with session_scope(tenant_id) as tenant_session:
        tenant_projection = await tenant_session.get(Tenant, tenant_id)
        if tenant_projection is None:
            raise ApiError("not_found", "tenant database is not ready")
        entry = await billing.topup(
            tenant_session,
            tenant=tenant_projection,
            minutes=payload.minutes,
            toman=payload.toman,
            idempotency_key=key,
        )
        balance = await billing.get_balance(tenant_session, tenant_id)
        await audit.record(
            tenant_session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=tenant_id,
            action="tenant.topup",
            payload={
                "minutes": payload.minutes,
                "toman": entry.toman_delta,
                "note": payload.note,
            },
            ip=client_ip(request),
        )
    return {
        "ledger_entry_id": str(entry.id),
        "balance_seconds": balance.seconds,
        "balance_toman": balance.toman,
    }


@router.get("/jobs")
async def list_jobs(
    staff: StaffDep,
    session: StaffSession,
    job_status: Annotated[str | None, Query(alias="status")] = None,
    kind: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    jobs: list[Job] = []
    total = 0
    tenant_ids = await routable_tenant_ids()
    # Suspended tenants never dispatch, so the UI must show why their rows idle.
    tenant_rows = (
        await session.execute(select(Tenant.id, Tenant.status).where(Tenant.id.in_(tenant_ids)))
    ).all()
    tenant_status: dict[UUID, str] = {row[0]: row[1] for row in tenant_rows}
    for tenant_id in tenant_ids:
        async with session_scope(tenant_id) as tenant_session:
            stmt = select(Job).where(Job.tenant_id == tenant_id)
            if job_status:
                stmt = stmt.where(Job.status == job_status)
            if kind:
                stmt = stmt.where(Job.kind == kind)
            total += int(
                (
                    await tenant_session.execute(select(func.count()).select_from(stmt.subquery()))
                ).scalar_one()
            )
            jobs.extend(
                (
                    await tenant_session.execute(
                        stmt.order_by(Job.created_at.desc()).limit(offset + limit)
                    )
                ).scalars()
            )
    jobs.sort(key=lambda row: row.created_at, reverse=True)
    page_rows = jobs[offset : offset + limit]
    now = datetime.now(UTC)
    items: list[JobOut] = []
    for row in page_rows:
        item = JobOut.model_validate(row)
        item.tenant_status = tenant_status.get(row.tenant_id)
        if row.queued_at is not None:
            item.queued_age_hours = max(0, int((now - row.queued_at).total_seconds() // 3600))
        items.append(item)
    return {
        "items": items,
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(page_rows) < total else None,
    }


@router.get("/operations")
async def operations(
    staff: StaffDep,
    session: StaffSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
) -> dict[str, Any]:
    now = datetime.now(UTC)
    pending_outbox: list[JobOutbox] = []
    job_counts: dict[str, int] = {}
    outbox_total = 0
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            outbox_total += int(
                (
                    await tenant_session.execute(
                        select(func.count(JobOutbox.id)).where(
                            JobOutbox.tenant_id == tenant_id,
                            JobOutbox.dispatched_at.is_(None),
                        )
                    )
                ).scalar_one()
            )
            pending_outbox.extend(
                (
                    await tenant_session.execute(
                        select(JobOutbox)
                        .where(
                            JobOutbox.tenant_id == tenant_id,
                            JobOutbox.dispatched_at.is_(None),
                        )
                        .order_by(JobOutbox.available_at, JobOutbox.created_at)
                        .limit(offset + limit)
                    )
                ).scalars()
            )
            for job_status, count in (
                await tenant_session.execute(
                    select(Job.status, func.count(Job.id))
                    .where(Job.tenant_id == tenant_id)
                    .group_by(Job.status)
                )
            ).all():
                job_counts[job_status] = job_counts.get(job_status, 0) + int(count)
    pending_outbox.sort(key=lambda row: (row.available_at, row.created_at))
    pending_outbox = pending_outbox[offset : offset + limit]
    return {
        "job_counts": job_counts,
        "outbox_pending": [
            {
                "id": str(row.id),
                "job_id": str(row.job_id) if row.job_id else None,
                "tenant_id": str(row.tenant_id),
                "queue_name": row.queue_name,
                "function_name": row.function_name,
                "available_at": row.available_at,
                "attempts": row.attempts,
                "last_error": row.last_error,
                "wait_seconds": max(0, int((now - row.created_at).total_seconds())),
            }
            for row in pending_outbox
        ],
        "outbox_total": outbox_total,
    }


@router.post("/operations/reconcile", status_code=status.HTTP_202_ACCEPTED)
async def reconcile_now(staff: SuperAdminDep) -> dict[str, int]:
    """Run the stuck-call sweep on demand instead of waiting for the notify-worker cron."""
    requeued = await maintenance.reconcile_stuck_calls()
    return {"requeued": requeued}


async def _requeue_one(
    job_id: UUID, tenant_id: UUID, staff: StaffDep, request: Request | None
) -> UUID:
    """Reset one job and stage its outbox row inside the tenant session.

    Returns the outbox id so the caller can dispatch after the DB commit (§6 / ingest pattern).
    """
    async with session_scope(tenant_id) as session:
        job = await session.get(Job, job_id)
        if job is None:
            raise ApiError("not_found", "job not found")
        if job.kind not in QUEUE_BY_KIND:
            raise ApiError("invalid_request", f"unknown job kind {job.kind}")

        job.status = "queued"
        job.attempt = 0
        job.run_after = datetime.now(UTC)
        job.queued_at = datetime.now(UTC)
        job.started_at = None
        job.provider_submitted_at = None
        job.completed_at = None
        job.error_code = None
        job.error_detail = None
        call = (
            await session.execute(
                select(Call).where(Call.id == job.call_id, Call.tenant_id == job.tenant_id)
            )
        ).scalar_one_or_none()
        # Always restore a claimable stage; otherwise workers return "skipped" and
        # the Redis message is consumed while the job row stays queued.
        target_status = {
            "asr": "stored",
            "correction": "correcting",
            "emotion": "emotion_queued",
            "llm": "transcribed",
            "notify": "billed",
        }[job.kind]
        if call is not None:
            call.status = target_status
            call.error_code = None
            restored = progress.values_for_status(call.status)
            if "progress_pct" in restored:
                call.progress_pct = int(restored["progress_pct"])
            call.progress_detail = str(restored["progress_detail"])
            call.updated_at = datetime.now(UTC)

        await audit.record(
            session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=job.tenant_id,
            action="job.requeue",
            payload={"job_id": str(job_id), "kind": job.kind, "call_id": str(job.call_id)},
            ip=client_ip(request) if request is not None else None,
        )

        kind, call_id = job.kind, job.call_id
        run_id: UUID | None = None
        correction_run_id: UUID | None = None
        reanalysis = False
        previous_status: str | None = None
        if kind in {"emotion", "llm"}:
            run_id = await _ensure_analysis_run(session, tenant_id, call_id)
        if kind == "llm" and run_id is not None:
            run = await session.get(AnalysisRun, run_id)
            result = (run.result if run is not None else None) or {}
            reanalysis = result.get("_reanalysis") is True
            previous_status = result.get("_previous_status")
        if kind == "correction":
            revision = await session.scalar(
                select(TranscriptRevision)
                .where(
                    TranscriptRevision.call_id == call_id,
                    TranscriptRevision.tenant_id == tenant_id,
                    TranscriptRevision.status.in_(("queued", "running", "validating", "failed")),
                )
                .order_by(TranscriptRevision.created_at.desc())
                .limit(1)
            )
            if revision is None:
                raise ApiError(
                    "invalid_request",
                    "نسخه تصحیح متن برای این کار پیدا نشد؛ از صفحه تماس پردازش مجدد را بزنید.",
                )
            if revision.status == "failed":
                # Reopen a failed revision so the worker can retry it.
                revision.status = "queued"
                revision.provider_task_id = None
                revision.provider_submitted_at = None
                revision.metrics = {
                    **(revision.metrics or {}),
                    "text_model_index": 0,
                    "text_model_failures": [],
                }
                await session.flush()
            correction_run_id = revision.id
        await processing_events.record(
            session,
            tenant_id=tenant_id,
            call_id=call_id,
            kind=kind,
            status="queued",
            message="کار توسط مدیر دوباره در صف قرار گرفت",
            step_key=f"{job.id}:queued:0",
        )
        return await outbox.stage_job(
            session,
            job_id=job.id,
            tenant_id=tenant_id,
            call_id=call_id,
            kind=kind,
            analysis_run_id=run_id,
            correction_run_id=correction_run_id,
            reanalysis=reanalysis,
            previous_status=str(previous_status) if previous_status else None,
            event="call.complete" if kind == "notify" else None,
        )


@router.post("/jobs/{job_id}/requeue", status_code=status.HTTP_202_ACCEPTED)
async def requeue_job(job_id: UUID, request: Request, staff: StaffDep) -> dict[str, str]:
    """Reset a job and re-enqueue it only after the DB commit (§6 / ingest pattern)."""
    resolved_tenant_id = await resolve_tenant_for_job(job_id)
    if resolved_tenant_id is None:
        raise ApiError("not_found", "job not found")
    outbox_id = await _requeue_one(job_id, resolved_tenant_id, staff, request)
    try:
        await outbox.dispatch_one(outbox_id)
    except Exception:
        logger.exception(
            "immediate admin requeue dispatch failed; durable dispatcher will retry",
            extra={"extra_fields": {"job_id": str(job_id)}},
        )
    return {"status": "queued", "job_id": str(job_id)}


@router.post("/jobs/requeue-bulk", status_code=status.HTTP_202_ACCEPTED)
async def requeue_jobs_bulk(
    payload: JobsRequeueBulk,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    """Requeue many stuck jobs at once.

    Jobs of suspended tenants are matched and reported but never requeued:
    their outbox rows are never dispatched, so requeueing them would be a no-op
    that only hides the real fix (reactivating the tenant).
    """
    if payload.kind is not None and payload.kind not in QUEUE_BY_KIND:
        raise ApiError("invalid_request", f"unknown job kind {payload.kind}")
    tenant_ids = await routable_tenant_ids()
    if payload.tenant_id is not None:
        if payload.tenant_id not in tenant_ids:
            raise ApiError("not_found", "tenant not found")
        tenant_ids = [payload.tenant_id]
    tenant_rows = (
        await session.execute(select(Tenant.id, Tenant.status).where(Tenant.id.in_(tenant_ids)))
    ).all()
    tenant_status: dict[UUID, str] = {row[0]: row[1] for row in tenant_rows}

    matched = 0
    requeued: list[str] = []
    skipped: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    outbox_ids: list[UUID] = []
    remaining = payload.limit
    for tenant_id in tenant_ids:
        if remaining <= 0:
            break
        async with session_scope(tenant_id) as tenant_session:
            stmt = select(Job.id).where(
                Job.tenant_id == tenant_id,
                Job.status == payload.status,
            )
            if payload.kind is not None:
                stmt = stmt.where(Job.kind == payload.kind)
            job_ids = (
                (await tenant_session.execute(stmt.order_by(Job.queued_at.asc()).limit(remaining)))
                .scalars()
                .all()
            )
        matched += len(job_ids)
        remaining -= len(job_ids)
        if tenant_status.get(tenant_id) != "active":
            for job_id in job_ids:
                skipped.append(
                    {
                        "job_id": str(job_id),
                        "reason": "تنانت غیرفعال است؛ ابتدا وضعیت تنانت را فعال کنید.",
                    }
                )
            continue
        for job_id in job_ids:
            try:
                outbox_ids.append(await _requeue_one(job_id, tenant_id, staff, request))
                requeued.append(str(job_id))
            except ApiError as exc:
                skipped.append({"job_id": str(job_id), "reason": exc.message})
            except Exception:
                logger.exception(
                    "bulk requeue failed to prepare job",
                    extra={"extra_fields": {"job_id": str(job_id)}},
                )
                errors.append(
                    {"job_id": str(job_id), "reason": "آماده‌سازی مجدد این کار ناموفق بود."}
                )

    dispatched = 0
    for outbox_id in outbox_ids:
        try:
            await outbox.dispatch_one(outbox_id)
            dispatched += 1
        except Exception:
            logger.exception(
                "immediate bulk requeue dispatch failed; durable dispatcher will retry",
                extra={"extra_fields": {"outbox_id": str(outbox_id)}},
            )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=None,
        action="job.requeue_bulk",
        payload={
            "status": payload.status,
            "kind": payload.kind,
            "tenant_id": str(payload.tenant_id) if payload.tenant_id else None,
            "matched": matched,
            "requeued": len(requeued),
            "skipped": len(skipped),
            "errors": len(errors),
        },
        ip=client_ip(request),
    )
    return {
        "matched": matched,
        "requeued": requeued,
        "skipped": skipped,
        "errors": errors,
        "dispatched": dispatched,
    }


async def _ensure_analysis_run(session: AsyncSession, tenant_id: UUID, call_id: UUID) -> UUID:
    run = (
        await session.execute(
            select(AnalysisRun)
            .where(
                AnalysisRun.call_id == call_id,
                AnalysisRun.tenant_id == tenant_id,
            )
            .order_by(AnalysisRun.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if run is not None and run.status in {"pending", "queued", "running"}:
        await analysis_runs.ensure_snapshot(session, run)
        run.status = "queued"
        return run.id
    new_run = await analysis_runs.create(
        session, tenant_id=tenant_id, call_id=call_id, status="queued"
    )
    session.add(new_run)
    await session.flush()
    return new_run.id


@router.get("/settings")
async def get_platform_settings(staff: StaffDep, session: StaffSession) -> dict[str, object]:
    try:
        return await settings_public_view(session)
    except RuntimeError as exc:
        if "provider secret" not in str(exc) and "PLATFORM_SECRETS_KEY" not in str(exc):
            raise
        raise ApiError("invalid_request", str(exc)) from exc


class StorageGiftsUpdate(StaffSensitiveAction):
    model_config = ConfigDict(extra="forbid")

    settings: storage_gifts.StorageGifts
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=240)]


@router.get("/settings/storage-gifts")
async def get_storage_gifts(
    staff: SuperAdminDep, session: StaffSession
) -> storage_gifts.StorageGifts:
    return await storage_gifts.load(session)


@router.put("/settings/storage-gifts")
async def update_storage_gifts(
    payload: StorageGiftsUpdate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> storage_gifts.StorageGifts:
    await ratelimit.enforce(f"storage-gifts-update:{staff.id}", 10)
    try:
        await _verify_sensitive_staff_action(
            session, staff, payload.current_password, payload.totp_code
        )
    except ApiError as exc:
        if exc.code != "unauthorized":
            raise
        raise ApiError(
            "unauthorized",
            "گذرواژه یا کد تأیید مدیر معتبر نیست. اطلاعات ورود را دوباره بررسی کنید.",
        ) from None

    previous, current = await storage_gifts.update(session, payload.settings)
    if current != previous:
        await audit.record(
            session,
            actor_type="staff",
            actor_id=staff.id,
            action="storage.gifts_updated",
            payload={
                "before": previous.model_dump(),
                "after": current.model_dump(),
                "reason": payload.reason,
            },
            ip=client_ip(request),
        )
    return current


@router.get("/assistant/knowledge-status")
async def assistant_knowledge_status(staff: StaffDep, session: StaffSession) -> dict[str, object]:
    del staff
    settings = await effective_models(session)
    totals = {"ready": 0, "pending": 0, "failed": 0, "chunks": 0}
    latest_error: str | None = None
    for tenant_id in await operational_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            index_status = case(
                (
                    or_(
                        CallKnowledge.vector_status == "failed",
                        CallKnowledge.graph_status == "failed",
                    ),
                    "failed",
                ),
                (
                    and_(
                        CallKnowledge.vector_status == "ready",
                        CallKnowledge.graph_status == "ready",
                    ),
                    "ready",
                ),
                else_="pending",
            ).label("index_status")
            rows = (
                await tenant_session.execute(
                    select(index_status, func.count(CallKnowledge.call_id)).group_by(index_status)
                )
            ).all()
            for state, count in rows:
                if state in totals:
                    totals[state] += int(count)
            totals["chunks"] += int(
                (await tenant_session.execute(select(func.count(TranscriptChunk.id)))).scalar_one()
            )
            if latest_error is None:
                latest_error = (
                    await tenant_session.execute(
                        select(CallKnowledge.error_detail)
                        .where(CallKnowledge.error_detail.is_not(None))
                        .order_by(CallKnowledge.updated_at.desc())
                        .limit(1)
                    )
                ).scalar_one_or_none()
    embedding_provider = settings["embedding_provider"]
    if is_direct(embedding_provider):
        if embedding_provider == BIFROST.provider:
            gateway_prefix = "bifrost"
        elif embedding_provider == OPENAI.provider:
            gateway_prefix = "openai"
        elif embedding_provider == DEEPSEEK.provider:
            gateway_prefix = "deepseek"
        else:
            gateway_prefix = "ninerouter"
        embedding_model = settings[f"{gateway_prefix}_embedding_model"]
        embedding_configured = bool(embedding_model and settings[f"{gateway_prefix}_api_key"])
    else:
        embedding_model = settings["embedding_model"]
        embedding_configured = bool(settings["embedding_model"] and settings["api_key"])
    return {
        "embedding_model": embedding_model,
        "embedding_provider": embedding_provider,
        "embedding_configured": embedding_configured,
        **totals,
        "latest_error": latest_error[:500] if latest_error else None,
    }


@router.get("/assistant/knowledge-coverage")
async def assistant_knowledge_coverage(
    staff: StaffDep, session: StaffSession, tenant_id: UUID | None = None
) -> dict[str, object]:
    """Per source type: how much data exists and how much of it the assistant can retrieve."""
    del staff
    model, provider = knowledge.expected_embedding(await effective_models(session))
    tenant_ids = await operational_tenant_ids()
    if tenant_id is not None:
        if tenant_id not in tenant_ids:
            raise ApiError("not_found", "tenant not found")
        tenant_ids = [tenant_id]
    per_tenant: list[dict[str, object]] = []
    for current in tenant_ids:
        async with session_scope(current) as tenant_session:
            per_tenant.append(
                {
                    "tenant_id": str(current),
                    **await knowledge.coverage_for_tenant(tenant_session, current, model, provider),
                    "org_sources": await org_knowledge.coverage_for_tenant(
                        tenant_session, current, model, provider
                    ),
                }
            )
    return {
        "embedding_model": model,
        "embedding_provider": provider,
        "totals": {
            **knowledge.merge_coverage(per_tenant),
            "org_sources": org_knowledge.merge_coverage(
                [item["org_sources"] for item in per_tenant]  # type: ignore[misc]
            ),
        },
        "tenants": per_tenant,
    }


@router.post("/assistant/knowledge-retry")
async def retry_assistant_knowledge(
    payload: KnowledgeRetryRequest,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, object]:
    tenant_ids = await operational_tenant_ids()
    if payload.tenant_id is not None:
        if payload.tenant_id not in tenant_ids:
            raise ApiError("not_found", "tenant not found")
        tenant_ids = [payload.tenant_id]
    queued = 0
    for tenant_id in tenant_ids:
        async with session_scope(tenant_id) as tenant_session:
            stmt = select(CallKnowledge.call_id).where(CallKnowledge.tenant_id == tenant_id)
            if payload.call_id is not None:
                stmt = stmt.where(CallKnowledge.call_id == payload.call_id)
            if payload.failed_only:
                stmt = stmt.where(
                    or_(
                        CallKnowledge.vector_status == "failed",
                        CallKnowledge.graph_status == "failed",
                    )
                )
            call_ids = (await tenant_session.execute(stmt.limit(100))).scalars().all()
            for call_id in call_ids:
                await knowledge.index_call(tenant_session, tenant_id, call_id)
                queued += 1
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="assistant.knowledge_retry",
        payload={
            "tenant_id": str(payload.tenant_id) if payload.tenant_id else None,
            "call_id": str(payload.call_id) if payload.call_id else None,
            "processed": queued,
        },
        ip=client_ip(request),
    )
    return {"status": "completed", "processed": queued}


@router.patch("/settings")
async def update_platform_settings(
    payload: SettingsUpdate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> dict[str, object]:
    changes = payload.model_dump(exclude_none=True)
    for chain_key in CHAIN_KEYS:
        if chain_key in changes:
            steps = changes[chain_key]
            changes[chain_key] = (
                json.dumps(steps, ensure_ascii=False) if isinstance(steps, list) else ""
            )
    if "call_asr_telephony_threshold" in payload.model_fields_set:
        changes.setdefault("call_asr_telephony_threshold", "")
    embedding_configuration_changed = bool(
        {"embedding_provider", "embedding_model", "ninerouter_embedding_model"} & changes.keys()
    )
    api_key = changes.pop("api_key", None)
    asr_api_key = changes.pop("asr_api_key", None)
    decision_api_key = changes.pop("decision_api_key", None)
    embedding_api_key = changes.pop("embedding_api_key", None)
    ninerouter_api_key = changes.pop("ninerouter_api_key", None)
    bifrost_api_key = changes.pop("bifrost_api_key", None)
    openai_api_key = changes.pop("openai_api_key", None)
    deepseek_api_key = changes.pop("deepseek_api_key", None)
    assistant_instructions = changes.pop("assistant_instructions", None)
    public_assistant_instructions = changes.pop("public_assistant_instructions", None)
    coach_prompt = changes.pop("coach_prompt", None)
    meeting_prompt = changes.pop("meeting_prompt", None)
    contact_summary_prompt = changes.pop("contact_summary_prompt", None)
    optional_blank_keys = {
        "call_asr_telephony_threshold",
        "call_asr_model",
        "coach_model",
        "ninerouter_coach_model",
        "ninerouter_direct_coach_prompt",
        "meeting_model",
        "ninerouter_meeting_model",
        "ninerouter_direct_meeting_prompt",
        "contact_summary_model",
        "ninerouter_contact_summary_model",
        "ninerouter_direct_contact_summary_prompt",
        "bifrost_contact_summary_model",
        "openai_contact_summary_model",
        "deepseek_contact_summary_model",
        "ninerouter_asr_model",
        "ninerouter_analysis_model",
        "ninerouter_assistant_model",
        "ninerouter_decision_model",
        "ninerouter_embedding_model",
        "ninerouter_diarization_model",
        "ninerouter_direct_asr_prompt",
        "ninerouter_direct_analysis_prompt",
        "ninerouter_direct_assistant_prompt",
        "ninerouter_direct_correction_prompt",
        "ninerouter_direct_decision_prompt",
        "bifrost_asr_model",
        "bifrost_analysis_model",
        "bifrost_assistant_model",
        "bifrost_coach_model",
        "bifrost_meeting_model",
        "bifrost_decision_model",
        "bifrost_embedding_model",
        "bifrost_diarization_model",
        "openai_asr_model",
        "openai_analysis_model",
        "openai_assistant_model",
        "openai_coach_model",
        "openai_meeting_model",
        "openai_decision_model",
        "openai_embedding_model",
        "openai_diarization_model",
        "openai_correction_models",
        "deepseek_asr_model",
        "deepseek_analysis_model",
        "deepseek_assistant_model",
        "deepseek_coach_model",
        "deepseek_meeting_model",
        "deepseek_decision_model",
        "deepseek_embedding_model",
        "deepseek_diarization_model",
        "deepseek_correction_models",
        *CHAIN_KEYS,
    }
    for key, value in changes.items():
        if key in optional_blank_keys:
            continue
        if not str(value).strip():
            raise ApiError("invalid_request", f"{key} must not be empty")
    if api_key is not None:
        stripped = normalize_api_key(str(api_key))
        if stripped:
            base_url = changes.get("voicesanj_base_url")
            if base_url is None:
                saved_url = await session.get(PlatformSetting, "voicesanj_base_url")
                base_url = saved_url.value if saved_url is not None else None
            if base_url is not None:
                await _validate_voicesanj_api_key(stripped, base_url=base_url)
            else:
                await _validate_voicesanj_api_key(stripped)
            changes["api_key"] = stripped
    selected_llm_provider = changes.get("llm_provider")
    if selected_llm_provider == "voicesanj":
        saved_shared_key = await session.get(PlatformSetting, "api_key")
        effective_llm_key = normalize_api_key(
            changes.get("api_key")
            or (saved_shared_key.value if saved_shared_key is not None else None)
        )
        if not effective_llm_key:
            raise ApiError("invalid_request", "LLM API key is required")
    if asr_api_key is not None:
        stripped_asr_key = normalize_api_key(str(asr_api_key))
        if stripped_asr_key:
            changes["asr_api_key"] = stripped_asr_key
    if decision_api_key is not None:
        stripped_decision_key = normalize_api_key(str(decision_api_key))
        if stripped_decision_key:
            changes["decision_api_key"] = stripped_decision_key
    if embedding_api_key is not None:
        stripped_embedding_key = normalize_api_key(str(embedding_api_key))
        if stripped_embedding_key:
            changes["embedding_api_key"] = stripped_embedding_key
    for secret_key, raw_secret in (
        ("ninerouter_api_key", ninerouter_api_key),
        ("bifrost_api_key", bifrost_api_key),
        ("openai_api_key", openai_api_key),
        ("deepseek_api_key", deepseek_api_key),
    ):
        if raw_secret is None:
            continue
        stripped_secret = normalize_api_key(str(raw_secret))
        if stripped_secret:
            try:
                changes[secret_key] = encrypt_secret(stripped_secret)
            except RuntimeError as exc:
                raise ApiError("invalid_request", str(exc)) from exc
    # Each capability runs on exactly one gateway; the credential and the model live on it.
    direct_provider_models = {
        "asr_ai_provider": "asr_model",
        "analysis_provider": "analysis_model",
        "assistant_provider": "assistant_model",
        "correction_provider": "correction_models",
        "decision_provider": "decision_model",
        "embedding_provider": "embedding_model",
        "coach_provider": "coach_model",
        "meeting_provider": "meeting_model",
        "contact_summary_provider": "contact_summary_model",
        "diarization_provider": "diarization_model",
    }
    gateway_credentials = {
        "ninerouter_direct": ("ninerouter", "9Router"),
        "bifrost_direct": ("bifrost", "Bifrost"),
        "openai_direct": ("openai", "OpenAI"),
        "deepseek_direct": ("deepseek", "DeepSeek"),
    }
    for provider_key, model_suffix in direct_provider_models.items():
        touched = {
            provider_key,
            "ninerouter_api_key",
            "bifrost_api_key",
            "openai_api_key",
            "deepseek_api_key",
        }
        touched.update(
            {
                f"ninerouter_{model_suffix}",
                f"bifrost_{model_suffix}",
                f"openai_{model_suffix}",
                f"deepseek_{model_suffix}",
            }
        )
        if not touched.intersection(changes):
            continue
        saved_provider = await session.get(PlatformSetting, provider_key)
        provider = str(
            changes.get(provider_key, saved_provider.value if saved_provider else "aiservice")
        )
        credential = gateway_credentials.get(provider)
        if credential is None:
            continue
        prefix, label = credential
        secret_key = f"{prefix}_api_key"
        model_key = f"{prefix}_{model_suffix}"
        saved_secret = await session.get(PlatformSetting, secret_key)
        encrypted = changes.get(secret_key) or (saved_secret.value if saved_secret else "")
        try:
            if not decrypt_secret(encrypted):
                raise ApiError("invalid_request", f"{label} API key is required")
        except RuntimeError as exc:
            raise ApiError("invalid_request", str(exc)) from exc
        selected = changes.get(model_key)
        if selected is None:
            saved_model = await session.get(PlatformSetting, model_key)
            selected = saved_model.value if saved_model else None
        if model_suffix == "correction_models":
            if isinstance(selected, str):
                try:
                    selected = json.loads(selected)
                except ValueError:
                    selected = []
            valid = (
                isinstance(selected, list)
                and bool(selected)
                and all(str(item).strip() for item in selected)
            )
        else:
            valid = isinstance(selected, str) and bool(selected.strip())
        if not valid:
            raise ApiError("invalid_request", f"{model_key} is required")
    # A modern provider selection takes precedence over a stale legacy field.
    if "asr_ai_provider" in changes:
        changes.pop("asr_provider", None)
    selected_asr_provider = changes.get("asr_provider")
    if selected_asr_provider == "local":
        changes["asr_ai_provider"] = "local"
    if "asr_ai_provider" in changes or "asr_model" in changes:
        selected = changes.get("asr_ai_provider")
        if selected is None:
            saved = await session.get(PlatformSetting, "asr_ai_provider")
            selected = saved.value if saved else "aiservice"
        if selected == "local":
            if "asr_model" not in changes:
                previous = await session.get(PlatformSetting, "asr_model")
                changes["asr_model"] = (
                    previous.value
                    if previous and "tinyasr" in previous.value.lower()
                    else DEFAULT_TINYASR_MODEL
                )
            try:
                validate_local_asr(get_settings(), changes["asr_model"].strip())
            except ProviderError as exc:
                raise ApiError(exc.code, exc.detail) from exc
    if selected_asr_provider in {"voicesanj", "openai_compatible"}:
        saved_asr_key = await session.get(PlatformSetting, "asr_api_key")
        effective_asr_key = normalize_api_key(
            changes.get("asr_api_key")
            or (saved_asr_key.value if saved_asr_key is not None else None)
        )
        if not effective_asr_key and selected_asr_provider == "voicesanj":
            saved_shared_key = await session.get(PlatformSetting, "api_key")
            effective_asr_key = normalize_api_key(
                changes.get("api_key")
                or (saved_shared_key.value if saved_shared_key is not None else None)
            )
        if not effective_asr_key:
            raise ApiError("invalid_request", "ASR API key is required")
    for url_key in (
        "voicesanj_base_url",
        "asr_base_url",
        "embedding_base_url",
        "ninerouter_base_url",
        "bifrost_base_url",
        "openai_base_url",
        "deepseek_base_url",
    ):
        if url_key not in changes:
            continue
        try:
            changes[url_key] = normalize_provider_base_url(changes[url_key])
            await assert_provider_host_public(changes[url_key])
        except ValueError as exc:
            raise ApiError("invalid_request", str(exc)) from exc
    prompt_version = changes.get("prompt_version")
    if prompt_version is not None and prompt_version not in available_prompt_versions():
        raise ApiError("invalid_request", f"unknown prompt version: {prompt_version}")
    extract_prompt = changes.pop("extract_prompt", None)
    if extract_prompt is not None:
        active_prompt_version = prompt_version
        if active_prompt_version is None:
            active_prompt_version = (await effective_models(session))["prompt_version"]
        if active_prompt_version != "extract-fa-v3":
            raise ApiError("invalid_request", "extract prompt editing requires extract-fa-v3")
        extract_prompt = extract_prompt.strip()
        if not extract_prompt:
            raise ApiError("invalid_request", "extract_prompt must not be empty")
    for key in ("asr_model", "llm_model", "chat_model"):
        if key in changes:
            changes[key] = str(changes[key]).strip()
    ninerouter_prompt_keys = optional_blank_keys
    for key in ninerouter_prompt_keys:
        if key in changes:
            changes[key] = str(changes[key]).strip()
    for key in (
        "correction_audio_models",
        "correction_text_models",
        "ninerouter_correction_models",
        "bifrost_correction_models",
    ):
        if key not in changes:
            continue
        normalized = [str(item).strip() for item in changes[key] if str(item).strip()]
        if key in {"ninerouter_correction_models", "bifrost_correction_models"} and not normalized:
            # Direct-gateway correction lists may be blank; resolve_provider_settings
            # then falls back to the shared correction_* model lists.
            changes[key] = []
            continue
        if not normalized or len(normalized) != len(set(normalized)):
            raise ApiError("invalid_request", f"{key} must contain unique model ids")
        changes[key] = normalized
    if "call_asr_fallback_models" in changes:
        models = [model.strip() for model in changes["call_asr_fallback_models"]]
        if any(not model or len(model) > 200 for model in models) or len(set(models)) != len(
            models
        ):
            raise ApiError(
                "call_asr_settings_invalid",
                "مدل‌های جایگزین تماس را با شناسه‌های معتبر و بدون تکرار انتخاب کنید.",
            )
        changes["call_asr_fallback_models"] = models
    if changes.get("call_asr_model") and re.search(r"\s", changes["call_asr_model"]):
        raise ApiError(
            "call_asr_settings_invalid",
            "شناسه مدل تبدیل صدای تماس (از فهرست AISERVICE یا مدل سفارشی) نباید فاصله داشته باشد.",
        )
    denoiser_model = changes.get("audio_denoiser_model")
    if denoiser_model is not None and denoiser_model not in DENOISER_MODELS:
        raise ApiError("invalid_request", f"unknown denoiser model: {denoiser_model}")
    enhancement_model = changes.get("audio_enhancement_model")
    if enhancement_model is not None and enhancement_model not in ENHANCEMENT_MODELS:
        raise ApiError("invalid_request", f"unknown enhancement model: {enhancement_model}")
    for key, value in changes.items():
        row = await session.get(PlatformSetting, key)
        if row is None:
            session.add(
                PlatformSetting(
                    key=key,
                    value=(
                        json.dumps(value, ensure_ascii=False)
                        if isinstance(value, list)
                        else str(value)
                    ),
                )
            )
        else:
            row.value = (
                json.dumps(value, ensure_ascii=False) if isinstance(value, list) else str(value)
            )
            row.updated_at = datetime.now(UTC)
    if extract_prompt is not None:
        row = await session.get(PlatformSetting, EXTRACT_PROMPT_KEY)
        if row is None:
            session.add(PlatformSetting(key=EXTRACT_PROMPT_KEY, value=extract_prompt))
        else:
            row.value = extract_prompt
            row.updated_at = datetime.now(UTC)
    if assistant_instructions is not None:
        row = await session.get(PlatformSetting, "assistant-instructions")
        if row is None:
            session.add(
                PlatformSetting(key="assistant-instructions", value=assistant_instructions.strip())
            )
        else:
            row.value = assistant_instructions.strip()
            row.updated_at = datetime.now(UTC)
    if public_assistant_instructions is not None:
        # A blank value reverts to the packaged default seed description.
        row = await session.get(PlatformSetting, PUBLIC_ASSISTANT_INSTRUCTIONS_KEY)
        if row is None:
            session.add(
                PlatformSetting(
                    key=PUBLIC_ASSISTANT_INSTRUCTIONS_KEY,
                    value=public_assistant_instructions.strip(),
                )
            )
        else:
            row.value = public_assistant_instructions.strip()
            row.updated_at = datetime.now(UTC)
    if coach_prompt is not None:
        # A blank value reverts to the packaged default prompt.
        row = await session.get(PlatformSetting, COACH_PROMPT_KEY)
        if row is None:
            session.add(PlatformSetting(key=COACH_PROMPT_KEY, value=coach_prompt.strip()))
        else:
            row.value = coach_prompt.strip()
            row.updated_at = datetime.now(UTC)
    if meeting_prompt is not None:
        # A blank value reverts to the packaged default prompt.
        row = await session.get(PlatformSetting, MEETING_PROMPT_KEY)
        if row is None:
            session.add(PlatformSetting(key=MEETING_PROMPT_KEY, value=meeting_prompt.strip()))
        else:
            row.value = meeting_prompt.strip()
            row.updated_at = datetime.now(UTC)
    if contact_summary_prompt is not None:
        # A blank value reverts to the packaged default prompt.
        row = await session.get(PlatformSetting, CONTACT_SUMMARY_PROMPT_KEY)
        if row is None:
            session.add(
                PlatformSetting(
                    key=CONTACT_SUMMARY_PROMPT_KEY, value=contact_summary_prompt.strip()
                )
            )
        else:
            row.value = contact_summary_prompt.strip()
            row.updated_at = datetime.now(UTC)
    changed_settings = set(changes)
    if meeting_prompt is not None:
        changed_settings.add("meeting_prompt")
    if coach_prompt is not None:
        changed_settings.add("coach_prompt")
    if contact_summary_prompt is not None:
        changed_settings.add("contact_summary_prompt")
    if extract_prompt is not None:
        changed_settings.add("extract_prompt")
    if assistant_instructions is not None:
        changed_settings.add("assistant_instructions")
    if public_assistant_instructions is not None:
        changed_settings.add("public_assistant_instructions")
    audit_payload: dict[str, Any] = {"changed_settings": sorted(changed_settings)}
    providers = {
        key: value
        for key, value in changes.items()
        if key.endswith("_provider") and key != "llm_provider"
    }
    if providers:
        audit_payload["providers"] = providers
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="settings.update",
        payload=audit_payload,
        ip=client_ip(request),
    )
    await session.flush()
    if embedding_configuration_changed:
        await knowledge.invalidate_embeddings()
    return await settings_public_view(session)


async def _validate_voicesanj_api_key(api_key: str, base_url: str | None = None) -> None:
    """Reject keys that VoiceSanj will not accept before persisting them."""
    if base_url is not None:
        try:
            base_url = normalize_provider_base_url(base_url)
            await assert_provider_host_public(base_url)
        except ValueError as exc:
            raise ApiError("invalid_request", str(exc)) from exc
    runtime = get_settings().model_copy(
        update={
            "voicesanj_api_key": api_key,
            "voicesanj_base_url": base_url or get_settings().voicesanj_base_url,
        }
    )
    if not (runtime.voicesanj_base_url or "").strip():
        raise ApiError("invalid_request", "VOICESANJ_BASE_URL is not configured")
    try:
        await VoiceSanjClient(runtime).validate_api_key()
    except ProviderError as exc:
        raise ApiError(
            "invalid_request",
            exc.detail,
            retryable=exc.retryable,
        ) from exc
    except Exception as exc:  # noqa: BLE001 - surface probe failure to admin UI
        raise ApiError(
            "invalid_request",
            f"اعتبارسنجی کلید API ناموفق بود: {exc}",
        ) from exc


@router.get("/models", response_model=list[ProviderModelOut])
async def list_provider_models(staff: StaffDep, session: StaffSession) -> list[ProviderModelOut]:
    """Proxy VoiceSanj model catalog for the admin model picker (user API)."""
    runtime = await resolve_provider_settings(session)
    if not (runtime.voicesanj_base_url or "").strip():
        raise ApiError("invalid_request", "VOICESANJ_BASE_URL is not configured")
    if not (runtime.voicesanj_api_key or "").strip():
        raise ApiError(
            "invalid_request",
            "کلید API تنظیم نشده است. ابتدا آن را در تنظیمات مدل ذخیره کنید.",
        )
    try:
        client = VoiceSanjClient(runtime)
        rows = await client.list_models()
    except ProviderError as exc:
        code = "invalid_request" if not exc.retryable else "internal"
        raise ApiError(code, exc.detail, retryable=exc.retryable) from exc
    except Exception as exc:  # noqa: BLE001 - surface provider failure to admin UI
        raise ApiError("internal", f"failed to list models: {exc}") from exc

    out: list[ProviderModelOut] = []
    for item in rows:
        model_id = str(item.get("id") or item.get("model_id") or "").strip()
        if not model_id:
            continue
        kind = str(item.get("kind") or "").strip().lower() or "unknown"
        display = str(item.get("display_name") or model_id).strip()
        available_raw = item.get("available")
        available = available_raw if isinstance(available_raw, bool) else None
        out.append(
            ProviderModelOut(
                id=model_id,
                kind=kind,
                display_name=display,
                description=str(item.get("description") or ""),
                recommended=bool(item.get("recommended")),
                available=available,
                status=str(item["status"]) if item.get("status") is not None else None,
                language=str(item["language"]) if item.get("language") is not None else None,
                model_id=str(item["model_id"]) if item.get("model_id") is not None else None,
                architecture=(
                    str(item["architecture"]) if item.get("architecture") is not None else None
                ),
                license=str(item["license"]) if item.get("license") is not None else None,
            )
        )
    return sorted(
        out,
        key=lambda item: (
            item.kind,
            item.available is False,
            not item.recommended,
            item.display_name.casefold(),
        ),
    )


_GATEWAY_DEFAULTS = {
    "ninerouter": "http://127.0.0.1:20128",
    "bifrost": "http://127.0.0.1:8080",
    "openai": "https://api.openai.com",
    "deepseek": "https://api.deepseek.com",
}
_GATEWAY_FIELDS = ("base_url", "api_key", "connect_timeout_seconds", "read_timeout_seconds")


async def _gateway_runtime(
    session: AsyncSession, prefix: str, payload: BaseModel | None = None
) -> Settings:
    """Build a runtime settings object for one external gateway.

    Connection discovery must not depend on models or on the other gateway's
    configuration, so every value falls back to the stored setting and then to
    the documented default.
    """
    updates = payload.model_dump(exclude_none=True) if payload else {}
    values: dict[str, Any] = {}
    for field in _GATEWAY_FIELDS:
        key = f"{prefix}_{field}"
        value = updates.get(key)
        if field == "api_key":
            value = normalize_api_key(value)
            if not value:
                row = await session.get(PlatformSetting, key)
                if row is not None:
                    value = decrypt_secret(row.value)
        elif value is None:
            row = await session.get(PlatformSetting, key)
            if row is not None:
                value = row.value
        if value is not None:
            values[key] = value
    try:
        values[f"{prefix}_base_url"] = normalize_provider_base_url(
            str(values.get(f"{prefix}_base_url") or _GATEWAY_DEFAULTS[prefix])
        )
        await assert_provider_host_public(str(values[f"{prefix}_base_url"]))
    except ValueError as exc:
        raise ApiError("invalid_request", str(exc)) from exc
    for field in ("connect_timeout_seconds", "read_timeout_seconds"):
        key = f"{prefix}_{field}"
        if key in values:
            values[key] = float(values[key])
    return get_settings().model_copy(update=values)


async def _ninerouter_runtime(
    session: AsyncSession, payload: NineRouterConnectionInput | None = None
) -> Settings:
    return await _gateway_runtime(session, "ninerouter", payload)


async def _bifrost_runtime(
    session: AsyncSession, payload: BifrostConnectionInput | None = None
) -> Settings:
    return await _gateway_runtime(session, "bifrost", payload)


async def _openai_runtime(
    session: AsyncSession, payload: OpenAIConnectionInput | None = None
) -> Settings:
    return await _gateway_runtime(session, "openai", payload)


async def _deepseek_runtime(
    session: AsyncSession, payload: DeepSeekConnectionInput | None = None
) -> Settings:
    return await _gateway_runtime(session, "deepseek", payload)


async def _gateway_client(
    session: AsyncSession, provider: str, payload: BaseModel | None = None
) -> GatewayClient:
    if provider == BIFROST.provider:
        runtime = await _bifrost_runtime(
            session, payload if isinstance(payload, BifrostConnectionInput) else None
        )
        return BifrostClient(runtime)
    if provider == OPENAI.provider:
        runtime = await _openai_runtime(
            session, payload if isinstance(payload, OpenAIConnectionInput) else None
        )
        return OpenAIClient(runtime)
    if provider == DEEPSEEK.provider:
        runtime = await _deepseek_runtime(
            session, payload if isinstance(payload, DeepSeekConnectionInput) else None
        )
        return DeepSeekClient(runtime)
    runtime = await _ninerouter_runtime(
        session, payload if isinstance(payload, NineRouterConnectionInput) else None
    )
    return NineRouterClient(runtime)


async def _gateway_models(
    session: AsyncSession, provider: str, kind: str, payload: BaseModel | None = None
) -> list[ProviderModelOut]:
    client = None
    try:
        client = await _gateway_client(session, provider, payload)
        rows = await client.list_models(kind)
    except ProviderError as exc:
        raise ApiError(
            "internal" if exc.retryable else "invalid_request", exc.detail, retryable=exc.retryable
        ) from exc
    except (RuntimeError, ValueError) as exc:
        raise ApiError("invalid_request", str(exc)) from exc
    finally:
        if client is not None:
            await client.close()
    mapped_kind = "asr" if kind == "stt" else "embedding" if kind == "embedding" else "llm"
    return [
        ProviderModelOut(
            id=str(item["id"]),
            kind=mapped_kind,
            display_name=str(item.get("display_name") or item["id"]),
            description=str(item.get("description") or ""),
            available=True,
            status="ready",
        )
        for item in rows
    ]


@router.get("/ninerouter/models", response_model=list[ProviderModelOut])
async def list_ninerouter_models(
    staff: StaffDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, NINE_ROUTER.provider, kind)


@router.post("/ninerouter/models", response_model=list[ProviderModelOut])
async def preview_ninerouter_models(
    payload: NineRouterConnectionInput,
    staff: SuperAdminDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, NINE_ROUTER.provider, kind, payload)


@router.get("/bifrost/models", response_model=list[ProviderModelOut])
async def list_bifrost_models(
    staff: StaffDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, BIFROST.provider, kind)


@router.post("/bifrost/models", response_model=list[ProviderModelOut])
async def preview_bifrost_models(
    payload: BifrostConnectionInput,
    staff: SuperAdminDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, BIFROST.provider, kind, payload)


_GATEWAY_AUDIT = {
    NINE_ROUTER.provider: "ninerouter",
    BIFROST.provider: "bifrost",
    OPENAI.provider: "openai",
    DEEPSEEK.provider: "deepseek",
}


async def _test_gateway_connection(
    request: Request,
    staff: StaffDep,
    session: AsyncSession,
    provider: str,
    payload: BaseModel | None = None,
) -> dict[str, Any]:
    action = f"{_GATEWAY_AUDIT[provider]}.connection_test"
    client = None
    try:
        client = await _gateway_client(session, provider, payload)
        health = await client.health()
        chat_models = await client.list_models("chat")
    except ProviderError as exc:
        await audit.record(
            session,
            actor_type="staff",
            actor_id=staff.id,
            action=action,
            payload={"provider": provider, "status": "failed"},
            ip=client_ip(request),
        )
        await session.commit()
        raise ApiError(
            "internal" if exc.retryable else "invalid_request", exc.detail, retryable=exc.retryable
        ) from exc
    except (RuntimeError, ValueError) as exc:
        raise ApiError("invalid_request", str(exc)) from exc
    finally:
        if client is not None:
            await client.close()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action=action,
        payload={"provider": provider, "status": "connected"},
        ip=client_ip(request),
    )
    return {
        "status": "connected",
        "version": health.get("version"),
        "chat_models": len(chat_models),
    }


@router.post("/ninerouter/test")
async def test_ninerouter_connection(
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
    payload: NineRouterConnectionInput | None = None,
) -> dict[str, Any]:
    return await _test_gateway_connection(request, staff, session, NINE_ROUTER.provider, payload)


@router.post("/bifrost/test")
async def test_bifrost_connection(
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
    payload: BifrostConnectionInput | None = None,
) -> dict[str, Any]:
    return await _test_gateway_connection(request, staff, session, BIFROST.provider, payload)


@router.get("/openai/models", response_model=list[ProviderModelOut])
async def list_openai_models(
    staff: StaffDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, OPENAI.provider, kind)


@router.post("/openai/models", response_model=list[ProviderModelOut])
async def preview_openai_models(
    payload: OpenAIConnectionInput,
    staff: SuperAdminDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, OPENAI.provider, kind, payload)


@router.post("/openai/test")
async def test_openai_connection(
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
    payload: OpenAIConnectionInput | None = None,
) -> dict[str, Any]:
    return await _test_gateway_connection(request, staff, session, OPENAI.provider, payload)


@router.get("/deepseek/models", response_model=list[ProviderModelOut])
async def list_deepseek_models(
    staff: StaffDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, DEEPSEEK.provider, kind)


@router.post("/deepseek/models", response_model=list[ProviderModelOut])
async def preview_deepseek_models(
    payload: DeepSeekConnectionInput,
    staff: SuperAdminDep,
    session: StaffSession,
    kind: Annotated[str, Query(pattern="^(chat|stt|embedding)$")] = "chat",
) -> list[ProviderModelOut]:
    return await _gateway_models(session, DEEPSEEK.provider, kind, payload)


@router.post("/deepseek/test")
async def test_deepseek_connection(
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
    payload: DeepSeekConnectionInput | None = None,
) -> dict[str, Any]:
    return await _test_gateway_connection(request, staff, session, DEEPSEEK.provider, payload)


_KIND_BY_CAPABILITY: dict[str, str] = {
    "asr": "stt",
    "analysis": "chat",
    "assistant": "chat",
    "correction": "chat",
    "coach": "chat",
    "meeting": "chat",
    "contact_summary": "chat",
    "decision": "chat",
    "embedding": "embedding",
    # Speaker diarization has no gateway catalogue kind of its own yet: both gateways
    # expose diarization models on their general chat catalog, so the route check asks
    # there and the model id is verified like any other gateway model.
    "diarization": "chat",
}
_ROUTE_CHECK_CAPABILITIES: tuple[str, ...] = (
    "asr",
    "analysis",
    "assistant",
    "correction",
    "coach",
    "meeting",
    "contact_summary",
    "decision",
    "embedding",
    "diarization",
)


def _step_report(
    capability: str,
    step: ChainStep,
    gateways: dict[str, dict[str, Any]],
    catalogs: dict[tuple[str, str], set[str] | None],
) -> dict[str, Any]:
    """Explain whether this single step would reach its model right now."""
    if step.provider == BIFROST.provider:
        flavor = BIFROST
    elif step.provider == OPENAI.provider:
        flavor = OPENAI
    elif step.provider == DEEPSEEK.provider:
        flavor = DEEPSEEK
    else:
        flavor = NINE_ROUTER
    item: dict[str, Any] = {
        "provider": step.provider,
        "label": step.label,
        "model": step.model,
        "mode": step.mode,
        "status": "ok",
        "code": None,
        "message": "",
    }
    if step.provider == "local":
        item.update(
            status="unknown",
            message="اجرای محلی؛ نصب مدل را با یک تماس آزمایشی روی پردازشگر بررسی کنید.",
        )
        return item
    if not is_direct(step.provider):
        item.update({"status": "local", "message": "اجرا روی AISERVICE"})
        return item
    gateway = gateways.get(step.provider)
    if not step.model:
        item.update(
            {
                "status": "error",
                "code": "ninerouter_model_missing",
                "message": f"برای اجرای مستقیم از {flavor.label}، انتخاب مدل الزامی است.",
            }
        )
    elif flavor.requires_provider_prefix and "/" not in step.model:
        item.update(
            {
                "status": "error",
                "code": "bifrost_model_format",
                "message": f"شناسهٔ مدل {flavor.label} باید به شکل provider/model باشد.",
            }
        )
    elif gateway is None or gateway["status"] != "connected":
        item.update(
            {
                "status": "error",
                "code": "gateway_unreachable",
                "message": (gateway or {}).get("message")
                or f"اتصال به {flavor.label} برقرار نشد. آدرس و دسترسی شبکه را بررسی کنید.",
            }
        )
    else:
        catalog = catalogs.get((step.provider, _KIND_BY_CAPABILITY[capability]))
        if catalog is None:
            item.update(
                {
                    "status": "unknown",
                    "message": f"کاتالوگ این نوع مدل از {flavor.label} خوانده نشد؛ "
                    "انطباق مدل بررسی نشد.",
                }
            )
        elif step.model not in catalog:
            item.update(
                {
                    "status": "error",
                    "code": "gateway_model_missing",
                    "message": (
                        f"مدل «{step.model}» در فهرست {flavor.label} نیست. "
                        f"آن را دقیقاً مطابق «بازیابی مدل‌های {flavor.label}» وارد کنید."
                    ),
                }
            )
    return item


@router.post("/route-check")
async def check_provider_routes(staff: StaffDep, session: StaffSession) -> dict[str, Any]:
    """Report every step of each capability chain and whether the gateway knows the model."""
    values = await effective_models(session)
    chains = {
        capability: capability_chain(values, capability) for capability in _ROUTE_CHECK_CAPABILITIES
    }
    needed: dict[str, set[str]] = {}
    for capability, steps in chains.items():
        kind = _KIND_BY_CAPABILITY[capability]
        for step in steps:
            if is_direct(step.provider):
                needed.setdefault(step.provider, set()).add(kind)
    gateways: dict[str, dict[str, Any]] = {}
    catalogs: dict[tuple[str, str], set[str] | None] = {}
    for provider, kinds in needed.items():
        if provider == BIFROST.provider:
            flavor = BIFROST
            prefix = "bifrost"
        elif provider == OPENAI.provider:
            flavor = OPENAI
            prefix = "openai"
        elif provider == DEEPSEEK.provider:
            flavor = DEEPSEEK
            prefix = "deepseek"
        else:
            flavor = NINE_ROUTER
            prefix = "ninerouter"
        info: dict[str, Any] = {
            "provider": provider,
            "label": flavor.label,
            "status": "connected",
            "url": str(values.get(f"{prefix}_base_url", "")),
            "version": None,
            "message": "",
        }
        client = None
        try:
            client = await _gateway_client(session, provider)
            health = await client.health()
            info["version"] = health.get("version")
            for kind in sorted(kinds):
                try:
                    catalogs[(provider, kind)] = {
                        str(row["id"]) for row in await client.list_models(kind)
                    }
                except ProviderError:
                    # An older gateway may not expose this catalog; the model is then unverified.
                    catalogs[(provider, kind)] = None
        except ProviderError as exc:
            info.update({"status": "unreachable", "message": exc.detail})
        except (RuntimeError, ValueError) as exc:
            info.update({"status": "unreachable", "message": str(exc)})
        finally:
            if client is not None:
                await client.close()
        gateways[provider] = info
    rows: list[dict[str, Any]] = []
    for capability in _ROUTE_CHECK_CAPABILITIES:
        step_rows = [
            _step_report(capability, step, gateways, catalogs) for step in chains[capability]
        ]
        primary = step_rows[0]
        rows.append(
            {
                "capability": capability,
                "provider": primary["provider"],
                "gateway": primary["label"] if is_direct(primary["provider"]) else None,
                "model": primary["model"],
                "status": primary["status"],
                "code": primary["code"],
                "message": primary["message"],
                "steps": step_rows,
            }
        )
    return {
        "gateways": list(gateways.values()),
        "gateway": next(iter(gateways.values()), None),
        "capabilities": rows,
        "ok": all(
            step["status"] in {"ok", "local", "unknown"} for row in rows for step in row["steps"]
        ),
    }


@router.post("/settings/test-correction")
async def test_correction_path(staff: StaffDep, session: StaffSession) -> dict[str, Any]:
    runtime = await resolve_provider_settings(session, capability="correction")
    stages: list[dict[str, str]] = []
    source = [
        {
            "id": "connection-test-1",
            "channel": 0,
            "t_start_ms": 0,
            "t_end_ms": 1500,
            "text": "سلام وقت بخیر شماره سفارش ۱۲۳ است.",
        }
    ]
    revision = SimpleNamespace(
        text_models=runtime.correction_text_models,
        idempotency_key=f"admin-correction-test-{uuid4()}",
    )
    client = CorrectionClient(runtime)
    current_stage = "submit"
    try:
        if is_direct(runtime.active_ai_provider):
            model = runtime.correction_text_models[0]
            result = await client.complete_direct(
                source,
                runtime.correction_prompt,
                model=model,
            )
            stages.append({"stage": "provider", "status": "succeeded"})
            validate_result(
                source,
                result,
                max_uncertain_ratio=runtime.correction_max_uncertain_ratio,
            )
            stages.append({"stage": "validation", "status": "succeeded"})
            return {"status": "succeeded", "model": model, "stages": stages}
        task_id = await client.submit(
            cast(TranscriptRevision, revision),
            source,
            runtime.correction_prompt,
            model=runtime.correction_text_models[0],
        )
        stages.append({"stage": "submit", "status": "succeeded"})
        current_stage = "provider"
        deadline = asyncio.get_running_loop().time() + 30
        while True:
            task = await client.status(task_id)
            task_status = str(task.get("status") or "unknown")
            if task_status in {"succeeded", "partially_succeeded"}:
                stages.append({"stage": "provider", "status": task_status})
                result = await client.result(task_id)
                current_stage = "validation"
                validate_result(
                    source,
                    result,
                    max_uncertain_ratio=runtime.correction_max_uncertain_ratio,
                )
                stages.append({"stage": "validation", "status": "succeeded"})
                return {"status": "succeeded", "task_id": task_id, "stages": stages}
            if task_status in {"failed", "cancelled"}:
                stages.append({"stage": "provider", "status": task_status})
                raise ApiError(
                    "invalid_request",
                    str(task.get("error") or task.get("error_code") or task_status),
                )
            if asyncio.get_running_loop().time() >= deadline:
                stages.append({"stage": "provider", "status": task_status})
                return {"status": "running", "task_id": task_id, "stages": stages}
            await asyncio.sleep(1)
    except ApiError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ApiError(
            "invalid_request",
            f"آزمایش مسیر تصحیح در مرحله {current_stage} ناموفق بود: {exc}",
        ) from exc
    finally:
        await client.close()


@router.get("/packages")
async def admin_list_packages(
    staff: StaffDep,
    session: StaffSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
) -> dict[str, Any]:
    total = int((await session.execute(select(func.count(Package.id)))).scalar_one())
    rows = (
        (
            await session.execute(
                select(Package).order_by(Package.minutes).offset(offset).limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return {
        "items": [PackageOut.model_validate(row) for row in rows],
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(rows) < total else None,
    }


@router.post("/packages", response_model=PackageOut, status_code=status.HTTP_201_CREATED)
async def create_package(
    payload: PackageCreate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> PackageOut:
    package = Package(
        name=payload.name,
        minutes=payload.minutes,
        price_toman=payload.price_toman,
        active=payload.active,
    )
    session.add(package)
    await session.flush()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="package.create",
        payload={"package_id": str(package.id), "name": payload.name},
        ip=client_ip(request),
    )
    return PackageOut.model_validate(package)


@router.delete("/packages/{package_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_package(
    package_id: UUID, request: Request, staff: SuperAdminDep, session: StaffSession
) -> None:
    package = await session.get(Package, package_id)
    if package is None:
        raise ApiError("not_found", "package not found")
    package.active = False
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="package.deactivate",
        payload={"package_id": str(package_id)},
        ip=client_ip(request),
    )


@router.patch("/packages/{package_id}", response_model=PackageOut)
async def update_package(
    package_id: UUID,
    payload: PackageUpdate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> PackageOut:
    package = await session.get(Package, package_id, with_for_update=True)
    if package is None:
        raise ApiError("not_found", "package not found")
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    reason = changes.pop("reason", None)
    renamed = changes.get("name")
    if renamed is not None and renamed != package.name:
        clash = (
            await session.execute(
                select(Package.id).where(
                    func.lower(Package.name) == renamed.lower(),
                    Package.active.is_(True),
                    Package.id != package.id,
                )
            )
        ).scalar_one_or_none()
        if clash is not None:
            raise ApiError("conflict", "another active package already uses this name")
    for field, value in changes.items():
        setattr(package, field, value)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="package.update",
        payload={"package_id": str(package_id), "changes": changes, "reason": reason},
        ip=client_ip(request),
    )
    return PackageOut.model_validate(package)


@router.get("/audit")
async def list_audit_events(
    staff: StaffDep,
    session: StaffSession,
    tenant_id: Annotated[UUID | None, Query()] = None,
    action: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    stmt = select(AuditEvent)
    if tenant_id:
        stmt = stmt.where(AuditEvent.tenant_id == tenant_id)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
    total = int(
        (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    )
    rows = (
        (
            await session.execute(
                stmt.order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return {
        "items": [AuditEventOut.model_validate(row) for row in rows],
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(rows) < total else None,
    }


@router.get("/tenants/{tenant_id}/ledger")
async def tenant_ledger(
    tenant_id: UUID,
    staff: StaffDep,
    session: StaffSession,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    total = int(
        (
            await session.execute(
                select(func.count(LedgerEntry.id)).where(LedgerEntry.tenant_id == tenant_id)
            )
        ).scalar_one()
    )
    rows = (
        await session.execute(
            select(LedgerEntry)
            .where(LedgerEntry.tenant_id == tenant_id)
            .order_by(LedgerEntry.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    ).scalars()
    items = [
        {
            "id": str(row.id),
            "kind": "api_request" if row.idempotency_key.startswith("api:") else row.kind,
            "seconds_delta": row.seconds_delta,
            "toman_delta": row.toman_delta,
            "call_id": str(row.call_id) if row.call_id else None,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]
    return {
        "items": items,
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(items) < total else None,
    }


@router.get("/tenants/{tenant_id}/transcripts/count")
async def tenant_transcript_count(
    tenant_id: UUID, staff: StaffDep, session: StaffSession
) -> dict[str, int]:
    total = int(
        (
            await session.execute(
                select(func.count(Transcript.call_id)).where(Transcript.tenant_id == tenant_id)
            )
        ).scalar_one()
    )
    return {"transcripts": total}


@router.get("/staff")
async def list_staff(
    staff: StaffDep,
    session: StaffSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
) -> dict[str, Any]:
    total = int((await session.execute(select(func.count(StaffUser.id)))).scalar_one())
    rows = (
        (
            await session.execute(
                select(StaffUser).order_by(StaffUser.created_at).offset(offset).limit(limit)
            )
        )
        .scalars()
        .all()
    )
    items = [
        {
            "id": str(row.id),
            "email": row.email,
            "role": row.role,
            "two_factor_enabled": bool(row.totp_secret),
            "disabled_at": row.disabled_at,
            "created_at": row.created_at,
        }
        for row in rows
    ]
    return {
        "items": items,
        "total": total,
        "next_cursor": str(offset + limit) if offset + len(items) < total else None,
    }


@router.post("/staff", status_code=status.HTTP_201_CREATED)
async def create_staff(
    payload: StaffCreate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    email = str(payload.email).strip().lower()
    if (
        await session.execute(select(StaffUser.id).where(StaffUser.email == email))
    ).scalar_one_or_none():
        raise ApiError("conflict_idempotency", "staff email already exists")
    row = StaffUser(
        email=email,
        password_hash=await hash_password_async(payload.password),
        role=payload.role,
    )
    session.add(row)
    await session.flush()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.create",
        payload={"staff_id": str(row.id), "email": email, "role": row.role},
        ip=client_ip(request),
    )
    return {"id": str(row.id), "email": row.email, "role": row.role, "disabled_at": None}


@router.patch("/staff/{staff_id}/role")
async def update_staff_role(
    staff_id: UUID,
    payload: StaffRoleUpdate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, str]:
    # Serialize role changes, then recheck the actor to prevent concurrent mutual demotions.
    await session.execute(text("SELECT pg_advisory_xact_lock(517204391)"))
    actor = await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    if actor.role != "super_admin" or actor.disabled_at is not None:
        raise ApiError("forbidden", "از مدیر کل فعال بخواهید نقش کاربر را تغییر دهد.")
    if staff_id == staff.id:
        raise ApiError(
            "invalid_request", "برای تغییر نقش حساب خودتان از مدیر کل دیگری بخواهید اقدام کند."
        )
    row = await session.get(StaffUser, staff_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "کاربر ادمین پیدا نشد؛ فهرست کاربران را تازه کنید.")
    previous_role = row.role
    row.role = payload.role
    await session.flush()
    await session.execute(
        update(StaffRefreshToken)
        .where(StaffRefreshToken.staff_user_id == row.id, StaffRefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.role_update",
        payload={"staff_id": str(row.id), "previous_role": previous_role, "role": row.role},
        ip=client_ip(request),
    )
    return {"id": str(row.id), "role": row.role}


@router.post("/staff/{staff_id}/disable")
async def disable_staff(
    staff_id: UUID,
    payload: StaffSensitiveAction,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    if staff_id == staff.id:
        raise ApiError("invalid_request", "you cannot disable your own account")
    row = await session.get(StaffUser, staff_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "staff user not found")
    row.disabled_at = datetime.now(UTC)
    await session.execute(
        update(StaffRefreshToken)
        .where(StaffRefreshToken.staff_user_id == row.id, StaffRefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.disable",
        payload={"staff_id": str(row.id)},
        ip=client_ip(request),
    )
    return {"id": str(row.id), "disabled_at": row.disabled_at}


@router.post("/staff/{staff_id}/activate")
async def activate_staff(
    staff_id: UUID,
    payload: StaffSensitiveAction,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    row = await session.get(StaffUser, staff_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "staff user not found")
    row.disabled_at = None
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.activate",
        payload={"staff_id": str(row.id)},
        ip=client_ip(request),
    )
    return {"id": str(row.id), "disabled_at": None}


@router.post("/staff/{staff_id}/reset-password")
async def reset_staff_password(
    staff_id: UUID,
    payload: StaffPasswordReset,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, str]:
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    row = await session.get(StaffUser, staff_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "staff user not found")
    row.password_hash = await hash_password_async(payload.password)
    await session.execute(
        update(StaffRefreshToken)
        .where(StaffRefreshToken.staff_user_id == row.id, StaffRefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.password_reset",
        payload={"staff_id": str(row.id)},
        ip=client_ip(request),
    )
    return {"status": "updated"}


@router.post("/staff/{staff_id}/reset-totp")
async def reset_staff_totp(
    staff_id: UUID,
    payload: StaffSensitiveAction,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, str]:
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    row = await session.get(StaffUser, staff_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "staff user not found")
    row.totp_secret = None
    row.totp_pending_secret = None
    await session.execute(
        update(StaffRefreshToken)
        .where(StaffRefreshToken.staff_user_id == row.id, StaffRefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="staff.totp_reset",
        payload={"staff_id": str(row.id)},
        ip=client_ip(request),
    )
    return {"status": "reset"}
