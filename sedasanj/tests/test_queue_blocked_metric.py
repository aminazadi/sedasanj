from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

from app import metrics
from app.services import outbox


class _Result:
    def __init__(self, row: object) -> None:
        self.row = row

    def scalar_one_or_none(self) -> object:
        return self.row


class _Session:
    def __init__(self, row: object) -> None:
        self.row = row

    async def execute(self, statement: object) -> _Result:
        return _Result(self.row)


async def test_a_failed_enqueue_counts_as_a_blocked_queue(monkeypatch) -> None:
    tenant_id = uuid4()
    row = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        queue_name="q:asr",
        function_name="transcribe_call",
        payload={},
        dispatched_at=None,
        available_at=datetime.now(UTC) - timedelta(seconds=5),
        attempts=0,
        last_error=None,
        created_at=datetime.now(UTC) - timedelta(seconds=10),
    )

    @asynccontextmanager
    async def fake_scope(*args: object, **kwargs: object):
        yield _Session(row)

    async def failing_enqueue(*args: object, **kwargs: object) -> None:
        raise RuntimeError("redis is down")

    monkeypatch.setattr(outbox, "session_scope", fake_scope)
    monkeypatch.setattr(outbox.queue, "enqueue_raw", failing_enqueue)

    before = metrics.queue_blocked_total.labels(queue="q:asr")._value.get()
    delivered = await outbox.dispatch_one(row.id, tenant_id)

    assert delivered is False
    assert row.attempts == 1
    assert row.last_error is not None
    assert metrics.queue_blocked_total.labels(queue="q:asr")._value.get() == before + 1


async def test_a_successful_enqueue_does_not_count_as_blocked(monkeypatch) -> None:
    tenant_id = uuid4()
    row = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        queue_name="q:llm",
        function_name="analyze_call",
        payload={},
        dispatched_at=None,
        available_at=datetime.now(UTC) - timedelta(seconds=5),
        attempts=0,
        last_error=None,
        created_at=datetime.now(UTC) - timedelta(seconds=10),
    )

    @asynccontextmanager
    async def fake_scope(*args: object, **kwargs: object):
        yield _Session(row)

    async def ok_enqueue(*args: object, **kwargs: object) -> None:
        return None

    monkeypatch.setattr(outbox, "session_scope", fake_scope)
    monkeypatch.setattr(outbox.queue, "enqueue_raw", ok_enqueue)

    before = metrics.queue_blocked_total.labels(queue="q:llm")._value.get()
    delivered = await outbox.dispatch_one(row.id, tenant_id)

    assert delivered is True
    assert metrics.queue_blocked_total.labels(queue="q:llm")._value.get() == before
