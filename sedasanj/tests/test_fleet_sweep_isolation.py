"""Fleet-wide sweeps must survive one tenant whose database is unavailable.

Production showed the cost of the opposite: a single tenant between migrations
aborted `requeue_stale_minutes` for every tenant (meetings sat in `processing`),
the queue-depth refresh raised out of the dispatch tick, and
`assistant_exports_cron` logged a failure every ten minutes.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.db import TenantDatabaseUnavailable


class Result:
    def __init__(self, rows: list[object] | None = None, value: object = 0) -> None:
        self.rows = rows or []
        self.value = value

    def scalars(self) -> Result:
        return self

    def all(self) -> list[object]:
        return self.rows

    def scalar_one(self) -> object:
        return self.value


# ------------------------------------------------------------------ assistant exports


async def test_export_cleanup_skips_a_tenant_whose_database_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import assistant_exports as exports

    unavailable, healthy = uuid4(), uuid4()
    seen: list[object] = []

    @asynccontextmanager
    async def scope(tenant):  # type: ignore[no-untyped-def]
        seen.append(tenant)
        if tenant == unavailable:
            raise TenantDatabaseUnavailable(tenant, "schema_revision_mismatch")
        yield object()

    @asynccontextmanager
    async def lock(tenant):  # type: ignore[no-untyped-def]
        yield True

    monkeypatch.setattr(
        exports, "export_tenant_ids", AsyncMock(return_value=[unavailable, healthy])
    )
    monkeypatch.setattr(exports, "session_scope", scope)
    monkeypatch.setattr(exports, "try_media_cleanup", lock)
    monkeypatch.setattr(exports, "purge_session", AsyncMock(return_value=1))

    # The healthy tenant is still swept and the cron reports success.
    assert await exports.purge_expired() == 1
    assert seen == [unavailable, healthy]


# ------------------------------------------------------------------ meeting reconciler


async def test_meeting_reconciler_requeues_every_healthy_tenant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import queue as queue_service
    from worker_meeting import main as worker

    unavailable, healthy = uuid4(), uuid4()
    meeting = uuid4()

    # `session.execute` is awaited by SQLAlchemy, so give the fake session an AsyncMock.
    fake_session = SimpleNamespace(execute=AsyncMock(return_value=Result([meeting])))

    @asynccontextmanager
    async def scope(tenant, **_kwargs):  # type: ignore[no-untyped-def]
        if tenant == unavailable:
            raise TenantDatabaseUnavailable(tenant, "not_ready")
        yield fake_session

    monkeypatch.setattr(worker, "_tenant_ids", AsyncMock(return_value=[unavailable, healthy]))
    monkeypatch.setattr(worker, "session_scope", scope)
    monkeypatch.setattr(queue_service.get_queue(), "enqueue", AsyncMock())

    queued = await worker.requeue_stale_minutes()

    assert queued == 1  # the healthy tenant's meeting, not zero from one bad tenant
    queue_service.get_queue().enqueue.assert_awaited_once()  # type: ignore[attr-defined]


async def test_meeting_reconciler_still_fails_loudly_on_a_real_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from worker_meeting import main as worker

    async def boom() -> list[object]:
        raise RuntimeError("control database unreachable")

    monkeypatch.setattr(worker, "_tenant_ids", boom)

    with pytest.raises(RuntimeError, match="control database unreachable"):
        await worker.requeue_stale_minutes()


# ------------------------------------------------------------------ gauges


async def test_queue_depth_gauge_ignores_an_unavailable_tenant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import maintenance
    from app.services import queue as queue_service

    unavailable, healthy = uuid4(), uuid4()

    @asynccontextmanager
    async def scope(tenant):  # type: ignore[no-untyped-def]
        if tenant == unavailable:
            raise TenantDatabaseUnavailable(tenant, "identity_mismatch")
        yield SimpleNamespace(execute=AsyncMock(side_effect=[Result([]), Result([])]))

    monkeypatch.setattr(
        maintenance, "operational_tenant_ids", AsyncMock(return_value=[unavailable, healthy])
    )
    monkeypatch.setattr(maintenance, "session_scope", scope)
    queue_service.set_queue(queue_service.MemoryQueue())
    try:
        await maintenance.refresh_queue_depth()  # must not raise
    finally:
        queue_service.set_queue(None)


async def test_failure_gauge_ignores_an_unavailable_tenant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import maintenance

    unavailable, healthy = uuid4(), uuid4()
    calls: list[object] = []

    @asynccontextmanager
    async def scope(tenant):  # type: ignore[no-untyped-def]
        calls.append(tenant)
        if tenant == unavailable:
            raise TenantDatabaseUnavailable(tenant, "not_ready")
        yield SimpleNamespace(execute=AsyncMock(return_value=Result(value=3)))

    monkeypatch.setattr(
        maintenance, "operational_tenant_ids", AsyncMock(return_value=[unavailable, healthy])
    )
    monkeypatch.setattr(maintenance, "session_scope", scope)

    await maintenance.refresh_failure_gauge()
    assert calls == [unavailable, healthy]


# ------------------------------------------------------------------ dispatch worker


def _dispatch_settings() -> SimpleNamespace:
    return SimpleNamespace(outbox_dispatch_interval_seconds=0.0)


async def test_dispatch_tick_does_no_fleet_wide_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The per-second tick must never fan out over tenant databases again.

    That fan-out is what ran 17–24 s per tick against a 30 s timeout on two slots,
    and the 60-a-minute cron outran the worker until `q:dispatch` held a day.
    """
    from worker_dispatch import main as dispatch

    monkeypatch.setattr(dispatch, "get_settings", _dispatch_settings)
    monkeypatch.setattr(dispatch.outbox, "dispatch_pending", AsyncMock(return_value=4))

    def unexpected() -> None:
        raise AssertionError("dispatch_tick must not refresh fleet-wide gauges")

    monkeypatch.setattr(dispatch, "refresh_queue_depth", unexpected)
    monkeypatch.setattr(dispatch, "refresh_failure_gauge", unexpected)

    assert await dispatch.dispatch_tick({}) == "dispatched:4"


async def test_dispatch_state_survives_between_jobs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ARQ copies `ctx` per job, so the gates live in a dict placed in the context.

    With plain keys (`ctx["last_dispatch"]`) the throttle never fired; this test
    would fail with `dispatch_skipped` never being returned.
    """
    from worker_dispatch import main as dispatch

    monkeypatch.setattr(
        dispatch,
        "get_settings",
        lambda: SimpleNamespace(outbox_dispatch_interval_seconds=60.0),
    )
    monkeypatch.setattr(dispatch.outbox, "dispatch_pending", AsyncMock(return_value=1))
    shared: dict[str, object] = {dispatch.STATE: {}}

    # A fresh top-level dict every job, the way ARQ makes it: only STATE is shared.
    first = dict(shared)
    assert await dispatch.dispatch_tick(first) == "dispatched:1"
    second = dict(shared)
    assert await dispatch.dispatch_tick(second) == "dispatch_skipped"


async def test_metrics_tick_contains_a_gauge_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from worker_dispatch import main as dispatch

    monkeypatch.setattr(
        dispatch, "refresh_queue_depth", AsyncMock(side_effect=RuntimeError("db down"))
    )
    monkeypatch.setattr(dispatch, "refresh_failure_gauge", AsyncMock())

    assert await dispatch.metrics_tick({}) == "failed"
