"""State machine and persistence for export jobs.

The API writes a row plus an outbox entry in one tenant transaction. The
worker claims the row in a short tenant transaction, builds the artifact in a
separate read transaction, and records progress in short updates. Duplicate
queue deliveries are harmless: `claim` only accepts a `queued` row.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal, cast
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import session_scope
from app.errors import ApiError
from app.models import ExportJob
from app.services import queue
from app.services.outbox import stage as stage_outbox
from app.services.storage import get_storage

if TYPE_CHECKING:
    from app.deps import Principal

logger = logging.getLogger(__name__)

ACTIVE = ("queued", "running")
TERMINAL = ("succeeded", "failed", "canceled", "expired")
MAX_ATTEMPTS = 3
RETRY_MINUTES = (1, 5, 15)
STALE_AFTER = timedelta(minutes=15)
ARTIFACT_PREFIX = "exports"


def not_found() -> ApiError:
    return ApiError("export_not_found", "خروجی پیدا نشد؛ فهرست را تازه کنید.")


def not_ready() -> ApiError:
    return ApiError(
        "export_not_ready", "خروجی هنوز آماده نیست؛ وضعیت را در فهرست خروجی‌ها بررسی کنید."
    )


def expired() -> ApiError:
    return ApiError(
        "export_expired",
        "مدت نگهداری این خروجی گذشته است؛ یک خروجی جدید بسازید.",
    )


def quota() -> ApiError:
    return ApiError(
        "export_quota_exceeded",
        "سقف خروجی‌های هم‌زمان یا روزانه پر شده است؛ "
        "بعد از آماده‌شدن یا حذف خروجی‌های قبلی دوباره تلاش کنید.",
        retry_after=60,
    )


def unavailable() -> ApiError:
    return ApiError(
        "export_storage_unavailable",
        "آماده‌سازی خروجی انجام نشد؛ چند دقیقه بعد دوباره تلاش کنید.",
        retryable=True,
    )


class ExportCanceled(Exception):
    """Raised by an item callback when the requester canceled a running export."""


def principal_for(job: ExportJob) -> Principal:
    """Rebuild the requester identity captured when the job was created."""
    from app.deps import Principal

    return Principal(
        kind=cast(
            "Literal['user', 'staff', 'api_key']", job.options.get("requester_kind") or "user"
        ),
        id=job.requested_by,
        tenant_id=job.tenant_id,
        role=str(job.options.get("requester_role") or "member"),
    )


def artifact_key(job: ExportJob) -> str:
    return f"{ARTIFACT_PREFIX}/{job.tenant_id}/{job.id}/bundle.zip"


def default_filename(job: ExportJob) -> str:
    stamp = (job.created_at or datetime.now(UTC)).astimezone(UTC).strftime("%Y%m%d-%H%M")
    return f"sedasanj-{job.kind}-{stamp}-{job.id.hex[:8]}.zip"


def view(job: ExportJob) -> dict[str, Any]:
    now = datetime.now(UTC)
    can_download = (
        job.status == "succeeded"
        and job.object_key is not None
        and (job.expires_at is None or job.expires_at > now)
    )
    return {
        "id": job.id,
        "kind": job.kind,
        "format": job.format,
        "status": job.status,
        "progress_done": job.progress_done or 0,
        "progress_total": job.progress_total or 0,
        "item_count": job.item_count or 0,
        "size_bytes": job.size_bytes,
        "filename": job.filename,
        "error_code": job.error_code,
        "error_detail": job.error_detail,
        "issues": job.issues or {},
        "can_download": can_download,
        "can_cancel": job.status in ACTIVE,
        "can_retry": job.status in ("failed", "canceled", "expired"),
        "created_at": job.created_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "expires_at": job.expires_at,
    }


async def create(
    session: AsyncSession,
    principal: Principal,
    *,
    kind: str,
    filters: dict[str, Any],
    options: dict[str, Any],
    idempotency_key: str | None,
) -> ExportJob:
    settings = get_settings()
    if not settings.export_center_enabled:
        raise ApiError("export_unsupported_format", "بخش استخراج اطلاعات در این سامانه فعال نیست.")
    tenant_id = principal.tenant_id
    assert tenant_id is not None
    if idempotency_key:
        existing = await session.scalar(
            select(ExportJob).where(
                ExportJob.tenant_id == tenant_id,
                ExportJob.requested_by == principal.id,
                ExportJob.idempotency_key == idempotency_key,
            )
        )
        if existing is not None:
            return existing
    active = await session.scalar(
        select(func.count())
        .select_from(ExportJob)
        .where(ExportJob.tenant_id == tenant_id, ExportJob.status.in_(ACTIVE))
    )
    if (active or 0) >= settings.export_active_jobs_per_tenant:
        raise quota()
    since = datetime.now(UTC) - timedelta(days=1)
    daily = await session.scalar(
        select(func.count())
        .select_from(ExportJob)
        .where(
            ExportJob.tenant_id == tenant_id,
            ExportJob.requested_by == principal.id,
            ExportJob.created_at >= since,
        )
    )
    if (daily or 0) >= settings.export_daily_jobs_per_user:
        raise quota()
    job = ExportJob(
        tenant_id=tenant_id,
        requested_by=principal.id,
        kind=kind,
        format="zip",
        filters=filters,
        options={**options, "requester_role": principal.role, "requester_kind": principal.kind},
        idempotency_key=idempotency_key,
    )
    session.add(job)
    await session.flush()
    job.object_key = artifact_key(job)
    job.filename = default_filename(job)
    await stage_outbox(
        session,
        tenant_id=tenant_id,
        queue_name=queue.QUEUE_EXPORT,
        function_name=queue.JOB_EXPORT,
        payload={"tenant_id": str(tenant_id), "export_id": str(job.id)},
    )
    return job


async def claim(tenant_id: UUID, export_id: UUID) -> ExportJob | None:
    async with session_scope(tenant_id) as session:
        job = await session.scalar(
            select(ExportJob)
            .where(ExportJob.id == export_id, ExportJob.tenant_id == tenant_id)
            .with_for_update(skip_locked=True)
        )
        if job is None or job.status != "queued":
            return None
        now = datetime.now(UTC)
        job.status = "running"
        job.started_at = now
        job.heartbeat_at = now
        job.attempts += 1
        job.error_code = None
        job.error_detail = None
        return job


async def progress(tenant_id: UUID, export_id: UUID, done: int, total: int | None = None) -> None:
    values: dict[str, Any] = {
        "progress_done": done,
        "heartbeat_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }
    if total is not None:
        values["progress_total"] = total
    async with session_scope(tenant_id) as session:
        await session.execute(
            update(ExportJob)
            .where(ExportJob.id == export_id, ExportJob.tenant_id == tenant_id)
            .values(**values)
        )


async def cancel_requested(tenant_id: UUID, export_id: UUID) -> bool:
    async with session_scope(tenant_id) as session:
        value = await session.scalar(
            select(ExportJob.cancel_requested_at).where(
                ExportJob.id == export_id, ExportJob.tenant_id == tenant_id
            )
        )
        return value is not None


async def succeed(
    tenant_id: UUID,
    export_id: UUID,
    *,
    object_key: str,
    filename: str,
    size_bytes: int,
    item_count: int,
    issues: dict[str, Any],
) -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    async with session_scope(tenant_id) as session:
        job = await session.get(ExportJob, export_id, with_for_update=True)
        if job is None:
            return
        job.status = "succeeded"
        job.object_key = object_key
        job.filename = filename
        job.size_bytes = size_bytes
        job.item_count = item_count
        job.issues = issues
        job.progress_done = job.progress_total or 0
        job.error_code = None
        job.error_detail = None
        job.finished_at = now
        job.expires_at = now + timedelta(days=settings.export_artifact_ttl_days)


async def fail(tenant_id: UUID, export_id: UUID, error: ApiError) -> None:
    now = datetime.now(UTC)
    async with session_scope(tenant_id) as session:
        job = await session.get(ExportJob, export_id, with_for_update=True)
        if job is None or job.status not in ACTIVE:
            return
        job.error_code = error.code
        job.error_detail = error.message
        if error.retryable and job.attempts < MAX_ATTEMPTS:
            delay = RETRY_MINUTES[min(job.attempts, len(RETRY_MINUTES)) - 1]
            job.status = "queued"
            job.heartbeat_at = None
            await stage_outbox(
                session,
                tenant_id=tenant_id,
                queue_name=queue.QUEUE_EXPORT,
                function_name=queue.JOB_EXPORT,
                payload={"tenant_id": str(tenant_id), "export_id": str(export_id)},
                available_at=now + timedelta(minutes=delay),
            )
        else:
            job.status = "failed"
            job.finished_at = now


async def canceled(tenant_id: UUID, export_id: UUID) -> None:
    async with session_scope(tenant_id) as session:
        job = await session.get(ExportJob, export_id, with_for_update=True)
        if job is None or job.status not in ACTIVE:
            return
        job.status = "canceled"
        job.finished_at = datetime.now(UTC)


async def request_cancel(session: AsyncSession, job: ExportJob) -> None:
    if job.status == "queued":
        job.status = "canceled"
        job.finished_at = datetime.now(UTC)
        return
    if job.status != "running":
        raise ApiError("export_canceled", "این خروجی دیگر قابل لغو نیست.")
    job.cancel_requested_at = datetime.now(UTC)


async def retry(session: AsyncSession, job: ExportJob) -> ExportJob:
    if job.status not in ("failed", "canceled", "expired"):
        raise ApiError("export_not_ready", "فقط خروجی ناموفق یا لغوشده قابل تکرار است.")
    settings = get_settings()
    active = await session.scalar(
        select(func.count())
        .select_from(ExportJob)
        .where(ExportJob.tenant_id == job.tenant_id, ExportJob.status.in_(ACTIVE))
    )
    if (active or 0) >= settings.export_active_jobs_per_tenant:
        raise quota()
    job.status = "queued"
    job.attempts = 0
    job.progress_done = 0
    job.progress_total = 0
    job.item_count = 0
    job.size_bytes = None
    job.error_code = None
    job.error_detail = None
    job.issues = {}
    job.cancel_requested_at = None
    job.heartbeat_at = None
    job.started_at = None
    job.finished_at = None
    job.expires_at = None
    await stage_outbox(
        session,
        tenant_id=job.tenant_id,
        queue_name=queue.QUEUE_EXPORT,
        function_name=queue.JOB_EXPORT,
        payload={"tenant_id": str(job.tenant_id), "export_id": str(job.id)},
    )
    return job


async def delete(session: AsyncSession, job: ExportJob) -> None:
    if job.status in ACTIVE:
        raise ApiError("export_not_ready", "خروجی در حال اجراست؛ اول آن را لغو کنید.")
    if job.object_key:
        try:
            await get_storage().delete(job.object_key)
        except Exception:
            logger.warning("export artifact delete failed: %s", job.id)
    await session.delete(job)


async def reconcile_tenant(session: AsyncSession, tenant_id: UUID) -> int:
    """Requeue jobs whose worker died, or fail them after the last attempt."""
    now = datetime.now(UTC)
    requeued = 0
    rows = (
        await session.scalars(
            select(ExportJob)
            .where(
                ExportJob.tenant_id == tenant_id,
                ExportJob.status == "running",
                ExportJob.heartbeat_at < now - STALE_AFTER,
            )
            .order_by(ExportJob.heartbeat_at)
            .limit(20)
            .with_for_update(skip_locked=True)
        )
    ).all()
    for job in rows:
        if job.attempts >= MAX_ATTEMPTS:
            job.status = "failed"
            job.error_code = "export_storage_unavailable"
            job.error_detail = "آماده‌سازی خروجی چند بار نیمه‌کاره ماند؛ دوباره تلاش کنید."
            job.finished_at = now
            continue
        job.status = "queued"
        job.heartbeat_at = None
        await stage_outbox(
            session,
            tenant_id=tenant_id,
            queue_name=queue.QUEUE_EXPORT,
            function_name=queue.JOB_EXPORT,
            payload={"tenant_id": str(tenant_id), "export_id": str(job.id)},
        )
        requeued += 1
    return requeued


async def expire_for_tenant(session: AsyncSession, tenant_id: UUID, limit: int = 20) -> int:
    """Delete artifacts past their retention window and mark the rows expired."""
    now = datetime.now(UTC)
    storage = get_storage()
    expired_count = 0
    rows = (
        await session.scalars(
            select(ExportJob)
            .where(
                ExportJob.tenant_id == tenant_id,
                ExportJob.expires_at.is_not(None),
                ExportJob.expires_at <= now,
                ExportJob.status.in_(("succeeded", "failed", "canceled")),
            )
            .order_by(ExportJob.expires_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).all()
    for job in rows:
        if job.object_key:
            try:
                await storage.delete(job.object_key)
            except Exception:
                logger.warning("export artifact expiry failed: %s", job.id)
                continue
        job.status = "expired"
        job.object_key = None
        job.size_bytes = None
        expired_count += 1
    return expired_count
