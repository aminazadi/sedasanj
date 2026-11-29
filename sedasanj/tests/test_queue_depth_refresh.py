from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.metrics import oldest_job_seconds, provider_tasks
from app.services import maintenance


class _Result:
    def __init__(self, rows: list[tuple[object, object]]) -> None:
        self._rows = rows

    def all(self) -> list[tuple[object, object]]:
        return self._rows


class _Session:
    def __init__(
        self, rows: list[tuple[object, object]], provider_rows: list[tuple[object, int]]
    ) -> None:
        self.rows = rows
        self.provider_rows = provider_rows
        self.calls = 0

    async def execute(self, statement: object) -> _Result:
        self.calls += 1
        return _Result(self.rows if self.calls == 1 else self.provider_rows)


class _Concurrency:
    def __init__(self) -> None:
        self.active = 0
        self.max_active = 0

    def enter(self) -> None:
        self.active += 1
        self.max_active = max(self.max_active, self.active)

    def exit(self) -> None:
        self.active -= 1


class _Queue:
    async def depth(self, name: str) -> int:
        return 0


@pytest.mark.asyncio
async def test_refresh_queue_depth_reads_tenants_concurrently(monkeypatch) -> None:
    base = datetime.now(UTC)
    tenants = [uuid4() for _ in range(12)]
    payloads = {
        tenant_id: ([("asr", base - timedelta(seconds=30 * (index + 1)))], [("queued", 1)])
        for index, tenant_id in enumerate(tenants)
    }
    tracker = _Concurrency()

    @asynccontextmanager
    async def scope(tenant_id):
        tracker.enter()
        try:
            await asyncio.sleep(0.01)
            yield _Session(*payloads[tenant_id])
        finally:
            tracker.exit()

    async def tenant_ids():
        return tenants

    monkeypatch.setattr(maintenance, "operational_tenant_ids", tenant_ids)
    monkeypatch.setattr(maintenance, "session_scope", scope)
    monkeypatch.setattr(maintenance.queue, "get_queue", lambda: _Queue())

    await maintenance.refresh_queue_depth()

    assert 1 < tracker.max_active <= maintenance.QUEUE_DEPTH_CONCURRENCY
    assert provider_tasks.labels(status="queued")._value.get() == len(tenants)
    assert 355 <= oldest_job_seconds.labels(kind="asr")._value.get() <= 365


@pytest.mark.asyncio
async def test_refresh_queue_depth_handles_no_tenants(monkeypatch) -> None:
    async def tenant_ids():
        return []

    async def unused_scope(tenant_id):
        raise AssertionError("no tenant should be opened")

    monkeypatch.setattr(maintenance, "operational_tenant_ids", tenant_ids)
    monkeypatch.setattr(maintenance, "session_scope", unused_scope)
    monkeypatch.setattr(maintenance.queue, "get_queue", lambda: _Queue())

    await maintenance.refresh_queue_depth()

    assert provider_tasks.labels(status="queued")._value.get() == 0
    assert oldest_job_seconds.labels(kind="asr")._value.get() == 0
