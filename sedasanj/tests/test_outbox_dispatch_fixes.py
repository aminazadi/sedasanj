from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app import metrics
from app.services import outbox


class _RowResult:
    def __init__(self, row: object) -> None:
        self.row = row

    def scalar_one_or_none(self) -> object:
        return self.row


class _AggResult:
    def __init__(self, row: tuple[object, object]) -> None:
        self.row = row

    def one(self) -> tuple[object, object]:
        return self.row


class _Session:
    def __init__(self, result: object) -> None:
        self.result = result

    async def execute(self, statement: object) -> object:
        return self.result


def _row(*, available_in: float) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        queue_name="q:llm",
        function_name="analyze_call",
        payload={},
        dispatched_at=None,
        available_at=datetime.now(UTC) + timedelta(seconds=available_in),
        attempts=0,
        last_error=None,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_a_future_row_is_enqueued_with_its_remaining_delay(monkeypatch) -> None:
    """A future `available_at` is a schedule, not a refusal.

    Before this, `dispatch_one` returned False and only `dispatch_tick` could ever
    deliver the row — so every retry waited behind however far the dispatcher was
    behind (a day, in production).
    """
    row = _row(available_in=30)
    seen: dict[str, object] = {}

    @asynccontextmanager
    async def scope(*args: object, **kwargs: object):
        yield _Session(_RowResult(row))

    async def enqueue(*args: object, **kwargs: object) -> None:
        seen.update(kwargs)

    monkeypatch.setattr(outbox, "session_scope", scope)
    monkeypatch.setattr(outbox.queue, "enqueue_raw", enqueue)

    assert await outbox.dispatch_one(row.id, row.tenant_id) is True
    assert 28 <= float(seen["defer_seconds"]) <= 30  # type: ignore[arg-type]
    assert seen["job_id"] == f"outbox:{row.id}"
    assert row.dispatched_at is not None


@pytest.mark.asyncio
async def test_an_already_dispatched_row_is_not_sent_again(monkeypatch) -> None:
    row = _row(available_in=-1)
    row.dispatched_at = datetime.now(UTC)

    @asynccontextmanager
    async def scope(*args: object, **kwargs: object):
        yield _Session(_RowResult(row))

    async def unexpected(*args: object, **kwargs: object) -> None:
        raise AssertionError("a dispatched row must never be enqueued again")

    monkeypatch.setattr(outbox, "session_scope", scope)
    monkeypatch.setattr(outbox.queue, "enqueue_raw", unexpected)

    assert await outbox.dispatch_one(row.id, row.tenant_id) is False


@pytest.mark.asyncio
async def test_outbox_gauges_aggregate_instead_of_loading_every_row(monkeypatch) -> None:
    """The gauge must cost one aggregate per database, not one row object per message."""
    old = datetime.now(UTC) - timedelta(hours=26)
    newer = datetime.now(UTC) - timedelta(hours=2)
    tenants = [uuid4(), uuid4()]
    control = (7, newer)
    per_tenant = {tenants[0]: (3, None), tenants[1]: (4, old)}
    opened: list[UUID | None] = []

    @asynccontextmanager
    async def scope(tenant_id: UUID | None, **kwargs: object):
        opened.append(tenant_id)
        yield _Session(_AggResult(control if tenant_id is None else per_tenant[tenant_id]))

    async def ready_ids() -> list[UUID]:
        return tenants

    monkeypatch.setattr(outbox, "session_scope", scope)
    monkeypatch.setattr(outbox, "_ready_tenant_ids", ready_ids)

    await outbox.refresh_outbox_gauges()

    assert opened == [None, tenants[0], tenants[1]]
    assert metrics.outbox_pending._value.get() == 14
    assert 26 * 3600 - 5 <= metrics.outbox_oldest_seconds._value.get() <= 26 * 3600 + 5


def test_dispatch_cron_allows_one_pending_tick() -> None:
    """A fixed job id is what stops 60 fires a minute from outrunning a slow tick."""
    from worker_dispatch import main as dispatch

    dispatch_cron, metrics_cron = dispatch.WorkerSettings.cron_jobs
    assert dispatch_cron.job_id == "cron:dispatch_tick"
    assert metrics_cron.job_id == "cron:metrics_tick"


def test_deferral_delay_backs_off_and_caps() -> None:
    from worker_llm.main import deferral_delay_seconds

    assert [deferral_delay_seconds(n) for n in range(1, 6)] == [5, 10, 20, 30, 30]
