from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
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
        self.statements: list[object] = []

    async def execute(self, statement: object) -> object:
        self.statements.append(statement)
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
async def test_the_claim_locks_the_outbox_row_and_not_the_joined_tenant(monkeypatch) -> None:
    """`FOR UPDATE` without `OF` also locks the tenant row `concurrency_slot_free` holds.

    The admission gate locks that row while choosing the next analysis, so every
    delivery that raced it was skipped as if already claimed (observed: the same row
    returning False, then True, one second later).
    """
    from sqlalchemy.dialects import postgresql

    row = _row(available_in=-1)
    session = _Session(_RowResult(row))

    @asynccontextmanager
    async def scope(*args: object, **kwargs: object):
        yield session

    async def enqueue(*args: object, **kwargs: object) -> None:
        pass

    monkeypatch.setattr(outbox, "session_scope", scope)
    monkeypatch.setattr(outbox.queue, "enqueue_raw", enqueue)

    assert await outbox.dispatch_one(row.id, row.tenant_id) is True
    sql = str(session.statements[0].compile(dialect=postgresql.dialect()))  # type: ignore[attr-defined]
    assert "FOR UPDATE OF job_outbox SKIP LOCKED" in sql


def test_a_delivery_is_in_flight_only_inside_its_age_windows() -> None:
    """A fossil row is a delivery that never happened, not one still on its way."""
    from app.services import maintenance

    now = datetime.now(UTC)
    cases = [
        (None, timedelta(seconds=30), True),  # staged moments ago
        (None, maintenance.OUTBOX_STUCK_AFTER + timedelta(minutes=1), False),
        (timedelta(seconds=30), None, True),  # dispatched; queue may still defer it
        (maintenance.OUTBOX_DELIVERY_GRACE + timedelta(minutes=1), None, False),
    ]
    for dispatched_ago, created_ago, expected in cases:
        row = SimpleNamespace(
            dispatched_at=None if dispatched_ago is None else now - dispatched_ago,
            created_at=now if created_ago is None else now - created_ago,
        )
        assert maintenance._outbox_in_flight(row, now=now) is expected  # type: ignore[arg-type]


def test_recovery_carries_the_deferral_backoff_from_the_newest_payload() -> None:
    from app.services import maintenance

    assert maintenance._defer_count(None) == 0
    assert maintenance._defer_count(SimpleNamespace(payload={})) == 0
    assert maintenance._defer_count(SimpleNamespace(payload={"defer_count": 4})) == 4
    assert maintenance._defer_count(SimpleNamespace(payload={"defer_count": "x"})) == 0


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


async def test_dispatch_tick_skips_a_lock_owned_by_another_worker(monkeypatch) -> None:
    from worker_dispatch import main as dispatch

    @asynccontextmanager
    async def occupied():
        yield SimpleNamespace(scalar=AsyncMock(return_value=False))

    monkeypatch.setattr(dispatch, "control_session_scope", occupied)
    pending = AsyncMock()
    monkeypatch.setattr(dispatch.outbox, "dispatch_pending", pending)
    assert await dispatch.dispatch_tick({}) == "dispatch_skipped"
    pending.assert_not_awaited()


def test_deferral_delay_backs_off_and_caps() -> None:
    from worker_llm.main import deferral_delay_seconds

    assert [deferral_delay_seconds(n) for n in range(1, 6)] == [5, 10, 20, 30, 30]


def test_delivery_row_id_reads_only_outbox_jobs() -> None:
    row_id = uuid4()
    assert outbox.delivery_row_id(f"outbox:{row_id}") == row_id
    for value in (None, "", "outbox:", "cron:dispatch_tick", "outbox:not-a-uuid", 42):
        assert outbox.delivery_row_id(value) is None


class _NewestSession:
    def __init__(self, newest: UUID | None) -> None:
        self.newest = newest

    async def execute(self, statement: object) -> object:
        newest = self.newest

        class _Result:
            def scalar_one_or_none(self) -> UUID | None:
                return newest

        return _Result()


async def _deferral(session: object, *, delivery_id: UUID | None) -> UUID | None:
    return await outbox.stage_deferral(
        session,  # type: ignore[arg-type]
        job_id=uuid4(),
        delivery_id=delivery_id,
        tenant_id=uuid4(),
        call_id=uuid4(),
        kind="llm",
        defer_count=1,
        available_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_only_the_newest_delivery_may_stage_the_next_deferral(monkeypatch) -> None:
    """A duplicate refusal used to seed another independent chain in q:llm.

    In production one waiting call ran 82 analyze_call executions in four minutes —
    each refused duplicate staged its own deferral, so the queue stayed saturated with
    deliveries whose only remaining effect was to stage more.
    """
    staged: list[dict[str, object]] = []

    async def stage_job(*args: object, **kwargs: object) -> UUID:
        staged.append(kwargs)
        return uuid4()

    monkeypatch.setattr(outbox, "stage_job", stage_job)
    job_id, newest = uuid4(), uuid4()
    stale = await outbox.stage_deferral(
        _NewestSession(newest),  # type: ignore[arg-type]
        job_id=job_id,
        delivery_id=uuid4(),
        tenant_id=uuid4(),
        call_id=uuid4(),
        kind="llm",
        defer_count=1,
        available_at=datetime.now(UTC),
    )
    assert stale is None and staged == []

    current = await outbox.stage_deferral(
        _NewestSession(newest),  # type: ignore[arg-type]
        job_id=job_id,
        delivery_id=newest,
        tenant_id=uuid4(),
        call_id=uuid4(),
        kind="llm",
        defer_count=1,
        available_at=datetime.now(UTC),
    )
    assert current is not None and len(staged) == 1


@pytest.mark.asyncio
async def test_a_caller_without_a_delivery_id_still_defers(monkeypatch) -> None:
    """Direct calls (tests, scripts) have no ARQ context and must keep working."""

    async def stage_job(*args: object, **kwargs: object) -> UUID:
        return uuid4()

    monkeypatch.setattr(outbox, "stage_job", stage_job)
    assert await _deferral(_NewestSession(None), delivery_id=None) is not None
    assert await _deferral(_NewestSession(uuid4()), delivery_id=None) is not None


def test_delivery_grace_outlasts_a_deep_queue() -> None:
    """At 90 seconds every delivery behind a ~25-minute queue looked lost.

    Each sweep then staged another copy for every stuck call, lengthening the very
    queue that made them look lost. The window must cover the worker's own timeout.
    """
    from app.services import maintenance

    assert maintenance.OUTBOX_DELIVERY_GRACE >= maintenance.RUNNING_STUCK_AFTER
