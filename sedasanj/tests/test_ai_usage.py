from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from arq import Retry
from meeting_helpers import drop_workspace, make_workspace
from plan_helpers import requires_postgres, scratch  # noqa: F401  (scratch is a fixture)
from sqlalchemy import delete, select

from app.db import TenantDatabaseUnavailable, session_scope
from app.models import AiUsageEvent
from app.services import ai_usage
from app.services.ai_usage import ai_feature, extract_usage, record_usage, usage_dict


def test_extract_openai_shape() -> None:
    usage = extract_usage({"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15})
    assert (usage.prompt_tokens, usage.completion_tokens, usage.total_tokens) == (10, 5, 15)
    assert usage.source == "reported"


def test_extract_input_output_shape_derives_total() -> None:
    usage = extract_usage({"input_tokens": 7, "output_tokens": 3})
    assert usage.total_tokens == 10
    assert usage.source == "reported"


@pytest.mark.parametrize("raw", [None, {}, "x", {"prompt_tokens": 4}, {"prompt_tokens": True}])
def test_missing_usage_is_unavailable_never_zero(raw: object) -> None:
    usage = extract_usage(raw)
    assert usage.source == "unavailable"
    assert usage.completion_tokens is None


def test_negative_counts_are_rejected() -> None:
    usage = extract_usage({"prompt_tokens": -1, "completion_tokens": 2})
    assert usage.source == "unavailable"


def test_embedding_reports_input_only() -> None:
    usage = extract_usage({"prompt_tokens": 9}, output_optional=True)
    assert (usage.completion_tokens, usage.total_tokens, usage.source) == (0, 9, "reported")


def test_usage_dict() -> None:
    assert usage_dict({"a": 1}) == {"a": 1}
    assert usage_dict(None) == {}


class _Session:
    def __init__(self, sink: list[Any]) -> None:
        self.sink = sink

    async def execute(self, statement: Any) -> Any:
        self.sink.append(statement)
        return SimpleNamespace(first=lambda: (1,))


def _patch_scope(monkeypatch: pytest.MonkeyPatch, sink: list[Any]) -> None:
    @asynccontextmanager
    async def scope(tenant_id: Any = None, **_: Any):  # type: ignore[no-untyped-def]
        yield _Session(sink)

    monkeypatch.setattr(ai_usage, "session_scope", scope)

    async def no_lock(*_: Any, **__: Any) -> None:
        return None

    async def no_overflow(*_: Any, **__: Any) -> int:
        return 0

    from app.services import token_quota

    monkeypatch.setattr(token_quota, "lock_tenant", no_lock)
    monkeypatch.setattr(token_quota, "consume_overflow", no_overflow)


async def test_record_usage_writes_one_row(monkeypatch: pytest.MonkeyPatch) -> None:
    sink: list[Any] = []
    _patch_scope(monkeypatch, sink)
    await record_usage(
        {"prompt_tokens": 2, "completion_tokens": 3},
        provider="aiservice",
        model="m",
        origin="local",
        provider_task_id="t1",
        tenant_id=uuid4(),
    )
    assert len(sink) == 1
    compiled = sink[0].compile()
    assert compiled.params["dedupe_key"] == "aiservice:t1"
    assert compiled.params["usage_source"] == "reported"
    assert compiled.params["feature"] == "llm"


async def test_feature_label_is_applied(monkeypatch: pytest.MonkeyPatch) -> None:
    sink: list[Any] = []
    _patch_scope(monkeypatch, sink)
    with ai_feature("analysis"):
        await record_usage(None, provider="p", model=None, tenant_id=uuid4())
    params = sink[0].compile().params
    assert params["feature"] == "analysis"
    assert params["usage_source"] == "unavailable"


async def test_no_tenant_skips_without_raising(monkeypatch: pytest.MonkeyPatch) -> None:
    sink: list[Any] = []
    _patch_scope(monkeypatch, sink)
    await record_usage({"prompt_tokens": 1, "completion_tokens": 1}, provider="p", model=None)
    assert sink == []


async def test_write_failure_never_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    @asynccontextmanager
    async def boom(*_: Any, **__: Any):  # type: ignore[no-untyped-def]
        raise RuntimeError("db down")
        yield

    monkeypatch.setattr(ai_usage, "session_scope", boom)
    await record_usage(None, provider="p", model=None, tenant_id=uuid4())


async def test_capacity_defers_usage_and_preserves_its_id_on_retry(monkeypatch) -> None:
    tenant_id = uuid4()
    events = []
    queued = ai_usage.queue.MemoryQueue()
    monkeypatch.setattr(ai_usage.queue, "get_queue", lambda: queued)

    @asynccontextmanager
    async def busy(tenant, *, slot_timeout):
        assert slot_timeout == 0
        raise TenantDatabaseUnavailable(tenant, "capacity")
        yield

    monkeypatch.setattr(ai_usage, "session_scope", busy)
    await record_usage(
        {"prompt_tokens": 2, "completion_tokens": 3}, provider="p", model="m", tenant_id=tenant_id
    )
    [(queue_name, job_name, values)] = queued.jobs
    assert (queue_name, job_name) == (ai_usage.queue.QUEUE_NOTIFY, ai_usage.queue.JOB_AI_USAGE)
    payload = ai_usage.queue.job_deserializer(ai_usage.queue.job_serializer(values))
    with pytest.raises(Retry):
        await ai_usage.persist_ai_usage({"job_try": 1}, payload)

    _patch_scope(monkeypatch, events)
    await ai_usage.persist_ai_usage({"job_try": 2}, payload)
    [event] = events
    assert event.compile().params == values
    assert "ON CONFLICT DO NOTHING" in str(event)


@requires_postgres
async def test_redelivered_usage_is_inserted_once_without_a_provider_task_id(scratch) -> None:  # noqa: F811
    workspace = await make_workspace(minutes=60)
    try:
        payload = {
            "id": str(uuid4()),
            "tenant_id": str(workspace.tenant_id),
            "call_id": None,
            "provider": "test",
            "feature": "assistant",
            "total_tokens": None,
            "usage_source": "unavailable",
        }
        await ai_usage.persist_ai_usage({"job_try": 1}, payload)
        await ai_usage.persist_ai_usage({"job_try": 2}, payload)

        async with session_scope(workspace.tenant_id) as session:
            events = (
                await session.scalars(
                    select(AiUsageEvent).where(AiUsageEvent.tenant_id == workspace.tenant_id)
                )
            ).all()
        assert [str(event.id) for event in events] == [payload["id"]]
    finally:
        async with session_scope(workspace.tenant_id) as session:
            await session.execute(
                delete(AiUsageEvent).where(AiUsageEvent.tenant_id == workspace.tenant_id)
            )
        await drop_workspace(workspace)


async def test_set_ai_feature_labels_the_current_task(monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio

    sink: list[Any] = []
    _patch_scope(monkeypatch, sink)

    async def job() -> None:
        ai_usage.set_ai_feature("coach")
        await record_usage(None, provider="p", model=None, tenant_id=uuid4())

    await asyncio.create_task(job())
    assert sink[0].compile().params["feature"] == "coach"
    # a sibling task keeps the default: labels never leak across tasks
    await asyncio.create_task(record_usage(None, provider="p", model=None, tenant_id=uuid4()))
    assert sink[1].compile().params["feature"] == "llm"
