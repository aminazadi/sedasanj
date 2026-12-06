from __future__ import annotations

import json
import os
from uuid import uuid4

import httpx
import pytest
from tests.plan_helpers import requires_postgres, scratch  # noqa: F401,F811

from app.config import Settings
from app.services import analysis_capacity, outbox, queue
from worker_llm.client import VoiceSanjChatClient
from worker_llm.durable import _step_key


def _settings() -> Settings:
    return Settings(
        environment="development",
        llm_client="voicesanj",
        voicesanj_base_url="http://provider.test",
        voicesanj_api_key="secret",
        voicesanj_llm_model="model",
        worker_metrics_port=0,
    )


def test_outbox_payload_preserves_llm_recovery_context() -> None:
    call_id = uuid4()
    run_id = uuid4()
    queue_name, function_name, payload = outbox.payload_for_job(
        "llm",
        call_id,
        analysis_run_id=run_id,
        recovery=True,
        reanalysis=True,
        previous_status="failed_terminal",
    )

    assert queue_name == queue.QUEUE_LLM
    assert function_name == queue.JOB_LLM
    assert payload == {
        "call_id": str(call_id),
        "analysis_run_id": str(run_id),
        "reanalysis": True,
        "previous_status": "failed_terminal",
        "recovery": True,
    }


def test_analysis_step_idempotency_is_stable_and_input_specific() -> None:
    run_id = uuid4()
    first = _step_key(run_id, "extract", 0, "متن اول")
    repeated = _step_key(run_id, "extract", 0, "متن اول")
    changed = _step_key(run_id, "extract", 0, "متن دوم")

    assert first == repeated
    assert first != changed
    assert first[1].startswith("cbi-analysis-")


async def test_voicesanj_submit_returns_without_polling() -> None:
    paths: list[str] = []
    bodies: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        bodies.append(json.loads(request.content))
        assert request.headers["Idempotency-Key"] == "stable-key"
        return httpx.Response(202, json={"task_id": "task-1", "status": "queued"})

    client = VoiceSanjChatClient(_settings(), request_namespace="run-1")
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        task_id = await client.submit(
            "system",
            "user",
            model="model",
            idempotency_key="stable-key",
        )
    finally:
        await client.close()

    assert task_id == "task-1"
    assert paths == ["/v1/chat/tasks"]
    assert bodies[0]["model"] == "model"


@pytest.mark.parametrize(
    ("provider_status", "outcome", "next_job"),
    [
        ("running", "running", "poll_analysis_step"),
        ("succeeded", "completed", "advance_analysis_step"),
    ],
)
async def test_duplicate_poll_deliveries_only_schedule_one_successor(
    monkeypatch, provider_status: str, outcome: str, next_job: str
) -> None:
    from contextlib import asynccontextmanager
    from datetime import UTC, datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from worker_llm import durable

    tenant_id, call_id, run_id, step_id = (uuid4() for _ in range(4))
    step = SimpleNamespace(
        id=step_id,
        tenant_id=tenant_id,
        status="submitted",
        poll_generation=0,
        provider_task_id="fixture-task",
        submitted_at=datetime.now(UTC),
        analysis_run_id=run_id,
    )
    run = SimpleNamespace(id=run_id, call_id=call_id, ai_provider="aiservice", status="running")

    class Session:
        async def get(self, model, ident):
            return step if ident == step_id else run

        async def execute(self, _statement):
            return SimpleNamespace(scalar_one_or_none=lambda: step)

    @asynccontextmanager
    async def session_scope(*args, **kwargs):
        yield Session()

    provider = SimpleNamespace(
        task_status=AsyncMock(return_value={"status": provider_status}),
        task_result=AsyncMock(return_value=("provider result", {})),
        close=AsyncMock(),
    )
    monkeypatch.setattr(durable, "session_scope", session_scope)
    monkeypatch.setattr(durable, "VoiceSanjChatClient", lambda *args, **kwargs: provider)
    monkeypatch.setattr(
        durable,
        "resolve_provider_settings",
        AsyncMock(
            return_value=SimpleNamespace(analysis_timeout_seconds=60, llm_poll_interval_seconds=2)
        ),
    )
    monkeypatch.setattr(durable, "_heartbeat", AsyncMock())
    monkeypatch.setattr(durable.processing_events, "record", AsyncMock())
    dispatch = AsyncMock()
    monkeypatch.setattr(durable, "_best_effort_dispatch", dispatch)
    stage = AsyncMock(return_value=uuid4())
    monkeypatch.setattr(durable.outbox, "stage", stage)
    payload = {"tenant_id": str(tenant_id), "step_id": str(step_id)}

    assert await durable.poll_analysis_step({}, payload) == outcome
    assert await durable.poll_analysis_step({}, payload) == "superseded"
    provider.task_status.assert_awaited_once()
    stage.assert_awaited_once()
    assert stage.await_args.kwargs["function_name"] == next_job
    if outcome == "running":
        assert stage.await_args.kwargs["payload"]["poll_generation"] == 1
    else:
        assert step.status == "succeeded"
        assert step.result_text == "provider result"
    dispatch.assert_awaited_once()


async def test_creating_an_existing_successful_step_preserves_its_result(monkeypatch) -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from worker_llm import durable

    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4())
    step = SimpleNamespace(status="succeeded", result_text="saved provider result")
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: step))
    )
    stage = AsyncMock()
    monkeypatch.setattr(durable.outbox, "stage", stage)

    existing, delivery = await durable._create_step(
        session, run=run, kind="extract", ordinal=0, system_prompt="fixture", input_text="fixture"
    )

    assert existing is step
    assert existing.status == "succeeded"
    assert existing.result_text == "saved provider result"
    assert delivery is None
    stage.assert_not_awaited()


@requires_postgres
async def test_analysis_capacity_shares_slots_and_fences_old_releases(scratch) -> None:  # noqa: F811
    import asyncio

    first_job, second_job, first_tenant, second_tenant = (uuid4() for _ in range(4))
    owner_a, owner_b, recovery_owner = (uuid4() for _ in range(3))
    try:
        acquired = await asyncio.gather(
            analysis_capacity.acquire(first_job, first_tenant, owner_a, 1),
            analysis_capacity.acquire(second_job, second_tenant, owner_b, 1),
        )
        assert acquired.count(True) == 1
        if acquired[0]:
            winner, tenant, old_owner = first_job, first_tenant, owner_a
            waiting, waiting_tenant, waiting_owner = second_job, second_tenant, owner_b
        else:
            winner, tenant, old_owner = second_job, second_tenant, owner_b
            waiting, waiting_tenant, waiting_owner = first_job, first_tenant, owner_a
        assert await analysis_capacity.acquire(winner, tenant, recovery_owner, 1)
        await analysis_capacity.release(winner, old_owner)
        assert not await analysis_capacity.acquire(waiting, waiting_tenant, waiting_owner, 1)
        await analysis_capacity.release(winner, recovery_owner)
        assert await analysis_capacity.acquire(waiting, waiting_tenant, waiting_owner, 1)
    finally:
        for job in (first_job, second_job):
            for owner in (owner_a, owner_b, recovery_owner):
                await analysis_capacity.release(job, owner)


@pytest.mark.skipif(
    os.environ.get("PIPELINE_TEST_REDIS") != "1",
    reason="isolated Redis instance not supplied",
)
async def test_redis_delivery_probe_distinguishes_deferred_and_missing_jobs() -> None:
    from datetime import timedelta

    backend = queue.RedisQueue()
    queue_name = f"q:diagnostic:{uuid4()}"
    job_id = f"outbox:{uuid4()}"
    try:
        assert not await backend.delivery_pending(queue_name, job_id)
        await backend.enqueue(
            queue_name, "fixture_delivery", {}, defer=timedelta(minutes=2), job_id=job_id
        )
        assert await backend.delivery_pending(queue_name, job_id)
        pool = await backend._pool(queue_name)
        await pool.zrem(queue_name, job_id)
        assert not await backend.delivery_pending(queue_name, job_id)
    finally:
        await backend.close()


@requires_postgres
@pytest.mark.usefixtures("scratch")
async def test_provider_result_and_continuation_survive_redis_outage(monkeypatch) -> None:
    from datetime import UTC, datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from sqlalchemy import select
    from tests.test_pipeline_hardening import _cleanup, _tenant_and_call

    from app import db
    from app.models import AnalysisRun, AnalysisStep, JobOutbox
    from worker_llm import durable

    now = datetime.now(UTC)
    tenant_id, call_id, _ = await _tenant_and_call(
        status="analyzing", updated_at=now, with_job="llm", job_status="running"
    )
    run_id, step_id = uuid4(), uuid4()
    try:
        async with db.session_scope(tenant_id) as session:
            session.add(
                AnalysisRun(
                    id=run_id,
                    tenant_id=tenant_id,
                    call_id=call_id,
                    prompt_version="fixture",
                    llm_model="fixture",
                    status="running",
                )
            )
            await session.flush()
            session.add(
                AnalysisStep(
                    id=step_id,
                    tenant_id=tenant_id,
                    analysis_run_id=run_id,
                    kind="extract",
                    status="submitted",
                    system_prompt="fixture",
                    input_text="fixture",
                    input_sha256="fixture",
                    idempotency_key=str(step_id),
                    provider_task_id="fixture-task",
                    submitted_at=now,
                )
            )
        provider = SimpleNamespace(
            task_status=AsyncMock(return_value={"status": "succeeded"}),
            task_result=AsyncMock(return_value=("saved provider result", {})),
            close=AsyncMock(),
        )
        monkeypatch.setattr(durable, "VoiceSanjChatClient", lambda *args, **kwargs: provider)
        monkeypatch.setattr(
            durable,
            "resolve_provider_settings",
            AsyncMock(return_value=SimpleNamespace(analysis_timeout_seconds=60)),
        )
        dispatch = AsyncMock(side_effect=ConnectionError("fixture Redis outage"))
        monkeypatch.setattr(outbox, "dispatch_one", dispatch)
        payload = {"tenant_id": str(tenant_id), "step_id": str(step_id)}

        assert await durable.poll_analysis_step({}, payload) == "completed"
        assert await durable.poll_analysis_step({}, payload) == "superseded"
        dispatch.assert_awaited_once()

        async with db.session_scope(tenant_id) as session:
            step = await session.get(AnalysisStep, step_id)
            assert step is not None and step.status == "succeeded"
            assert step.result_text == "saved provider result"
            pending = (
                await session.scalars(
                    select(JobOutbox).where(
                        JobOutbox.tenant_id == tenant_id,
                        JobOutbox.function_name == "advance_analysis_step",
                        JobOutbox.dispatched_at.is_(None),
                    )
                )
            ).one()
            assert pending.payload["step_id"] == str(step_id)
    finally:
        await _cleanup(tenant_id)
