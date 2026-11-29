"""Retention removes only settled history past the configured horizon."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from plan_helpers import drop_org, make_org, requires_postgres, scratch
from sqlalchemy import delete, select

from app import db
from app.models import (
    AiUsageEvent,
    AnalysisRun,
    AnalysisStep,
    Call,
    Job,
    ProcessingEvent,
)
from app.services import maintenance

__all__ = ["scratch"]


async def _call(tenant_id: UUID) -> UUID:
    call_id = uuid4()
    now = datetime.now(UTC)
    async with db.session_scope(tenant_id) as session:
        session.add(
            Call(
                id=call_id,
                tenant_id=tenant_id,
                asterisk_uniqueid=f"t-{call_id.hex[:12]}",
                started_at=now,
                ended_at=now,
                duration_ms=1000,
                status="complete",
            )
        )
    return call_id


async def _seed(tenant_id: UUID, call_id: UUID) -> dict[str, UUID]:
    now = datetime.now(UTC)
    ids = {
        name: uuid4()
        for name in (
            "job_old",
            "job_retry",
            "job_fresh",
            "event_old",
            "event_fresh",
            "step_old",
            "step_queued",
            "step_fresh",
            "usage_old",
            "usage_fresh",
        )
    }
    old_run, fresh_run = uuid4(), uuid4()
    async with db.session_scope(tenant_id) as session:
        session.add(
            Job(
                id=ids["job_old"],
                tenant_id=tenant_id,
                call_id=call_id,
                kind="notify",
                status="succeeded",
                created_at=now - timedelta(days=91),
            )
        )
        session.add(
            Job(
                id=ids["job_retry"],
                tenant_id=tenant_id,
                call_id=call_id,
                kind="notify",
                status="failed_retryable",
                created_at=now - timedelta(days=91),
            )
        )
        session.add(
            Job(
                id=ids["job_fresh"],
                tenant_id=tenant_id,
                call_id=call_id,
                kind="notify",
                status="succeeded",
                created_at=now,
            )
        )
        session.add(
            ProcessingEvent(
                id=ids["event_old"],
                tenant_id=tenant_id,
                call_id=call_id,
                kind="pipeline",
                message="old",
                created_at=now - timedelta(days=91),
            )
        )
        session.add(
            ProcessingEvent(
                id=ids["event_fresh"],
                tenant_id=tenant_id,
                call_id=call_id,
                kind="pipeline",
                message="fresh",
                created_at=now,
            )
        )
        session.add(
            AnalysisRun(
                id=old_run,
                tenant_id=tenant_id,
                call_id=call_id,
                llm_model="m",
                prompt_version="v1",
                status="succeeded",
                created_at=now - timedelta(days=181),
            )
        )
        session.add(
            AnalysisRun(
                id=fresh_run,
                tenant_id=tenant_id,
                call_id=call_id,
                llm_model="m",
                prompt_version="v1",
                status="succeeded",
                created_at=now,
            )
        )
        session.add(
            AnalysisStep(
                id=ids["step_old"],
                analysis_run_id=old_run,
                tenant_id=tenant_id,
                kind="map",
                status="succeeded",
                system_prompt="s",
                input_text="i",
                input_sha256="0" * 64,
                idempotency_key=uuid4().hex,
                created_at=now - timedelta(days=181),
            )
        )
        session.add(
            AnalysisStep(
                id=ids["step_queued"],
                analysis_run_id=old_run,
                tenant_id=tenant_id,
                kind="reduce",
                status="queued",
                system_prompt="s",
                input_text="i",
                input_sha256="1" * 64,
                idempotency_key=uuid4().hex,
                created_at=now - timedelta(days=181),
            )
        )
        session.add(
            AnalysisStep(
                id=ids["step_fresh"],
                analysis_run_id=fresh_run,
                tenant_id=tenant_id,
                kind="map",
                status="succeeded",
                system_prompt="s",
                input_text="i",
                input_sha256="2" * 64,
                idempotency_key=uuid4().hex,
                created_at=now,
            )
        )
        session.add(
            AiUsageEvent(
                id=ids["usage_old"],
                tenant_id=tenant_id,
                feature="assistant",
                provider="aiservice",
                usage_source="reported",
                total_tokens=10,
                created_at=now - timedelta(days=731),
            )
        )
        session.add(
            AiUsageEvent(
                id=ids["usage_fresh"],
                tenant_id=tenant_id,
                feature="assistant",
                provider="aiservice",
                usage_source="reported",
                total_tokens=10,
                created_at=now,
            )
        )
    return ids


async def _remaining(tenant_id: UUID, model: type) -> set[UUID]:
    async with db.session_scope(tenant_id) as session:
        rows = await session.execute(select(model.id).where(model.tenant_id == tenant_id))  # type: ignore[attr-defined]
    return set(rows.scalars())


async def _cleanup(tenant_id: UUID) -> None:
    async with db.session_scope(tenant_id) as session:
        for model in (AnalysisStep, AnalysisRun, ProcessingEvent, Job, AiUsageEvent):
            await session.execute(delete(model).where(model.tenant_id == tenant_id))  # type: ignore[attr-defined]


@requires_postgres
async def test_purge_removes_only_settled_rows_past_the_horizon(scratch: None) -> None:
    org = await make_org()
    try:
        call_id = await _call(org.tenant_id)
        ids = await _seed(org.tenant_id, call_id)

        assert await maintenance.purge_processing_history(org.tenant_id) == 4

        assert await _remaining(org.tenant_id, Job) == {ids["job_retry"], ids["job_fresh"]}
        assert await _remaining(org.tenant_id, ProcessingEvent) == {ids["event_fresh"]}
        assert await _remaining(org.tenant_id, AnalysisStep) == {
            ids["step_queued"],
            ids["step_fresh"],
        }
        assert await _remaining(org.tenant_id, AiUsageEvent) == {ids["usage_fresh"]}
    finally:
        await _cleanup(org.tenant_id)
        await drop_org(org)


@requires_postgres
async def test_purge_is_idempotent_when_nothing_is_old(scratch: None) -> None:
    org = await make_org()
    try:
        await _call(org.tenant_id)
        assert await maintenance.purge_processing_history(org.tenant_id) == 0
    finally:
        await _cleanup(org.tenant_id)
        await drop_org(org)


@requires_postgres
async def test_nightly_retention_runs_the_history_purge(scratch: None, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    org = await make_org()
    try:
        call_id = await _call(org.tenant_id)
        ids = await _seed(org.tenant_id, call_id)

        async def only_this_tenant() -> list[UUID]:
            return [org.tenant_id]

        monkeypatch.setattr(maintenance, "operational_tenant_ids", only_this_tenant)
        await maintenance.run_retention()

        assert ids["job_old"] not in await _remaining(org.tenant_id, Job)
        assert ids["event_old"] not in await _remaining(org.tenant_id, ProcessingEvent)
    finally:
        await _cleanup(org.tenant_id)
        await drop_org(org)
