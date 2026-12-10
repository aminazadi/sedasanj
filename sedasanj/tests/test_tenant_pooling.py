from __future__ import annotations

import asyncio
from collections import OrderedDict
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy.pool import QueuePool

from app import db


def _tenant_settings(**overrides: Any) -> SimpleNamespace:
    values: dict[str, Any] = {
        "tenant_database_engine_pool_size": 2,
        "tenant_database_max_pools": 20,
        "tenant_database_pool_timeout_seconds": 10.0,
        "tenant_database_pool_idle_seconds": 900,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.mark.asyncio
async def test_eviction_skips_engines_with_checked_out_connections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakePool(QueuePool):
        def __init__(self, checked_out: int) -> None:
            self._fake_checked_out = checked_out

        def checkedout(self) -> int:
            return self._fake_checked_out

    class Engine:
        def __init__(self, pool: QueuePool) -> None:
            self.pool = pool
            self.disposed = False

        async def dispose(self) -> None:
            self.disposed = True

    busy_tenant, idle_tenant = uuid4(), uuid4()
    busy, idle = Engine(FakePool(1)), Engine(FakePool(0))
    engines: OrderedDict[UUID, tuple[Any, tuple[Any, ...]]] = OrderedDict()
    engines[busy_tenant] = (busy, (None, None, None, None))
    engines[idle_tenant] = (idle, (None, None, None, None))
    monkeypatch.setattr(db, "_tenant_engines", engines)
    monkeypatch.setattr(db, "get_settings", lambda: _tenant_settings(tenant_database_max_pools=1))

    await db._evict_tenant_engines()

    assert list(db._tenant_engines) == [busy_tenant]
    assert not busy.disposed
    assert idle.disposed


@pytest.mark.asyncio
async def test_tenant_slots_are_capped_per_tenant(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "_tenant_slots_by_tenant", {})
    monkeypatch.setattr(db, "get_settings", lambda: _tenant_settings())
    first, second = uuid4(), uuid4()

    slots = db._tenant_slots(first)
    assert slots is db._tenant_slots(first)
    assert slots is not db._tenant_slots(second)

    await slots.acquire()
    await slots.acquire()
    with pytest.raises(db.TenantDatabaseUnavailable, match="capacity"):
        await db._acquire_slot(first, slots, 0.01)
    slots.release()
    slots.release()


@pytest.mark.asyncio
async def test_engine_creation_is_single_flight(monkeypatch: pytest.MonkeyPatch) -> None:
    tenant = uuid4()
    encrypted = "encrypted-dsn"
    revision = "rev-1"
    connects: list[str] = []

    class Scalars:
        def all(self) -> list[UUID]:
            return [tenant]

    class Connection:
        async def scalars(self, _: Any) -> Scalars:
            return Scalars()

        async def scalar(self, _: Any) -> str:
            return revision

    class Connect:
        async def __aenter__(self) -> Connection:
            connects.append("connect")
            await asyncio.sleep(0.01)
            return Connection()

        async def __aexit__(self, *exc: Any) -> bool:
            return False

    class Engine:
        def __init__(self) -> None:
            self.pool = SimpleNamespace(checkedout=lambda: 0)

        def connect(self) -> Connect:
            return Connect()

        async def dispose(self) -> None:
            return None

    row = (encrypted, revision, None, None, "ready", "active", "sedasanj")

    class Result:
        def one_or_none(self) -> tuple[Any, ...]:
            return row

    class Control:
        async def execute(self, *_: Any, **__: Any) -> Result:
            return Result()

    def fake_create_engine(_: str, **__: Any) -> Engine:
        return Engine()

    async def no_op_age(_: Any) -> None:
        return None

    monkeypatch.setattr(db, "_tenant_engines", OrderedDict())
    monkeypatch.setattr(db, "_tenant_engine_locks", {})
    monkeypatch.setattr(db, "get_settings", lambda: _tenant_settings())
    monkeypatch.setattr(db, "create_async_engine", fake_create_engine)
    monkeypatch.setattr(db, "decrypt_dsn", lambda _: "postgresql+asyncpg://fake")
    monkeypatch.setattr(db, "assert_age_ready", no_op_age)

    control = Control()
    first, second = await asyncio.gather(
        db._tenant_engine(control, tenant),  # type: ignore[arg-type]
        db._tenant_engine(control, tenant),  # type: ignore[arg-type]
    )

    assert first is second
    assert connects == ["connect"]
