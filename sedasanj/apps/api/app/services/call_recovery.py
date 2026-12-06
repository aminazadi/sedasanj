"""Re-drive calls whose pipeline ended in ``failed_terminal``.

A terminal call used to stay terminal until an operator found it and pressed
«تحلیل مجدد» or «پردازش مجدد صوت». The reconciler only watches non-terminal calls, so
a call that failed once was omitted from every sweep. Two cases are recoverable
without asking anyone:

* the analysis already succeeded and only the call row was left behind (the watchdog
  stopped it, or notify never settled it) — repair the status, never charge again;
* the call has a transcript but the analysis failed — run a fresh analysis
  (``reanalysis=True``), which never re-bills the call.

A call with no transcript needs a new ASR pass and a fresh credit hold; that stays a
manual action, but the sweep says so in the call timeline instead of leaving the call
silently abandoned. Recovery is capped and backed off so a persistent provider outage
cannot spend AI budget forever.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import AnalysisRun, Call, Job, Transcript, TranscriptRevision
from app.services import (
    analysis_runs,
    audit,
    call_retranscription,
    outbox,
    processing_events,
    progress,
    token_quota,
)
from app.services.platform import effective_models
from app.services.transcript_corrections import ACTIVE_STATUSES

logger = logging.getLogger(__name__)

# Recovery attempts and the wait before each one. The first retry is soon enough to
# rescue a transient provider cut; the second leaves room for a provider outage.
RECOVERY_DELAYS = (timedelta(minutes=15), timedelta(hours=6))
# The cron runs every 30 s, so this drains a 100-call backlog in ~25 minutes without
# putting a hundred re-analyses ahead of fresh calls in the LLM queue.
RECOVERY_BATCH = 2


def analysis_is_active(job: Job, now: datetime) -> bool:
    """Whether an LLM row can still run, so a re-analysis would duplicate it.

    ``running`` always counts. ``queued``/``failed_retryable`` only count once their
    ``run_after`` has passed: before that the row is waiting out a backoff or a provider
    parking delay, and a re-analysis is exactly the answer a user wants in that window.
    """
    if job.status == "running":
        return True
    if job.status not in {"queued", "failed_retryable"}:
        return False
    return job.run_after is None or job.run_after <= now


async def queue_reanalysis(
    session: AsyncSession,
    *,
    call: Call,
    previous_status: str,
    note: str,
) -> tuple[AnalysisRun, Job, UUID]:
    """Stage a fresh analysis run for a call that already has a transcript.

    The run is marked ``_reanalysis`` so the worker restores a finished state and
    never settles billing again. Any waiting or ready LLM row this request replaces is
    closed first: the partial unique index allows one active job per call and kind.

    The caller holds the call row lock and owns audit/dispatch; this helper only mutates
    state so the manual endpoint and the automatic sweep behave identically.
    """
    tenant_id = call.tenant_id
    now = datetime.now(UTC)
    candidates = (
        (
            await session.execute(
                select(Job)
                .where(
                    Job.call_id == call.id,
                    Job.tenant_id == tenant_id,
                    Job.kind == "llm",
                    Job.status.in_(("queued", "running", "failed_retryable")),
                )
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    if any(analysis_is_active(row, now) for row in candidates):
        raise ApiError(
            "conflict_idempotency",
            "تحلیل این تماس همین حالا در صف است یا در حال اجراست؛ تا تمام شدن آن صبر کنید.",
        )
    for row in candidates:
        if row.status in {"queued", "failed_retryable"}:
            row.status = "failed_terminal"
            row.error_code = "job_superseded"
            row.error_detail = "superseded by a re-analysis"
            row.completed_at = now

    await call_retranscription.ensure_no_active(session, call)
    call.status = "analyzing"
    call.error_code = None
    analyzing = progress.values_for_status("analyzing")
    call.progress_pct = int(analyzing["progress_pct"])
    call.progress_detail = note
    call.updated_at = now

    models = await effective_models(session)
    run = await analysis_runs.create(
        session,
        tenant_id=tenant_id,
        call_id=call.id,
        status="queued",
        result={"_reanalysis": True, "_previous_status": previous_status},
    )
    session.add(run)
    job = Job(
        tenant_id=tenant_id,
        call_id=call.id,
        kind="llm",
        status="queued",
        attempt=0,
        ai_provider=models["analysis_provider"],
    )
    session.add(job)
    await session.flush()
    await processing_events.record(
        session,
        tenant_id=tenant_id,
        call_id=call.id,
        kind="llm",
        status="queued",
        progress_pct=int(analyzing["progress_pct"]),
        message=note,
        step_key=f"{job.id}:queued:0",
    )
    outbox_id = await outbox.stage_job(
        session,
        job_id=job.id,
        tenant_id=tenant_id,
        call_id=call.id,
        kind="llm",
        analysis_run_id=run.id,
        reanalysis=True,
        previous_status=previous_status,
    )
    return run, job, outbox_id


async def _correction_is_active(session: AsyncSession, call: Call) -> bool:
    active = await session.scalar(
        select(TranscriptRevision.id)
        .where(
            TranscriptRevision.call_id == call.id,
            TranscriptRevision.tenant_id == call.tenant_id,
            TranscriptRevision.status.in_(ACTIVE_STATUSES),
        )
        .limit(1)
    )
    return active is not None


def _repair_completed_call(call: Call, *, now: datetime) -> None:
    call.status = "complete"
    call.error_code = None
    values = progress.values_for_status("complete")
    call.progress_pct = int(values["progress_pct"])
    call.progress_detail = "نتیجهٔ پردازش موجود بود؛ وضعیت تماس ترمیم شد."
    call.updated_at = now


async def _recover_one(
    session: AsyncSession,
    *,
    call: Call,
    now: datetime,
) -> tuple[UUID | None, str]:
    """Recover one terminal call; returns the staged outbox id, if any.

    Outcomes: ``repaired`` (status fixed, nothing queued), ``reanalysing`` (outbox row
    staged), ``correction_active`` (wait for the correction stage), ``no_transcript``
    (manual ASR retry is the only way forward).
    """
    tenant_id = call.tenant_id
    transcript = await session.scalar(
        select(Transcript.call_id).where(
            Transcript.call_id == call.id,
            Transcript.tenant_id == tenant_id,
        )
    )
    if transcript is None:
        await processing_events.record(
            session,
            tenant_id=tenant_id,
            call_id=call.id,
            kind="pipeline",
            level="warning",
            status="failed_terminal",
            message=(
                "برای این تماس متنی ساخته نشده است؛ پردازش مجدد خودکار ممکن نیست. "
                "از «پردازش مجدد صوت» استفاده کنید."
            ),
            step_key=f"recovery:{call.id}:no-transcript",
        )
        return None, "no_transcript"
    latest_run = await session.scalar(
        select(AnalysisRun)
        .where(AnalysisRun.call_id == call.id, AnalysisRun.tenant_id == tenant_id)
        .order_by(AnalysisRun.created_at.desc(), AnalysisRun.id.desc())
        .limit(1)
    )
    if (latest_run is not None and latest_run.status == "succeeded") or (
        call.billed_seconds is not None
    ):
        _repair_completed_call(call, now=now)
        await processing_events.record(
            session,
            tenant_id=tenant_id,
            call_id=call.id,
            kind="pipeline",
            status="succeeded",
            progress_pct=100,
            message="نتیجهٔ پردازش موجود بود؛ وضعیت تماس به «تکمیل‌شده» ترمیم شد.",
            step_key=f"recovery:{call.id}:repaired",
        )
        await audit.record(
            session,
            actor_type="system",
            tenant_id=tenant_id,
            action="call.recovery",
            payload={"call_id": str(call.id), "outcome": "repaired"},
        )
        return None, "repaired"
    if await _correction_is_active(session, call):
        # The correction stage is still owned by the reconciler; do not race it.
        return None, "correction_active"
    _run, _job, outbox_id = await queue_reanalysis(
        session,
        call=call,
        previous_status="failed_terminal",
        note="پردازش مجدد خودکار این تماس در صف قرار گرفت.",
    )
    await audit.record(
        session,
        actor_type="system",
        tenant_id=tenant_id,
        action="call.recovery",
        payload={"call_id": str(call.id), "outcome": "reanalysing"},
    )
    return outbox_id, "reanalysing"


async def recover_terminal_calls(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    now: datetime,
    limit: int = RECOVERY_BATCH,
) -> list[UUID]:
    """Re-drive terminal calls that are due, oldest first.

    Returns the outbox rows to dispatch after the caller's transaction commits.
    ``skip_locked`` keeps two overlapping sweeps from recovering the same call, and a
    savepoint per call keeps one failure from poisoning the tenant's transaction.
    """
    settings = get_settings()
    if not settings.call_recovery_enabled:
        return []
    try:
        # A re-analysis never re-bills the call, but it does spend LLM tokens; without an
        # active subscription or budget the sweep waits instead of queueing doomed jobs.
        await token_quota.require_ai_work(session, tenant_id)
    except ApiError as exc:
        logger.info("call recovery paused for tenant %s: %s", tenant_id, exc.code)
        return []

    window_start = now - timedelta(days=settings.call_recovery_window_days)
    last_activity = func.coalesce(Call.last_recovery_at, Call.updated_at)
    due = case(
        (Call.recovery_attempts == 0, now - RECOVERY_DELAYS[0]),
        else_=now - RECOVERY_DELAYS[1],
    )
    calls = (
        (
            await session.execute(
                select(Call)
                .where(
                    Call.tenant_id == tenant_id,
                    Call.status == "failed_terminal",
                    or_(
                        Call.error_code.is_(None),
                        ~Call.error_code.endswith("_provider_credit", autoescape=True),
                    ),
                    Call.recovery_attempts < len(RECOVERY_DELAYS),
                    Call.updated_at >= window_start,
                    last_activity <= due,
                )
                .order_by(last_activity, Call.id)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
        .scalars()
        .all()
    )
    outbox_ids: list[UUID] = []
    for call in calls:
        outbox_id: UUID | None = None
        try:
            async with session.begin_nested():
                outbox_id, outcome = await _recover_one(session, call=call, now=now)
                if outbox_id is not None:
                    call.recovery_attempts += 1
                    call.last_recovery_at = now
                elif outcome == "repaired":
                    # Finished for good; keep it out of every later sweep.
                    call.recovery_attempts = len(RECOVERY_DELAYS)
                    call.last_recovery_at = now
                elif outcome == "no_transcript":
                    call.recovery_attempts = len(RECOVERY_DELAYS)
                elif outcome == "correction_active":
                    # Not an attempt: re-check after the first delay once the stage ends.
                    call.last_recovery_at = now
        except ApiError as exc:
            # A busy or otherwise ineligible call is picked up by a later sweep; it must
            # not consume an attempt or abort the rest of the batch. Waiting the first
            # delay keeps a busy call from being re-checked on every 30-second sweep.
            logger.info("call %s not recovered yet: %s", call.id, exc.code)
            call.last_recovery_at = now
            continue
        except Exception:
            logger.exception("terminal recovery failed for call %s", call.id)
            continue
        if outbox_id is not None:
            outbox_ids.append(outbox_id)
    return outbox_ids
