from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID, uuid4

import pytest

from app import db


@pytest.mark.asyncio
async def test_cached_tenant_route_still_checks_current_maintenance_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tenant = uuid4()
    monkeypatch.setitem(db._tenant_engines, tenant, (object(), (None, None, None, None)))

    class Result:
        def one_or_none(self) -> tuple[None, None, None, None, str, str, str]:
            return (None, None, None, None, "maintenance", "maintenance_readonly", "sedasanj")

    class Control:
        async def execute(self, *_: Any) -> Result:
            return Result()

    with pytest.raises(db.TenantDatabaseUnavailable, match="maintenance"):
        await db._tenant_engine(Control(), tenant)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_legacy_lookup_skips_unavailable_database_but_reports_uncertain_miss(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unavailable, ready = uuid4(), uuid4()
    expected_call = uuid4()

    class Session:
        async def scalar(self, _: Any, bindings: dict[str, UUID]) -> int | None:
            return 1 if bindings["id"] == expected_call else None

    @asynccontextmanager
    async def session_scope(tenant: UUID):
        if tenant == unavailable:
            raise db.TenantDatabaseUnavailable(tenant, "connection")
        yield Session()

    async def tenants() -> list[UUID]:
        return [unavailable, ready]

    monkeypatch.setattr(db, "session_scope", session_scope)
    monkeypatch.setattr(db, "routable_tenant_ids", tenants)
    assert await db.resolve_tenant_for_call(expected_call) == ready
    with pytest.raises(db.TenantDatabaseUnavailable):
        await db.resolve_tenant_for_call(uuid4())
