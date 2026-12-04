"""Terminal calls must not be abandoned after one failure.

The recovery sweep re-drives a ``failed_terminal`` call when a finished analysis can be
published without charging again, or when a transcript exists and a fresh analysis
(never re-billed) can repair the call. It must back off between attempts, stop at the
cap, and leave transcript-less calls to the deliberate manual ASR retry.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select
from tests.plan_helpers import requires_postgres, scratch  # noqa: F401

from app.services import call_recovery


async def _seed(
    *,
    transcript: bool,
    run_status: str | None,
    attempts: int = 0,
    age: timedelta = timedelta(hours=2),
    billed_seconds: int | None = None,
    job_status: str | None = None,
) -> tuple[UUID, UUID]:
    from app import db
    from app.models import AnalysisRun, Call, Job, Tenant, Transcript

    tenant_id, call_id = uuid4(), uuid4()
    updated_at = datetime.now(UTC) - age
    async with db.session_scope(None, staff=True) as session:
        session.add(
            Tenant(
                id=tenant_id,
                name=f"recovery-{uuid4().hex[:6]}",
                price_per_minute_toman=2000,
            )
        )
        await session.flush()
        session.add(
            Call(
                id=call_id,
                tenant_id=tenant_id,
                asterisk_uniqueid=f"uid-{call_id}",
                call_type="answered",
                started_at=updated_at - timedelta(minutes=2),
                ended_at=updated_at,
                duration_ms=120_000,
                billed_seconds=billed_seconds,
                status="failed_terminal",
                error_code="llm_provider_response",
                progress_pct=60,
                progress_detail="خطای موقت",
                recovery_attempts=attempts,
                updated_at=updated_at,
            )
        )
        await session.flush()
        if transcript:
            session.add(
                Transcript(
                    call_id=call_id,
                    tenant_id=tenant_id,
                    full_text="سلام، این یک تماس آزمایشی است.",
                    asr_model="test-asr",
                    asr_version="1",
                )
            )
        if run_status is not None:
            session.add(
                AnalysisRun(
                    call_id=call_id,
                    tenant_id=tenant_id,
                    llm_model="test-llm",
                    prompt_version="test-prompt",
                    status=run_status,
                )
            )
        if job_status is not None:
            session.add(
                Job(
                    tenant_id=tenant_id,
                    call_id=call_id,
                    kind="llm",
                    status=job_status,
                    attempt=0,
                )
            )
    return tenant_id, call_id


async def _cleanup(tenant_id: UUID) -> None:
    from sqlalchemy import delete

    from app import db
    from app.models import (
        AnalysisRun,
        AuditEvent,
        Call,
        Job,
        JobOutbox,
        ProcessingEvent,
        Tenant,
        Transcript,
        TranscriptRevision,
    )

    async with db.session_scope(None, staff=True) as session:
        await session.execute(delete(AuditEvent).where(AuditEvent.tenant_id == tenant_id))
        await session.execute(delete(ProcessingEvent).where(ProcessingEvent.tenant_id == tenant_id))
        await session.execute(delete(JobOutbox).where(JobOutbox.tenant_id == tenant_id))
        await session.execute(
            delete(TranscriptRevision).where(TranscriptRevision.tenant_id == tenant_id)
        )
        await session.execute(delete(AnalysisRun).where(AnalysisRun.tenant_id == tenant_id))
        await session.execute(delete(Transcript).where(Transcript.tenant_id == tenant_id))
        await session.execute(delete(Job).where(Job.tenant_id == tenant_id))
        await session.execute(delete(Call).where(Call.tenant_id == tenant_id))
        await session.execute(delete(Tenant).where(Tenant.id == tenant_id))


@pytest.fixture
def allow_recovery(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.models import AnalysisRun

    async def require_ai_work(_session: Any, _tenant_id: UUID) -> None:
        return None

    async def create(
        _session: Any,
        *,
        tenant_id: UUID,
        call_id: UUID,
        status: str,
        result: dict[str, Any] | None = None,
    ) -> AnalysisRun:
        return AnalysisRun(
            tenant_id=tenant_id,
            call_id=call_id,
            llm_model="test-llm",
            prompt_version="test-prompt",
            status=status,
            result=result,
        )

    async def models(_session: Any) -> dict[str, str]:
        return {"analysis_provider": "aiservice"}

    monkeypatch.setattr(call_recovery.token_quota, "require_ai_work", require_ai_work)
    monkeypatch.setattr(call_recovery.analysis_runs, "create", create)
    monkeypatch.setattr(call_recovery, "effective_models", models)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_recovery_repairs_a_finished_analysis_without_charging() -> None:
    from app import db
    from app.models import Call

    tenant_id, call_id = await _seed(transcript=True, run_status="succeeded")
    try:
        async with db.session_scope(None, staff=True) as session:
            staged = await call_recovery.recover_terminal_calls(
                session, tenant_id=tenant_id, now=datetime.now(UTC)
            )
        assert staged == []
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None
            assert call.status == "complete"
            assert call.error_code is None
            assert call.progress_pct == 100
            assert call.recovery_attempts == len(call_recovery.RECOVERY_DELAYS)
    finally:
        await _cleanup(tenant_id)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_billed_call_is_repaired_even_without_a_succeeded_run() -> None:
    from app import db
    from app.models import Call

    tenant_id, call_id = await _seed(transcript=True, run_status="failed", billed_seconds=120)
    try:
        async with db.session_scope(None, staff=True) as session:
            staged = await call_recovery.recover_terminal_calls(
                session, tenant_id=tenant_id, now=datetime.now(UTC)
            )
        assert staged == []
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None and call.status == "complete"
    finally:
        await _cleanup(tenant_id)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_failed_analysis_is_requeued_without_rebilling() -> None:
    from app import db
    from app.models import AnalysisRun, Call, Job, JobOutbox

    tenant_id, call_id = await _seed(transcript=True, run_status="failed")
    try:
        async with db.session_scope(None, staff=True) as session:
            staged = await call_recovery.recover_terminal_calls(
                session, tenant_id=tenant_id, now=datetime.now(UTC)
            )
        assert len(staged) == 1
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None
            assert call.status == "analyzing"
            assert call.recovery_attempts == 1
            assert call.last_recovery_at is not None
            job = await session.scalar(select(Job).where(Job.call_id == call_id, Job.kind == "llm"))
            assert job is not None and job.status == "queued"
            run = await session.scalar(
                select(AnalysisRun).where(
                    AnalysisRun.call_id == call_id, AnalysisRun.status == "queued"
                )
            )
            assert run is not None and run.result == {
                "_reanalysis": True,
                "_previous_status": "failed_terminal",
            }
            deliveries = await session.scalar(
                select(func.count(JobOutbox.id)).where(JobOutbox.tenant_id == tenant_id)
            )
            assert deliveries == 1
            # A second sweep right away must respect the first backoff.
            assert (
                await call_recovery.recover_terminal_calls(
                    session, tenant_id=tenant_id, now=datetime.now(UTC)
                )
                == []
            )
    finally:
        await _cleanup(tenant_id)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_recovery_stops_at_the_attempt_cap() -> None:
    from app import db
    from app.models import Call

    tenant_id, call_id = await _seed(
        transcript=True,
        run_status="failed",
        attempts=len(call_recovery.RECOVERY_DELAYS),
    )
    try:
        async with db.session_scope(None, staff=True) as session:
            assert (
                await call_recovery.recover_terminal_calls(
                    session, tenant_id=tenant_id, now=datetime.now(UTC)
                )
                == []
            )
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None and call.status == "failed_terminal"
    finally:
        await _cleanup(tenant_id)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_call_without_transcript_gets_a_manual_next_step_not_a_retry() -> None:
    from app import db
    from app.models import Call, Job, ProcessingEvent

    tenant_id, call_id = await _seed(transcript=False, run_status=None, attempts=0)
    try:
        async with db.session_scope(None, staff=True) as session:
            assert (
                await call_recovery.recover_terminal_calls(
                    session, tenant_id=tenant_id, now=datetime.now(UTC)
                )
                == []
            )
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None
            assert call.status == "failed_terminal"
            assert call.recovery_attempts == len(call_recovery.RECOVERY_DELAYS)
            job = await session.scalar(select(Job).where(Job.call_id == call_id))
            assert job is None
            event = await session.scalar(
                select(ProcessingEvent).where(
                    ProcessingEvent.call_id == call_id,
                    ProcessingEvent.step_key == f"recovery:{call_id}:no-transcript",
                )
            )
            assert event is not None and "پردازش مجدد صوت" in event.message
    finally:
        await _cleanup(tenant_id)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_calls_outside_the_recovery_window_are_left_alone() -> None:
    from app import db
    from app.models import Call

    tenant_id, call_id = await _seed(transcript=True, run_status="failed", age=timedelta(days=90))
    try:
        async with db.session_scope(None, staff=True) as session:
            assert (
                await call_recovery.recover_terminal_calls(
                    session, tenant_id=tenant_id, now=datetime.now(UTC)
                )
                == []
            )
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None and call.status == "failed_terminal"
    finally:
        await _cleanup(tenant_id)


@requires_postgres
@pytest.mark.usefixtures("scratch", "allow_recovery")
async def test_a_running_analysis_keeps_the_call_until_it_finishes() -> None:
    from app import db
    from app.models import Call

    tenant_id, call_id = await _seed(transcript=True, run_status="failed", job_status="running")
    try:
        async with db.session_scope(None, staff=True) as session:
            assert (
                await call_recovery.recover_terminal_calls(
                    session, tenant_id=tenant_id, now=datetime.now(UTC)
                )
                == []
            )
        async with db.session_scope(None, staff=True) as session:
            call = await session.get(Call, call_id)
            assert call is not None
            assert call.status == "failed_terminal"
            # A busy call must not consume an attempt, but it should wait out the first
            # backoff instead of being re-checked on every 30-second sweep.
            assert call.recovery_attempts == 0
            assert call.last_recovery_at is not None
    finally:
        await _cleanup(tenant_id)
