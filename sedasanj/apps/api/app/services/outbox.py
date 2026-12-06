from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import TenantDatabaseUnavailable, session_scope
from app.logging import request_id_var
from app.metrics import (
    outbox_dispatch_seconds,
    outbox_oldest_seconds,
    outbox_pending,
    queue_blocked_total,
)
from app.models import JobOutbox, Tenant, TenantDatabaseRegistry
from app.services import queue

logger = logging.getLogger(__name__)


def payload_for_job(
    kind: str,
    call_id: UUID,
    *,
    analysis_run_id: UUID | None = None,
    event: str | None = None,
    recovery: bool = False,
    reanalysis: bool = False,
    previous_status: str | None = None,
    correction_run_id: UUID | None = None,
    asr_revision_id: UUID | None = None,
    retranscription: bool = False,
) -> tuple[str, str, dict[str, Any]]:
    if kind == "asr":
        return (
            queue.QUEUE_ASR,
            queue.JOB_ASR,
            {
                "call_id": str(call_id),
                "recovery": recovery,
                "asr_revision_id": str(asr_revision_id) if asr_revision_id else None,
                "retranscription": retranscription,
                "previous_status": previous_status,
            },
        )
    if kind == "emotion":
        if analysis_run_id is None:
            raise ValueError("emotion job requires analysis_run_id")
        return (
            queue.QUEUE_EMOTION,
            queue.JOB_EMOTION,
            {
                "call_id": str(call_id),
                "analysis_run_id": str(analysis_run_id),
                "recovery": recovery,
            },
        )
    if kind == "llm":
        return (
            queue.QUEUE_LLM,
            queue.JOB_LLM,
            {
                "call_id": str(call_id),
                "analysis_run_id": str(analysis_run_id) if analysis_run_id else None,
                "reanalysis": reanalysis,
                "previous_status": previous_status,
                "recovery": recovery,
            },
        )
    if kind == "correction":
        if correction_run_id is None:
            raise ValueError("correction job requires correction_run_id")
        return (
            queue.QUEUE_LLM,
            queue.JOB_CORRECTION,
            {
                "call_id": str(call_id),
                "correction_run_id": str(correction_run_id),
                "recovery": recovery,
            },
        )
    if kind == "notify":
        return (
            queue.QUEUE_NOTIFY,
            queue.JOB_NOTIFY,
            {
                "call_id": str(call_id),
                "event": event or "call.complete",
            },
        )
    raise ValueError(f"unsupported job kind: {kind}")


async def stage_job(
    session: AsyncSession,
    *,
    job_id: UUID,
    tenant_id: UUID,
    call_id: UUID,
    kind: str,
    analysis_run_id: UUID | None = None,
    event: str | None = None,
    recovery: bool = False,
    reanalysis: bool = False,
    previous_status: str | None = None,
    correction_run_id: UUID | None = None,
    asr_revision_id: UUID | None = None,
    retranscription: bool = False,
    defer_count: int = 0,
    available_at: datetime | None = None,
) -> UUID:
    queue_name, function_name, payload = payload_for_job(
        kind,
        call_id,
        analysis_run_id=analysis_run_id,
        event=event,
        recovery=recovery,
        reanalysis=reanalysis,
        previous_status=previous_status,
        correction_run_id=correction_run_id,
        asr_revision_id=asr_revision_id,
        retranscription=retranscription,
    )
    payload["tenant_id"] = str(tenant_id)
    payload["job_id"] = str(job_id)
    if defer_count:
        # Carried on the payload so the next attempt can back off further: each
        # deferral is a new outbox row, so the row's own `attempts` cannot count them.
        payload["defer_count"] = defer_count
    try:
        # Every worker log line and alert can then point back at the request that staged it.
        payload["request_id"] = str(UUID(request_id_var.get() or ""))
    except ValueError:
        payload["request_id"] = str(call_id)
    return await stage(
        session,
        tenant_id=tenant_id,
        job_id=job_id,
        queue_name=queue_name,
        function_name=function_name,
        payload=payload,
        available_at=available_at,
    )


def delivery_row_id(job_id: Any) -> UUID | None:
    """The outbox row an ARQ delivery was enqueued from (``outbox:<uuid>``), if any.

    ARQ merges its own job context into the worker's ``ctx``, so the executing delivery
    can compare itself with the newest row a job has without an extra lookup key.
    """
    prefix = "outbox:"
    if not isinstance(job_id, str) or not job_id.startswith(prefix):
        return None
    try:
        return UUID(job_id[len(prefix) :])
    except ValueError:
        return None


async def newest_delivery_id(session: AsyncSession, job_id: UUID) -> UUID | None:
    """The newest staged delivery of a job; every older row is history.

    Indexed by ``idx_job_outbox_job_recent`` (migration 0185). Before that index the
    reconciler's one lookup per stuck call scanned the whole table (3.5 M rows in
    production, 18–29 s per sweep).
    """
    return (
        await session.execute(
            select(JobOutbox.id)
            .where(JobOutbox.job_id == job_id)
            .order_by(JobOutbox.created_at.desc(), JobOutbox.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def stage_deferral(
    session: AsyncSession,
    *,
    job_id: UUID,
    delivery_id: UUID | None,
    tenant_id: UUID,
    call_id: UUID,
    kind: str,
    defer_count: int,
    available_at: datetime,
    **payload_kwargs: Any,
) -> UUID | None:
    """Stage the next deferral, unless this execution is a stale duplicate.

    Every refused ``analyze_call`` execution stages its own new delivery. That is one
    chain per waiting call — until duplicate deliveries exist, and then every duplicate
    refusal seeds a second, a third, ... chain sharing the same ``q:llm``. In production
    one call ran 82 executions in four minutes while the queue waited ~25 minutes, so the
    duplicates kept the queue saturated and the saturation kept producing duplicates.
    Only the newest delivery may continue the chain; the others have nothing left to do.
    """
    if delivery_id is not None:
        newest = await newest_delivery_id(session, job_id)
        if newest is not None and newest != delivery_id:
            return None
    return await stage_job(
        session,
        job_id=job_id,
        tenant_id=tenant_id,
        call_id=call_id,
        kind=kind,
        defer_count=defer_count,
        available_at=available_at,
        **payload_kwargs,
    )


async def stage(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    queue_name: str,
    function_name: str,
    payload: dict[str, Any],
    job_id: UUID | None = None,
    available_at: datetime | None = None,
) -> UUID:
    row = JobOutbox(
        tenant_id=tenant_id,
        job_id=job_id,
        queue_name=queue_name,
        function_name=function_name,
        payload=payload,
        available_at=available_at or datetime.now(UTC),
    )
    session.add(row)
    await session.flush()
    return row.id


async def _ready_tenant_ids(*, active_only: bool = True) -> list[UUID]:
    async with session_scope(None, staff=True) as session:
        statement = (
            select(TenantDatabaseRegistry.tenant_id)
            .join(Tenant, Tenant.id == TenantDatabaseRegistry.tenant_id)
            .where(TenantDatabaseRegistry.status == "ready")
        )
        if active_only:
            statement = statement.where(Tenant.status == "active")
        rows = await session.scalars(statement.order_by(TenantDatabaseRegistry.tenant_id))
        return list(rows)


async def dispatch_one(outbox_id: UUID, tenant_id: UUID | None = None) -> bool:
    candidates: list[UUID | None] = [tenant_id] if tenant_id is not None else [None]
    ready_ids: list[UUID] = []
    if tenant_id is None:
        ready_ids = await _ready_tenant_ids()
        candidates.extend(ready_ids)
    return await _dispatch_one(outbox_id, candidates, ready_ids)


async def _dispatch_one(
    outbox_id: UUID, candidates: list[UUID | None], ready_ids: list[UUID]
) -> bool:
    for candidate in candidates:
        async with session_scope(candidate, staff=candidate is None) as session:
            statement = (
                select(JobOutbox)
                .join(Tenant, Tenant.id == JobOutbox.tenant_id)
                .where(
                    JobOutbox.id == outbox_id,
                    Tenant.status == "active",
                )
                # `OF job_outbox` is what makes `SKIP LOCKED` mean "this delivery is
                # already claimed": without it Postgres locks the joined tenant row
                # too, and every delivery for that tenant that lands while
                # `concurrency_slot_free` holds the tenant row is silently skipped
                # (observed: the same row returning False, then True, one second
                # later). The tenant check above still filters; it just must not
                # take the lock.
                .with_for_update(skip_locked=True, of=JobOutbox)
            )
            if candidate is None and ready_ids:
                statement = statement.where(JobOutbox.tenant_id.not_in(ready_ids))
            row = (await session.execute(statement)).scalar_one_or_none()
            if row is None:
                continue
            if row.dispatched_at is not None:
                return False
            now = datetime.now(UTC)
            # A future `available_at` is a schedule, not a refusal. Handing the row to
            # ARQ with its remaining delay keeps every retry and every "try again in
            # 5s" deferral on its own timer; before this, such a row could only be
            # delivered by `dispatch_tick`, so one slow dispatcher froze them all for
            # as long as its queue was behind (observed: `delayed=86399s`).
            defer_seconds = max((row.available_at - now).total_seconds(), 0.0)
            try:
                await queue.enqueue_raw(
                    row.queue_name,
                    row.function_name,
                    dict(row.payload),
                    defer_seconds=defer_seconds,
                    job_id=f"outbox:{row.id}",
                )
            except Exception as exc:
                queue_blocked_total.labels(queue=row.queue_name).inc()
                row.attempts += 1
                row.last_error = repr(exc)[:2000]
                logger.exception(
                    "outbox dispatch failed", extra={"extra_fields": {"id": str(row.id)}}
                )
                return False
            row.dispatched_at = datetime.now(UTC)
            row.attempts += 1
            row.last_error = None
            outbox_dispatch_seconds.observe(
                max((row.dispatched_at - row.created_at).total_seconds(), 0.0)
            )
            return True
    return False


async def dispatch_pending(*, limit: int = 100, tenant_offset: int = 0) -> int:
    now = datetime.now(UTC)
    ready_ids = await _ready_tenant_ids()
    candidates: list[UUID | None] = [None, *ready_ids]
    offset = tenant_offset % len(candidates)
    candidates = candidates[offset:] + candidates[:offset]
    claimed: list[tuple[UUID, UUID | None]] = []
    for tenant_id in candidates:
        if len(claimed) >= limit:
            break
        try:
            async with (
                asyncio.timeout(3),
                session_scope(tenant_id, staff=tenant_id is None) as session,
            ):
                statement = (
                    select(JobOutbox.id)
                    .join(Tenant, Tenant.id == JobOutbox.tenant_id)
                    .where(
                        JobOutbox.dispatched_at.is_(None),
                        JobOutbox.available_at <= now,
                        Tenant.status == "active",
                    )
                    .order_by(JobOutbox.available_at, JobOutbox.created_at, JobOutbox.id)
                    .limit(limit - len(claimed))
                )
                if tenant_id is not None:
                    statement = statement.where(JobOutbox.tenant_id == tenant_id)
                elif ready_ids:
                    statement = statement.where(JobOutbox.tenant_id.not_in(ready_ids))
                ids = (await session.scalars(statement)).all()
        except Exception:
            logger.exception("outbox scan failed", extra={"tenant_id": str(tenant_id)})
            continue
        claimed.extend((outbox_id, tenant_id) for outbox_id in ids)
    delivered = 0
    for outbox_id, target_tenant_id in claimed:
        try:
            async with asyncio.timeout(3):
                delivered += int(await _dispatch_one(outbox_id, [target_tenant_id], ready_ids))
        except Exception:
            logger.exception("outbox delivery failed", extra={"tenant_id": str(target_tenant_id)})
    return delivered


async def delivery_pending(row: JobOutbox) -> bool | None:
    backend = queue.get_queue()
    if not isinstance(backend, queue.RedisQueue):
        return None
    try:
        async with asyncio.timeout(1):
            return await backend.delivery_pending(row.queue_name, f"outbox:{row.id}")
    except Exception:
        # An unavailable broker cannot prove that the current delivery vanished.
        return True


async def refresh_outbox_gauges() -> None:
    """Sample the two outbox gauges with aggregate reads, never by loading rows.

    `dispatch_pending` used to select the `created_at` of every undispatched row —
    across the control database and every tenant database — on each one-second
    tick, only to compute these gauges. At ~240k rows that made a tick O(backlog):
    the slower the dispatcher got, the more it had to scan. `count`/`min` uses the
    pending index instead, and the 15-second metrics tick is the right owner of a
    dashboard sample, not the delivery loop.
    """
    now = datetime.now(UTC)
    ready_ids = await _ready_tenant_ids()
    total = 0
    oldest: datetime | None = None
    skipped: list[str] = []

    async with session_scope(None, staff=True) as session:
        statement = select(func.count(JobOutbox.id), func.min(JobOutbox.created_at)).where(
            JobOutbox.dispatched_at.is_(None),
            JobOutbox.available_at <= now,
            JobOutbox.tenant_id.in_(select(Tenant.id).where(Tenant.status == "active")),
        )
        if ready_ids:
            statement = statement.where(JobOutbox.tenant_id.not_in(ready_ids))
        count, first_created = (await session.execute(statement)).one()
        total += int(count or 0)
        if first_created is not None and (oldest is None or first_created < oldest):
            oldest = first_created

    for tenant_id in ready_ids:
        try:
            async with session_scope(tenant_id) as session:
                count, first_created = (
                    await session.execute(
                        select(func.count(JobOutbox.id), func.min(JobOutbox.created_at)).where(
                            JobOutbox.dispatched_at.is_(None),
                            JobOutbox.available_at <= now,
                        )
                    )
                ).one()
        except TenantDatabaseUnavailable as exc:
            # One tenant between migrations must not blank a fleet-wide gauge.
            skipped.append(f"{tenant_id}={exc.reason}")
            continue
        except Exception:  # noqa: BLE001 - a gauge is never worth failing a job over
            logger.exception(
                "outbox gauge read failed",
                extra={"extra_fields": {"tenant_id": str(tenant_id)}},
            )
            continue
        total += int(count or 0)
        if first_created is not None and (oldest is None or first_created < oldest):
            oldest = first_created

    if skipped:
        logger.warning(
            "outbox gauge skipped tenants whose database is not available",
            extra={"extra_fields": {"tenants": ",".join(skipped)}},
        )
    outbox_pending.set(total)
    outbox_oldest_seconds.set(
        max((datetime.now(UTC) - oldest).total_seconds(), 0.0) if oldest else 0.0
    )


async def purge_dispatched(*, retention_days: int = 7) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=retention_days)
    ready_ids = await _ready_tenant_ids(active_only=False)
    removed = 0
    async with session_scope(None, staff=True) as session:
        statement = select(JobOutbox.id).where(
            JobOutbox.dispatched_at.is_not(None),
            JobOutbox.dispatched_at < cutoff,
        )
        if ready_ids:
            statement = statement.where(JobOutbox.tenant_id.not_in(ready_ids))
        ids = list((await session.execute(statement)).scalars())
        if ids:
            await session.execute(delete(JobOutbox).where(JobOutbox.id.in_(ids)))
            removed += len(ids)
    for tenant_id in ready_ids:
        async with session_scope(tenant_id) as session:
            ids = list(
                (
                    await session.execute(
                        select(JobOutbox.id).where(
                            JobOutbox.dispatched_at.is_not(None),
                            JobOutbox.dispatched_at < cutoff,
                        )
                    )
                ).scalars()
            )
            if ids:
                await session.execute(delete(JobOutbox).where(JobOutbox.id.in_(ids)))
                removed += len(ids)
    return removed
