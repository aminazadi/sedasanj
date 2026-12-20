from __future__ import annotations

import logging
import random
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import session_scope
from app.metrics import dead_letter_total, job_wait_seconds
from app.models import Call, Job, Tenant
from app.services import billing, outbox, processing_events, progress

logger = logging.getLogger(__name__)

# §5 retry policy: (max attempts, base backoff seconds, factor)
RETRY_POLICY: dict[str, tuple[int, int, int]] = {
    "asr": (5, 5, 2),
    "emotion": (3, 10, 2),
    "correction": (3, 10, 2),
    "llm": (4, 10, 2),
    "notify": (8, 15, 2),
}


# A provider that is down or shedding load says nothing about this call: park the job (retry
# later without using an attempt) until it has waited this long, then fall back to the policy.
PARKABLE_ERROR_SUFFIXES: tuple[str, ...] = ("_provider_unreachable", "_provider_rate")
PARK_MAX_AGE = timedelta(hours=24)
PARK_DELAY_SECONDS = 60


def is_parkable(error_code: str, job_age: timedelta | None) -> bool:
    return (
        error_code.endswith(PARKABLE_ERROR_SUFFIXES)
        and job_age is not None
        and job_age < PARK_MAX_AGE
    )


# §11 reanalysis may start from any settled state; the call returns to it afterwards.
REANALYSIS_STATES: tuple[str, ...] = (
    "transcribed",
    "analyzed",
    "analyzing",
    "billed",
    "notified",
    "complete",
    "failed_terminal",
)


# Spread applied to every scheduled delay; a wait can reach at most this multiple.
BACKOFF_JITTER = (0.8, 1.2)


def backoff_for(kind: str, attempt: int) -> timedelta:
    """Exponential backoff with ±20 % jitter.

    Without jitter every job parked by the same provider outage wakes on the
    same second, so the recovering provider gets the whole backlog as one wave.
    """
    _, base, factor = RETRY_POLICY[kind]
    delay = base * (factor**attempt)
    return timedelta(seconds=delay * random.uniform(*BACKOFF_JITTER))


def longest_policy_wait() -> timedelta:
    """The furthest any policy can schedule a retry out, jitter included.

    Derived, never guessed: the reconciler treats a wait longer than this as a
    schedule no code writes. A hand-picked ceiling that a policy later outgrows
    re-arms every healthy retry of that kind on each sweep.
    """
    longest = timedelta(seconds=PARK_DELAY_SECONDS)
    for attempts, base, factor in RETRY_POLICY.values():
        furthest = base * factor ** (attempts - 1) * BACKOFF_JITTER[-1]
        longest = max(longest, timedelta(seconds=furthest))
    return longest


async def claim_call(
    session: AsyncSession,
    call_id: UUID,
    *,
    tenant_id: UUID,
    expected: str | tuple[str, ...],
    next_status: str,
) -> Call | None:
    """Conditional status UPDATE. Zero rows means another worker owns the job (§6)."""
    expected_tuple = (expected,) if isinstance(expected, str) else expected
    result = await session.execute(
        update(Call)
        .where(
            Call.id == call_id,
            Call.tenant_id == tenant_id,
            Call.status.in_(expected_tuple),
        )
        .values(
            status=next_status,
            error_code=None,
            updated_at=datetime.now(UTC),
            **progress.values_for_status(next_status),
        )
        .returning(Call.id)
    )
    if result.scalar_one_or_none() is None:
        return None
    return (
        await session.execute(select(Call).where(Call.id == call_id, Call.tenant_id == tenant_id))
    ).scalar_one_or_none()


async def lock_job_for_claim(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    call_id: UUID,
    kind: str,
    expected: tuple[str, ...],
) -> Job | None:
    """Lock the newest job and return it only while its state is claimable.

    The call row alone cannot distinguish a legitimate reanalysis queued by the
    API from a duplicate delivery: both observe ``call.status == analyzing``.
    Serializing on the job row gives one worker ownership before it is allowed
    to accept that in-progress call state. Recovery may explicitly include
    ``running`` after the stale-worker cutoff; normal deliveries must not.
    """
    job = (
        await session.execute(
            select(Job)
            .where(Job.tenant_id == tenant_id, Job.call_id == call_id, Job.kind == kind)
            .order_by(Job.created_at.desc(), Job.id.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if job is None or job.status not in expected:
        return None
    return job


async def mark_job(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    call_id: UUID,
    kind: str,
    status: str,
    attempt: int | None = None,
    error_code: str | None = None,
    error_detail: str | None = None,
    run_after: datetime | None = None,
) -> Job | None:
    job = (
        await session.execute(
            select(Job)
            .where(Job.tenant_id == tenant_id, Job.call_id == call_id, Job.kind == kind)
            .order_by(Job.created_at.desc(), Job.id.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if job is None:
        # A worker that outlives `DELETE /calls/{id}` must not resurrect a job row:
        # the foreign key would abort the whole transaction. Nothing left to record.
        exists = await session.scalar(
            select(Call.id).where(Call.id == call_id, Call.tenant_id == tenant_id)
        )
        if exists is None:
            logger.warning(
                "job target call no longer exists",
                extra={
                    "extra_fields": {
                        "call_id": str(call_id),
                        "kind": kind,
                        "status": status,
                    }
                },
            )
            return None
        job = Job(tenant_id=tenant_id, call_id=call_id, kind=kind, status=status, attempt=0)
        session.add(job)
        await session.flush()
    was_queued = job.status == "queued"
    job.status = status
    if attempt is not None:
        job.attempt = attempt
    job.error_code = error_code
    job.error_detail = (error_detail or "")[:2000] or None
    if run_after is not None:
        job.run_after = run_after
    if status == "queued":
        # Re-dispatching an already queued job must not make it look newly queued:
        # age drives the reconciler, the admission order and the backlog metrics.
        if not was_queued:
            job.queued_at = datetime.now(UTC)
        job.started_at = None
        job.provider_submitted_at = None
        job.completed_at = None
    if status == "running":
        now = datetime.now(UTC)
        job.locked_at = now
        job.started_at = now
        job_wait_seconds.labels(kind=kind).observe(max((now - job.run_after).total_seconds(), 0.0))
    if status in {"succeeded", "failed_terminal"}:
        job.completed_at = datetime.now(UTC)
    level = (
        "success"
        if status == "succeeded"
        else "error"
        if status == "failed_terminal"
        else "warning"
        if status == "failed_retryable"
        else "info"
    )
    step_labels = {
        "asr": "تبدیل گفتار",
        "emotion": "تحلیل لحن صدا",
        "correction": "تصحیح هوشمند متن",
        "llm": "تحلیل هوشمند",
        "notify": "اطلاع‌رسانی",
    }
    step_label = step_labels[kind]
    status_messages = {
        "queued": f"{step_label} در صف پردازش قرار گرفت",
        "running": f"{step_label} در حال انجام است",
        "succeeded": f"{step_label} با موفقیت انجام شد",
        "failed_retryable": f"{step_label} خطا داد و برای تلاش مجدد زمان‌بندی شد",
        "failed_terminal": f"{step_label} به‌دلیل خطا متوقف شد",
    }
    await processing_events.record(
        session,
        tenant_id=tenant_id,
        call_id=call_id,
        kind=kind,
        level=level,
        status=status,
        message=status_messages.get(status, status),
        error_code=error_code,
        error_detail=error_detail,
        step_key=f"{job.id}:{status}:{job.attempt}",
    )
    await session.flush()
    return job


async def handle_failure(
    *,
    tenant_id: UUID,
    call_id: UUID,
    kind: str,
    error_code: str,
    error_detail: str,
    analysis_run_id: UUID | None = None,
    correction_run_id: UUID | None = None,
    reanalysis: bool = False,
    previous_status: str | None = None,
    event: str | None = None,
    retryable: bool | None = None,
    max_attempts_override: int | None = None,
    asr_revision_id: UUID | None = None,
    retranscription: bool = False,
    expected_job_id: UUID | None = None,
) -> bool:
    """§6 step 3: back off and requeue, or go terminal and release the hold.

    This function is the only place that reschedules work, so callers must not enqueue again.
    Notification failures and reanalysis never move the call itself: the analysis is already
    paid for and stored, so only the job row is marked and eventually dead-lettered.

    Returns True when the job was rescheduled.
    """
    configured_max_attempts, _, _ = RETRY_POLICY[kind]
    max_attempts = max_attempts_override or configured_max_attempts
    touches_call = kind in {"asr", "correction", "llm"} and not reanalysis
    outbox_id: UUID | None = None
    async with session_scope(tenant_id) as session:
        job = (
            await session.execute(
                select(Job)
                .where(
                    Job.tenant_id == tenant_id,
                    Job.call_id == call_id,
                    Job.kind == kind,
                )
                .order_by(Job.created_at.desc(), Job.id.desc())
                .limit(1)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if expected_job_id is not None and (job is None or job.id != expected_job_id):
            return False
        parked = retryable is not False and is_parkable(
            error_code,
            datetime.now(UTC) - job.created_at
            if job is not None and job.created_at is not None
            else None,
        )
        attempt = (job.attempt if job else 0) + (0 if parked else 1)
        retry = parked or (
            attempt < max_attempts
            if retryable is None
            else (bool(retryable) and attempt < max_attempts)
        )
        delay = timedelta(seconds=PARK_DELAY_SECONDS) if parked else backoff_for(kind, attempt)
        if parked:
            logger.warning(
                "provider unavailable; job parked without using an attempt",
                extra={
                    "extra_fields": {"kind": kind, "error_code": error_code, "attempt": attempt}
                },
            )
        job = await mark_job(
            session,
            tenant_id=tenant_id,
            call_id=call_id,
            kind=kind,
            status="failed_retryable" if retry else "failed_terminal",
            attempt=attempt,
            error_code=error_code,
            error_detail=error_detail,
            run_after=datetime.now(UTC) + delay,
        )
        if job is None:
            # The call was deleted while this job was in flight; nothing to retry.
            return False
        if not retry:
            dead_letter_total.labels(kind=kind).inc()
        # A recording with no speech is not an error the tenant can act on: the call
        # ends in its own terminal state instead of `failed_terminal`, so operators
        # and managers do not see it as a broken call. The job itself still fails.
        no_speech = not retry and kind == "asr" and error_code == "asr_no_speech"
        if touches_call:
            next_status = (
                "no_speech" if no_speech else "failed_retryable" if retry else "failed_terminal"
            )
            await session.execute(
                update(Call)
                .where(Call.id == call_id, Call.tenant_id == tenant_id)
                .values(
                    status=next_status,
                    error_code=error_code,
                    updated_at=datetime.now(UTC),
                    **progress.values_for_status(next_status),
                )
            )
        elif kind == "notify" and not retry and event == "call.complete":
            # The analysis is finished and billed; a webhook nobody will ever accept is
            # best-effort. Leaving the call in `billed` made it look stuck until the
            # watchdog stopped it 72 h later, and re-running notify never helps.
            await session.execute(
                update(Call)
                .where(
                    Call.id == call_id,
                    Call.tenant_id == tenant_id,
                    Call.status.in_(("billed", "notified")),
                )
                .values(
                    status="complete",
                    error_code=None,
                    updated_at=datetime.now(UTC),
                    **progress.values_for_status("complete"),
                )
            )
        elif kind == "emotion" and retry:
            await session.execute(
                update(Call)
                .where(Call.id == call_id, Call.tenant_id == tenant_id)
                .values(
                    status="emotion_queued",
                    error_code=None,
                    updated_at=datetime.now(UTC),
                    **progress.values_for_status("emotion_queued"),
                )
            )
        if not retry and kind in ("asr", "correction", "llm") and not reanalysis:
            await billing.release(session, tenant_id=tenant_id, call_id=call_id)
        if retry and job is not None:
            outbox_id = await outbox.stage_job(
                session,
                job_id=job.id,
                tenant_id=tenant_id,
                call_id=call_id,
                kind=kind,
                analysis_run_id=analysis_run_id,
                correction_run_id=correction_run_id,
                reanalysis=reanalysis,
                previous_status=previous_status,
                asr_revision_id=asr_revision_id,
                retranscription=retranscription,
                event=event,
                available_at=datetime.now(UTC) + delay,
            )
        elif touches_call and not no_speech:
            outbox_id = await outbox.stage(
                session,
                tenant_id=tenant_id,
                queue_name="q:notify",
                function_name="deliver_event",
                payload={
                    "tenant_id": str(tenant_id),
                    "call_id": str(call_id),
                    "event": "call.failed",
                },
            )

    if outbox_id is not None:
        try:
            await outbox.dispatch_one(outbox_id, tenant_id)
        except Exception:
            logger.exception(
                "immediate retry dispatch failed; durable dispatcher will retry",
                extra={"extra_fields": {"call_id": str(call_id), "kind": kind}},
            )
    logger.warning(
        "job failed",
        extra={
            "extra_fields": {
                "kind": kind,
                "call_id": str(call_id),
                "error_code": error_code,
                "retry": retry,
            }
        },
    )
    return retry


async def handle_cancellation(
    *,
    tenant_id: UUID,
    call_id: UUID,
    kind: str,
    analysis_run_id: UUID | None = None,
    correction_run_id: UUID | None = None,
    reanalysis: bool = False,
    previous_status: str | None = None,
    asr_revision_id: UUID | None = None,
    retranscription: bool = False,
) -> None:
    """Record an ARQ cancellation, which bypasses ``except Exception``.

    ``asyncio.CancelledError`` derives from ``BaseException``: without this a worker
    stopped by its timeout or a deploy leaves the ``Job`` row ``running`` and, under
    the global analysis limit, that leaked row freezes every other call.
    """
    try:
        await handle_failure(
            tenant_id=tenant_id,
            call_id=call_id,
            kind=kind,
            error_code="job_cancelled",
            error_detail="worker stopped before the step finished; retried automatically",
            analysis_run_id=analysis_run_id,
            correction_run_id=correction_run_id,
            reanalysis=reanalysis,
            previous_status=previous_status,
            asr_revision_id=asr_revision_id,
            retranscription=retranscription,
            retryable=True,
        )
    except Exception:  # noqa: BLE001 - shutdown best effort must not mask the cancellation
        logger.exception(
            "failed to record job cancellation",
            extra={"extra_fields": {"call_id": str(call_id), "kind": kind}},
        )


async def concurrency_slot_free(
    session: AsyncSession,
    tenant_id: UUID,
    limit: int,
    *,
    kind: str,
    exclude_job_id: UUID | None = None,
) -> bool:
    """Serialize capacity claims per tenant while keeping ASR and LLM quotas separate."""
    await session.execute(select(Tenant.id).where(Tenant.id == tenant_id).with_for_update())
    statement = select(func.count(Job.id)).where(
        Job.tenant_id == tenant_id, Job.status == "running", Job.kind == kind
    )
    if exclude_job_id is not None:
        statement = statement.where(Job.id != exclude_job_id)
    running = (await session.execute(statement)).scalar_one()
    return int(running) < limit


# A queued LLM job can only be claimed while its call is in one of these states.
# Anything else (complete, billed, correcting, canceled, deleted) means the row is
# orphaned: it can never be claimed, so it must never block admission either.
LLM_CLAIMABLE_CALL_STATES: tuple[str, ...] = ("transcribed", "analyzing", "failed_retryable")


async def global_analysis_slot_free(
    session: AsyncSession,
    *,
    job_id: UUID,
    limit: int,
) -> bool:
    """Reserve a slot for one whole call analysis, from claim through terminal completion.

    The LLM job occupies a slot until finalization. The advisory lock serializes
    admission across workers sharing this database. Redis orders deliveries;
    a missing or delayed delivery cannot keep a free slot reserved.
    """
    await session.execute(text("SELECT pg_advisory_xact_lock(918273645)"))
    # Only a running job whose call is still in progress holds a slot: a leaked row on
    # a finished call or on a suspended tenant must not starve every other analysis.
    running = (
        await session.execute(
            select(func.count(Job.id))
            .join(Call, (Call.id == Job.call_id) & (Call.tenant_id == Job.tenant_id))
            .join(Tenant, Tenant.id == Job.tenant_id)
            .where(
                Job.id != job_id,
                Job.kind == "llm",
                Job.status == "running",
                Call.status == "analyzing",
                Tenant.status == "active",
            )
        )
    ).scalar_one()
    if int(running) >= limit:
        return False
    ready = (
        await session.execute(
            select(Job.id)
            .join(Call, (Call.id == Job.call_id) & (Call.tenant_id == Job.tenant_id))
            .join(Tenant, Tenant.id == Job.tenant_id)
            .where(
                Job.id == job_id,
                Job.kind == "llm",
                Job.status.in_(("queued", "failed_retryable", "running")),
                Job.run_after <= func.now(),
                Call.status.in_(LLM_CLAIMABLE_CALL_STATES),
                Tenant.status == "active",
            )
        )
    ).scalar_one_or_none()
    return ready == job_id


async def close_unclaimable_job(
    session: AsyncSession,
    job: Job,
    *,
    error_code: str = "job_call_state_mismatch",
    statuses: tuple[str, ...] = ("queued",),
) -> bool:
    """Close a waiting job that can never run again.

    Defaults to ``queued`` rows: a ``running`` row may still be finalized by the
    worker that owns it, and the reconciler's stale-running cutoff owns that case.
    The reconciler also passes ``failed_retryable`` for a retry whose call moved on.
    """
    if job.status not in statuses:
        return False
    job.status = "failed_terminal"
    job.error_code = error_code
    job.error_detail = "call state no longer accepts this job"
    job.completed_at = datetime.now(UTC)
    await processing_events.record(
        session,
        tenant_id=job.tenant_id,
        call_id=job.call_id,
        kind=job.kind,
        level="warning",
        status="failed_terminal",
        message="کار در صف ماند چون وضعیت تماس دیگر آن را نمی‌پذیرد؛ بسته شد",
        error_code=error_code,
        step_key=f"{job.id}:closed:{error_code}",
    )
    return True


async def close_queued_duplicates(
    session: AsyncSession, *, tenant_id: UUID, call_id: UUID, kind: str
) -> int:
    """Close every queued row except the newest, even when the newest is not claimable.

    A duplicate can be the globally oldest queued LLM job while the call's real job is
    already running; the delivery for the duplicate then locks the running row, fails
    the expected-state check and returns before it could supersede anything.
    """
    rows = (
        (
            await session.execute(
                select(Job)
                .where(
                    Job.tenant_id == tenant_id,
                    Job.call_id == call_id,
                    Job.kind == kind,
                )
                .order_by(Job.created_at.desc(), Job.id.desc())
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    if len(rows) < 2:
        return 0
    closed = 0
    for duplicate in rows[1:]:
        if duplicate.status == "queued":
            await close_unclaimable_job(session, duplicate, error_code="job_superseded")
            closed += 1
    return closed


async def supersede_older_queued_jobs(session: AsyncSession, *, keep: Job) -> int:
    """Close duplicate queued rows of the same call/kind, keeping the newest one.

    Duplicates came from correction completion and manual re-analysis racing each
    other. With the oldest-job admission rule a duplicate could defer the real job
    forever, so the worker closes them the moment it owns the newest row.
    """
    duplicates = (
        (
            await session.execute(
                select(Job)
                .where(
                    Job.tenant_id == keep.tenant_id,
                    Job.call_id == keep.call_id,
                    Job.kind == keep.kind,
                    Job.status == "queued",
                    Job.id != keep.id,
                )
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    for duplicate in duplicates:
        await close_unclaimable_job(session, duplicate, error_code="job_superseded")
    return len(duplicates)
