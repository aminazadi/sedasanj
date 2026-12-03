"""Bulk requeue endpoint and jobs-list tenant visibility (B5/B6)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.errors import ApiError
from app.models import Job
from app.routers import admin
from app.schemas import JobsRequeueBulk

SUSPENDED_REASON = "تنانت غیرفعال است؛ ابتدا وضعیت تنانت را فعال کنید."


class _RowsResult:
    def __init__(self, rows: list[object]) -> None:
        self._rows = rows

    def scalars(self) -> _RowsResult:
        return self

    def all(self) -> list[object]:
        return self._rows

    def scalar_one(self) -> object:
        return self._rows[0] if self._rows else 0

    def __iter__(self) -> Any:
        return iter(self._rows)


class FakeControlSession:
    """Staff (control-plane) session: only the Tenant status query runs here."""

    def __init__(self, tenant_rows: list[tuple[UUID, str]]) -> None:
        self.tenant_rows = tenant_rows

    async def execute(self, statement: object) -> _RowsResult:
        return _RowsResult(self.tenant_rows)


class FakeTenantSession:
    """Tenant session serving a fixed sequence of results per execute call."""

    def __init__(self, results: list[list[object]]) -> None:
        self._results = results
        self._calls = 0

    async def execute(self, statement: object) -> _RowsResult:
        rows = self._results[min(self._calls, len(self._results) - 1)]
        self._calls += 1
        return _RowsResult(rows)


def _staff() -> Any:
    return type("S", (), {"id": uuid4()})()


def _patch_common(
    monkeypatch: pytest.MonkeyPatch,
    *,
    tenant_ids: list[UUID],
    jobs_by_tenant: dict[UUID, list[UUID]],
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "requeued": [],
        "dispatched": [],
        "audits": [],
    }

    async def fake_routable_tenant_ids() -> list[UUID]:
        return tenant_ids

    @asynccontextmanager
    async def scope(tenant_id: UUID) -> Any:
        yield FakeTenantSession([jobs_by_tenant.get(tenant_id, [])])

    async def fake_requeue_one(job_id: UUID, tenant_id: UUID, staff: Any, request: Any) -> UUID:
        state["requeued"].append((job_id, tenant_id))
        return uuid4()

    async def fake_dispatch(outbox_id: UUID) -> None:
        state["dispatched"].append(outbox_id)

    async def fake_audit(
        session: object,
        *,
        actor_type: str,
        actor_id: UUID,
        tenant_id: UUID | None,
        action: str,
        payload: dict[str, Any],
        ip: str | None,
    ) -> None:
        state["audits"].append((action, payload))

    monkeypatch.setattr(admin, "routable_tenant_ids", fake_routable_tenant_ids)
    monkeypatch.setattr(admin, "session_scope", scope)
    monkeypatch.setattr(admin, "_requeue_one", fake_requeue_one)
    monkeypatch.setattr(admin.outbox, "dispatch_one", fake_dispatch)
    monkeypatch.setattr(admin.audit, "record", fake_audit)
    monkeypatch.setattr(admin, "client_ip", lambda request: None)
    return state


@pytest.mark.asyncio
async def test_bulk_requeue_requeues_active_and_skips_suspended(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    active, suspended = uuid4(), uuid4()
    jobs_active = [uuid4(), uuid4()]
    job_suspended = uuid4()
    state = _patch_common(
        monkeypatch,
        tenant_ids=[active, suspended],
        jobs_by_tenant={active: jobs_active, suspended: [job_suspended]},
    )
    control = FakeControlSession([(active, "active"), (suspended, "suspended")])

    response = await admin.requeue_jobs_bulk(JobsRequeueBulk(), None, _staff(), control)

    assert response["matched"] == 3
    assert response["requeued"] == [str(jobs_active[0]), str(jobs_active[1])]
    assert response["skipped"] == [{"job_id": str(job_suspended), "reason": SUSPENDED_REASON}]
    assert response["errors"] == []
    assert response["dispatched"] == 2
    assert state["requeued"] == [(jobs_active[0], active), (jobs_active[1], active)]
    assert len(state["dispatched"]) == 2
    action, audit_payload = state["audits"][0]
    assert action == "job.requeue_bulk"
    assert audit_payload["matched"] == 3
    assert audit_payload["requeued"] == 2
    assert audit_payload["skipped"] == 1


@pytest.mark.asyncio
async def test_bulk_requeue_reports_prepare_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tenant = uuid4()
    job_api, job_other = uuid4(), uuid4()
    state = _patch_common(
        monkeypatch,
        tenant_ids=[tenant],
        jobs_by_tenant={tenant: [job_api, job_other]},
    )

    async def failing_requeue_one(job_id: UUID, tenant_id: UUID, staff: Any, request: Any) -> UUID:
        if job_id == job_api:
            raise ApiError(
                "not_found",
                "نسخه تصحیح متن برای این کار پیدا نشد؛ از صفحه تماس پردازش مجدد را بزنید.",
            )
        raise ValueError("boom")

    monkeypatch.setattr(admin, "_requeue_one", failing_requeue_one)
    control = FakeControlSession([(tenant, "active")])

    response = await admin.requeue_jobs_bulk(JobsRequeueBulk(), None, _staff(), control)

    assert response["matched"] == 2
    assert response["requeued"] == []
    assert response["skipped"] == [
        {
            "job_id": str(job_api),
            "reason": "نسخه تصحیح متن برای این کار پیدا نشد؛ از صفحه تماس پردازش مجدد را بزنید.",
        }
    ]
    assert response["errors"] == [
        {"job_id": str(job_other), "reason": "آماده‌سازی مجدد این کار ناموفق بود."}
    ]
    assert response["dispatched"] == 0
    assert state["dispatched"] == []


@pytest.mark.asyncio
async def test_bulk_requeue_rejects_unknown_kind() -> None:
    with pytest.raises(ApiError) as info:
        await admin.requeue_jobs_bulk(
            JobsRequeueBulk(kind="unknown"),
            None,
            _staff(),
            FakeControlSession([]),
        )
    assert info.value.code == "invalid_request"


@pytest.mark.asyncio
async def test_jobs_list_attaches_tenant_status_and_queued_age(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tenant = uuid4()
    now = datetime.now(UTC)
    job = Job(
        id=uuid4(),
        tenant_id=tenant,
        call_id=uuid4(),
        kind="llm",
        status="queued",
        attempt=0,
        queued_at=now - timedelta(hours=3, minutes=5),
        created_at=now - timedelta(hours=3, minutes=5),
        run_after=now - timedelta(hours=3, minutes=5),
    )
    job.started_at = None
    job.provider_submitted_at = None
    job.completed_at = None
    job.error_code = None
    job.error_detail = None

    class CountingTenantSession(FakeTenantSession):
        """First query is the count, the second is the Job page."""

    @asynccontextmanager
    async def scope(tenant_id: UUID) -> Any:
        yield CountingTenantSession([[1], [job]])

    async def fake_routable_tenant_ids() -> list[UUID]:
        return [tenant]

    monkeypatch.setattr(admin, "routable_tenant_ids", fake_routable_tenant_ids)
    monkeypatch.setattr(admin, "session_scope", scope)

    control = FakeControlSession([(tenant, "active")])
    response = await admin.list_jobs(_staff(), control, None, None, 50, 0)

    item = response["items"][0]
    assert item.tenant_status == "active"
    assert item.queued_age_hours == 3
