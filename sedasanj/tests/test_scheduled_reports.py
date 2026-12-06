import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql

from app import deps
from app.errors import ApiError, install_error_handlers
from app.models import ScheduledReport, ScheduledReportRun, Tenant
from app.routers import assistant
from app.routers import scheduled_reports as api
from app.services import assistant_agent, knowledge
from app.services import scheduled_reports as reports


class Result:
    def __init__(self, value=None):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalar_one(self):
        return self.value

    def scalars(self):
        return self

    def all(self):
        return self.value


@pytest.mark.parametrize(
    "after,expected",
    [
        (datetime(2026, 10, 17, 5, 29, tzinfo=UTC), datetime(2026, 10, 17, 5, 30, tzinfo=UTC)),
        (datetime(2026, 10, 17, 5, 30, tzinfo=UTC), datetime(2026, 10, 17, 14, 30, tzinfo=UTC)),
        (datetime(2026, 10, 17, 18, tzinfo=UTC), datetime(2026, 10, 18, 5, 30, tzinfo=UTC)),
    ],
)
def test_fixed_hours_respect_organization_timezone_and_are_strictly_future(after, expected):
    report = SimpleNamespace(schedule_mode="fixed", fixed_hours=[9, 18])
    assert reports.next_run_at(report, after, "Asia/Tehran") == expected


def test_interval_and_dst_missing_hour():
    now = datetime(2026, 10, 17, 10, tzinfo=UTC)
    report = SimpleNamespace(schedule_mode="interval", interval_hours=6)
    assert reports.next_run_at(report, now, "Asia/Tehran") == now + timedelta(hours=6)
    report = SimpleNamespace(schedule_mode="fixed", fixed_hours=[2])
    # 02:00 does not exist in New York on March 8, 2026.
    assert reports.next_run_at(
        report, datetime(2026, 3, 8, 6, tzinfo=UTC), "America/New_York"
    ) == datetime(2026, 3, 9, 6, tzinfo=UTC)


def test_fixed_hour_runs_once_when_dst_repeats_local_hour():
    report = SimpleNamespace(schedule_mode="fixed", fixed_hours=[1])
    assert reports.next_run_at(
        report, datetime(2026, 11, 1, 5, 30, tzinfo=UTC), "America/New_York"
    ) == datetime(2026, 11, 2, 6, tzinfo=UTC)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "   "},
        {"instructions": " "},
        {"interval_hours": 0},
        {"schedule_mode": "fixed", "interval_hours": None, "fixed_hours": []},
        {"schedule_mode": "fixed", "interval_hours": None, "fixed_hours": [24]},
        {"schedule_mode": "fixed", "interval_hours": None, "fixed_hours": [9, 9]},
        {"max_retries": 4},
        {"retry_base_minutes": 0},
        {"fixed_hours": [9]},
    ],
)
def test_invalid_report_configuration(changes):
    with pytest.raises(ValidationError):
        api.ReportInput.model_validate({"name": "Report", "instructions": "Criteria", **changes})


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "", None),
        ("POST", "", {"name": "Report", "instructions": "Criteria"}),
        ("PUT", f"/{uuid4()}", {"name": "Report", "instructions": "Criteria"}),
        ("DELETE", f"/{uuid4()}", None),
        ("POST", f"/{uuid4()}/run", {"idempotency_key": str(uuid4())}),
        ("GET", "/runs", None),
        ("GET", f"/runs/{uuid4()}", None),
        ("DELETE", f"/runs/{uuid4()}", None),
        ("POST", f"/runs/{uuid4()}/reanalyze", {"idempotency_key": str(uuid4())}),
        ("GET", f"/runs/{uuid4()}/pdf", None),
        ("GET", f"/runs/{uuid4()}/deliveries", None),
        ("POST", f"/runs/{uuid4()}/deliveries/{uuid4()}/retry", None),
    ],
)
@pytest.mark.parametrize("role", ["operator", "viewer"])
async def test_every_endpoint_rejects_non_managers(method, path, body, role):
    app = FastAPI()
    app.include_router(api.router)
    install_error_handlers(app)
    app.dependency_overrides[deps.current_user] = lambda: deps.Principal(
        "user", uuid4(), uuid4(), role
    )

    async def forbidden_session():
        raise AssertionError("non-manager must not enter tenant session")

    app.dependency_overrides[deps.tenant_session] = forbidden_session
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.request(method, "/v1/scheduled-reports" + path, json=body)
    assert response.status_code == 403


def test_delivery_config_is_fused_into_the_save_and_the_reload():
    """The panel's `delivery` document survives both directions of the form, unaltered.

    A save that silently dropped it would leave a report that looks configured and sends nothing;
    a reload that renamed `link_id` would make the form forget every checked chat on edit.
    """
    link_id = uuid4()
    body = {
        "name": "Report",
        "instructions": "Criteria",
        "delivery": {
            "channels": [
                {"kind": "link", "link_id": str(link_id)},
                {"kind": "role", "platform": "bale", "role": "operator"},
            ],
            "formats": ["markdown", "pdf"],
            "send_on": "error",
            "send_hour": 8,
            "digest_on_failure": False,
        },
    }
    parsed = api.ReportInput.model_validate(body)
    assert parsed.delivery.formats == ["markdown", "pdf"]  # order is the form's, deduped
    assert parsed.delivery.wants_success() is False
    assert parsed.delivery.wants_failure() is False  # the digest toggle is off
    out = api.ReportOut.model_validate(
        SimpleNamespace(
            **parsed.model_dump(),
            id=uuid4(),
            next_run_at=None,
            archived_at=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    )
    dumped = out.model_dump(mode="json")["delivery"]
    assert dumped["channels"][0]["link_id"] == str(link_id)
    assert dumped["send_hour"] == 8


async def test_saving_a_report_with_a_linked_chat_writes_json_not_a_uuid(monkeypatch):
    """Regression: saving a report that names a linked chat failed with a 500.

    `ReportInput.delivery.model_dump()` keeps `link_id` as a `UUID` object, and the JSONB column's
    serializer rejects it ("Object of type UUID is not JSON serializable") — so `POST`/`PUT` blew
    up before the row existed and the panel showed an internal server error.
    """
    tenant_id, link_id = uuid4(), uuid4()
    added: list[ScheduledReport] = []

    class Session:
        async def get(self, model, key):
            return SimpleNamespace(id=key, timezone="Asia/Tehran")

        async def execute(self, query):
            return Result([(link_id,)])  # the named link belongs to this tenant

        def add(self, row):
            added.append(row)

        async def flush(self):
            json.dumps(added[0].delivery)  # what the JSONB serializer does

    async def no_audit(*args, **kwargs):
        return None

    monkeypatch.setattr(api.audit, "record", no_audit)
    payload = api.ReportInput.model_validate(
        {
            "name": "Report",
            "instructions": "Criteria",
            "enabled": False,
            "delivery": {
                "channels": [{"kind": "link", "link_id": str(link_id)}],
                "formats": ["pdf"],
            },
        }
    )
    await api.add_report(
        payload,
        SimpleNamespace(client=None),
        deps.Principal("user", uuid4(), tenant_id, "org_admin"),
        Session(),
    )

    assert added[0].delivery["channels"][0]["link_id"] == str(link_id)
    # The same shape `DeliveryConfig.parse` must be able to re-validate on the next run.
    assert api.DeliveryConfig.parse(added[0].delivery).channels[0].link_id == link_id


async def test_editing_a_report_with_a_linked_chat_writes_json_not_a_uuid(monkeypatch):
    """The `PUT` path shares the bug and the fix: it must persist the same JSON shape."""
    tenant_id, link_id = uuid4(), uuid4()
    row = SimpleNamespace(
        id=uuid4(),
        archived_at=None,
        enabled=False,
        next_run_at=None,
        schedule_mode="interval",
        interval_hours=24,
        fixed_hours=[],
        delivery={},
        updated_at=None,
    )

    class Session:
        async def get(self, model, key):
            return SimpleNamespace(id=key, timezone="Asia/Tehran")

        async def execute(self, query):
            return Result([(link_id,)])

    async def no_audit(*args, **kwargs):
        return None

    async def existing(*args, **kwargs):
        return row

    monkeypatch.setattr(api.audit, "record", no_audit)
    monkeypatch.setattr(api, "get_report", existing)
    payload = api.ReportInput.model_validate(
        {
            "name": "Report",
            "instructions": "Criteria",
            "enabled": False,
            "delivery": {
                "channels": [{"kind": "link", "link_id": str(link_id)}],
                "formats": ["pdf"],
            },
        }
    )
    await api.edit_report(
        uuid4(),
        payload,
        SimpleNamespace(client=None),
        deps.Principal("user", uuid4(), tenant_id, "org_admin"),
        Session(),
    )

    json.dumps(row.delivery)
    assert row.delivery["channels"][0]["link_id"] == str(link_id)


async def test_a_stale_link_id_is_a_422_not_a_silent_delivery():
    """A link id from another organization must be refused when the report is saved."""

    class Session:
        async def execute(self, query):
            return Result([])  # this tenant has none of the named links

    delivery = api.DeliveryConfig.model_validate(
        {"channels": [{"kind": "link", "link_id": str(uuid4())}], "formats": ["pdf"]}
    )
    with pytest.raises(ApiError) as error:
        await api._check_delivery_links(Session(), uuid4(), delivery)
    assert error.value.code == "invalid_request"
    assert "ربات‌های پیام‌رسان" in error.value.message


async def test_other_organization_report_is_not_found():
    tenant, report = uuid4(), uuid4()

    class Session:
        async def execute(self, query):
            params = query.compile().params
            assert tenant in params.values() and report in params.values()
            return Result(None)

    with pytest.raises(ApiError) as error:
        await api.get_report(Session(), tenant, report, lock=True)
    assert error.value.code == "not_found"


async def test_manual_execution_preserves_schedule_and_snapshots_every_active_memory(monkeypatch):
    now = datetime.now(UTC)
    row = ScheduledReport(
        id=uuid4(),
        tenant_id=uuid4(),
        name="Report",
        instructions="Criteria",
        window_start=now - timedelta(hours=6),
        next_run_at=now + timedelta(hours=6),
    )
    memories = [
        SimpleNamespace(
            id=uuid4(),
            version=i,
            title="Rule",
            category="policies",
            content=f"Rule {i}",
            structured_payload={},
            applies_to=[scope],
        )
        for i, scope in enumerate(["analysis", "scoring", "assistant", "correction"])
    ]
    staged = AsyncMock()
    monkeypatch.setattr(reports.outbox, "stage", staged)

    class Session:
        async def execute(self, query):
            params = query.compile().params
            assert row.tenant_id in params.values()
            assert "active" in params.values()
            return Result(memories)

        def add(self, run):
            self.run = run
            run.id = uuid4()

        async def flush(self):
            pass

    session = Session()
    next_at = row.next_run_at
    run = await reports.create_run(session, row, now, "Asia/Tehran", "manual", str(uuid4()))
    assert run.from_date == row.window_start
    assert run.to_date == now
    assert row.next_run_at == next_at
    assert {m["applies_to"][0] for m in run.memory_snapshot} == {
        "analysis",
        "scoring",
        "assistant",
        "correction",
    }
    assert staged.await_args.kwargs["payload"]["tenant_id"] == str(row.tenant_id)
    assert staged.await_args.kwargs["payload"]["run_id"] == str(run.id)


@pytest.mark.parametrize("retrieve", ["vector_call_context", "vector_transcript_context"])
async def test_vector_time_bounds_are_applied_before_ranking(monkeypatch, retrieve):
    start, end, tenant = (
        datetime(2026, 10, 17, tzinfo=UTC),
        datetime(2026, 10, 18, tzinfo=UTC),
        uuid4(),
    )
    monkeypatch.setattr(knowledge, "embed", AsyncMock(return_value=([0.1, 0.2], "model")))

    class Session:
        async def execute(self, query, params):
            sql = str(query)
            assert "c.started_at >= :from_date" in sql
            assert "c.started_at < :to_date" in sql
            assert sql.index("c.started_at <") < sql.index("ORDER BY")
            assert params["tenant_id"] == tenant
            assert params["from_date"] == start and params["to_date"] == end
            return []

    assert (
        await getattr(knowledge, retrieve)(
            Session(), tenant, "criteria", 20, None, from_date=start, to_date=end
        )
        == []
    )


@pytest.mark.parametrize("fail", [False, True])
async def test_worker_persists_success_failure_and_does_not_regenerate_completed_run(
    monkeypatch, fail
):
    tenant, admin, call = uuid4(), uuid4(), uuid4()
    now = datetime.now(UTC)
    run = ScheduledReportRun(
        id=uuid4(),
        tenant_id=tenant,
        report_id=uuid4(),
        name="Report",
        instructions="Criteria",
        status="queued",
        attempt_count=0,
        max_retries=3,
        retry_base_minutes=5,
        from_date=now - timedelta(hours=6),
        to_date=now,
        timezone="Asia/Tehran",
        trigger="scheduled",
        memory_snapshot=[
            {
                "title": "Analysis-only memory",
                "content": "Important rule",
                "applies_to": ["analysis"],
            }
        ],
        sources=[],
        coverage={},
    )
    usage = SimpleNamespace(id=uuid4(), status="reserved", model=None)

    report_row = SimpleNamespace(window_start=now - timedelta(hours=6), updated_at=now)

    class Session:
        async def execute(self, statement, params=None):
            sql = str(statement)
            if sql.startswith("UPDATE"):
                return Result()
            if "FROM scheduled_report_runs" in sql:
                assert tenant in statement.compile().params.values()
                return Result(run)
            if "FROM scheduled_reports" in sql:
                return Result(report_row)
            if "FROM users" in sql:
                return Result(SimpleNamespace(id=admin))
            if "FROM calls" in sql:
                return Result(3)
            if "FROM call_knowledge" in sql:
                return Result(1)
            raise AssertionError(sql)

        async def get(self, model, key):
            return SimpleNamespace(status="active") if model is Tenant else usage

    @asynccontextmanager
    async def scope(tenant_id=None, **kwargs):
        assert tenant_id == tenant or (tenant_id is None and kwargs.get("staff"))
        yield Session()

    monkeypatch.setattr(reports, "session_scope", scope)
    monkeypatch.setattr(
        assistant,
        "_reserve_assistant_usage",
        AsyncMock(return_value=(SimpleNamespace(assistant_model="model"), usage)),
    )
    monkeypatch.setattr(
        reports,
        "effective_models",
        AsyncMock(
            return_value={"assistant_provider": "aiservice", "assistant_max_tool_calls": "4"}
        ),
    )
    monkeypatch.setattr(reports, "resolve_provider_settings", AsyncMock())
    monkeypatch.setattr(
        reports.knowledge,
        "vector_call_context",
        AsyncMock(return_value=[{"call_id": call, "summary": "Evidence"}]),
    )
    monkeypatch.setattr(reports.knowledge, "vector_transcript_context", AsyncMock(return_value=[]))
    tool = AsyncMock(return_value={"count": 3, "items": [], "call_types": {"answered": 3}})
    monkeypatch.setattr(reports, "_tool", tool)
    monkeypatch.setattr(
        reports.assistant_agent, "plan", AsyncMock(return_value=assistant_agent.AgentPlan(None, []))
    )
    client = SimpleNamespace(
        complete=AsyncMock(
            side_effect=RuntimeError("provider failed") if fail else None,
            return_value=f"# کیفیت پاسخ‌گویی به مشتریان\n\nگزارش {call}\n"
            f'<call-sources>["{call}"]</call-sources>',
        ),
        close=AsyncMock(),
    )
    monkeypatch.setattr(reports, "build_client", lambda *args, **kwargs: client)
    staged_retry = AsyncMock()
    monkeypatch.setattr(reports.outbox, "stage", staged_retry)
    payload = {"tenant_id": str(tenant), "run_id": str(run.id)}
    assert await reports.generate_scheduled_report({}, payload) == (
        "queued" if fail else "succeeded"
    )
    assert run.status == ("queued" if fail else "succeeded")
    assert usage.status == ("failed" if fail else "succeeded")
    if fail:
        assert run.error_detail and run.content is None
        assert run.attempt_count == 1
        assert run.next_attempt_at is not None
        staged_retry.assert_awaited_once()
        assert report_row.window_start < run.to_date
    else:
        assert run.title == "کیفیت پاسخ‌گویی به مشتریان"
        assert run.content.startswith(f"گزارش [مشاهده تماس](/calls/{call})")
        assert run.charts[0]["data"] == [{"label": "answered", "value": 3}]
        assert "ایندکس وکتوری" in run.content
        assert run.sources == [{"call_id": str(call)}]
        assert "Important rule" in client.complete.await_args.args[1]
        assert run.coverage["calls"] == 3
        assert report_row.window_start == run.to_date
        assert (
            tool.await_args_list[0].args[2]["to_date"]
            == (now - timedelta(microseconds=1)).isoformat()
        )
    assert await reports.generate_scheduled_report({}, payload) == (
        "not due" if fail else "skipped"
    )
    assert client.complete.await_count == 1


async def test_scheduler_preserves_uncovered_window_and_skips_active_execution(monkeypatch):
    tenant = uuid4()
    before = datetime.now(UTC) - timedelta(hours=12)
    row = ScheduledReport(
        id=uuid4(),
        tenant_id=tenant,
        name="Report",
        instructions="Criteria",
        enabled=True,
        schedule_mode="interval",
        interval_hours=6,
        fixed_hours=[],
        window_start=before,
        next_run_at=before + timedelta(hours=6),
    )
    active = False

    class Session:
        async def get(self, model, key):
            return SimpleNamespace(status="active", timezone="Asia/Tehran")

        async def execute(self, query):
            sql = str(query.compile(dialect=postgresql.dialect()))
            if sql.startswith("UPDATE"):
                return Result()
            if "FROM scheduled_reports" in sql:
                assert "SKIP LOCKED" in sql
                assert tenant in query.compile().params.values()
                return Result([row])
            return Result(uuid4() if active else None)

    @asynccontextmanager
    async def scope(*args, **kwargs):
        yield Session()

    monkeypatch.setattr(reports, "operational_tenant_ids", AsyncMock(return_value=[tenant]))
    monkeypatch.setattr(reports, "session_scope", scope)
    create = AsyncMock()
    monkeypatch.setattr(reports, "create_run", create)
    assert await reports.schedule_due_reports() == 1
    assert create.await_args.args[1].window_start == before
    assert create.await_args.args[2] > before
    assert create.await_args.args[1] == row
    assert row.window_start == before
    assert row.next_run_at > row.window_start
    assert (row.next_run_at - before) % timedelta(hours=6) == timedelta(0)
    cursor = row.window_start
    active = True
    assert await reports.schedule_due_reports() == 0
    assert create.await_count == 1
    assert row.window_start == cursor


@pytest.mark.parametrize("attempt,delay", [(1, 5), (2, 15), (3, 45)])
async def test_retry_backoff_is_bounded_and_reuses_the_same_run(monkeypatch, attempt, delay):
    run = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        usage_id=None,
        attempt_count=attempt,
        max_retries=3,
        retry_base_minutes=5,
        status="running",
        started_at=datetime.now(UTC),
    )
    session = SimpleNamespace()
    staged = AsyncMock()
    monkeypatch.setattr(reports.outbox, "stage", staged)
    now = datetime.now(UTC)

    assert await reports._record_failure(session, run, RuntimeError("provider timeout"), now)
    assert run.status == "queued"
    assert run.next_attempt_at == now + timedelta(minutes=delay)
    assert staged.await_args.kwargs["payload"]["run_id"] == str(run.id)


async def test_permanent_quota_failure_is_not_retried(monkeypatch):
    run = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        usage_id=None,
        attempt_count=1,
        max_retries=3,
        retry_base_minutes=5,
        status="running",
        started_at=datetime.now(UTC),
    )
    staged = AsyncMock()
    monkeypatch.setattr(reports.outbox, "stage", staged)

    assert not await reports._record_failure(
        SimpleNamespace(), run, ApiError("quota_exceeded", "quota exhausted"), datetime.now(UTC)
    )
    assert run.status == "failed"
    assert run.error_code == "quota_exceeded"
    staged.assert_not_awaited()


async def test_only_the_terminal_failure_stages_a_digest(monkeypatch):
    """The hook's whole point: a report that fails twice then succeeds sends one notice, the last.

    `stage_for_run` is stubbed rather than exercised — `test_report_delivery.py` covers what it
    writes — so this pins *when* it is called and nothing else.
    """
    outcomes: list[tuple[object, str]] = []

    async def stage(_session, run, outcome):
        outcomes.append((run, outcome))
        return 1

    monkeypatch.setattr(reports.report_delivery, "stage_for_run", stage)
    monkeypatch.setattr(reports.outbox, "stage", AsyncMock())

    retryable = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        usage_id=None,
        attempt_count=1,
        max_retries=3,
        retry_base_minutes=5,
        status="running",
        started_at=datetime.now(UTC),
    )
    assert await reports._record_failure(
        SimpleNamespace(), retryable, RuntimeError("provider timeout"), datetime.now(UTC)
    )
    assert retryable.status == "queued"
    assert outcomes == []

    terminal = SimpleNamespace(**{**vars(retryable), "attempt_count": 5})
    assert not await reports._record_failure(
        SimpleNamespace(), terminal, RuntimeError("provider timeout"), datetime.now(UTC)
    )
    assert terminal.status == "failed"
    assert outcomes and outcomes[0][1] == "error"


async def test_failure_from_old_attempt_cannot_replace_new_attempt(monkeypatch):
    tenant_id, run_id = uuid4(), uuid4()
    run = ScheduledReportRun(
        id=run_id,
        tenant_id=tenant_id,
        status="queued",
        attempt_count=0,
        max_retries=3,
        retry_base_minutes=5,
    )

    class Session:
        async def execute(self, statement):
            return Result(run)

        async def get(self, model, key):
            run.attempt_count = 2
            raise RuntimeError("old worker failed after a new attempt started")

    @asynccontextmanager
    async def scope(_tenant_id):
        yield Session()

    staged = AsyncMock()
    monkeypatch.setattr(reports, "session_scope", scope)
    monkeypatch.setattr(reports.outbox, "stage", staged)
    assert (
        await reports.generate_scheduled_report(
            {}, {"tenant_id": str(tenant_id), "run_id": str(run_id)}
        )
        == "superseded"
    )
    assert run.status == "running"
    assert run.attempt_count == 2
    staged.assert_not_awaited()


async def test_manual_idempotency_returns_existing_run_without_new_job(monkeypatch):
    tenant, user, report_id, key = uuid4(), uuid4(), uuid4(), uuid4()
    existing = SimpleNamespace(id=uuid4())
    monkeypatch.setattr(api, "get_report", AsyncMock(return_value=SimpleNamespace(id=report_id)))
    create = AsyncMock()
    monkeypatch.setattr(api, "create_run", create)
    session = SimpleNamespace(execute=AsyncMock(return_value=Result(existing)))
    principal = deps.Principal("user", user, tenant, "org_admin")
    assert (
        await api.run_now(report_id, api.RunRequest(idempotency_key=key), None, principal, session)
        is existing
    )
    create.assert_not_awaited()


async def test_pause_resume_and_criteria_edits_preserve_existing_execution_snapshot(monkeypatch):
    tenant, user = uuid4(), uuid4()
    now = datetime.now(UTC)
    row = ScheduledReport(
        id=uuid4(),
        tenant_id=tenant,
        name="Report",
        instructions="Old criteria",
        enabled=True,
        schedule_mode="interval",
        interval_hours=6,
        fixed_hours=[],
        window_start=now - timedelta(hours=6),
        next_run_at=now + timedelta(hours=6),
    )
    run = ScheduledReportRun(instructions=row.instructions)
    window_cursor = row.window_start
    monkeypatch.setattr(api, "get_report", AsyncMock(return_value=row))
    monkeypatch.setattr(api.audit, "record", AsyncMock())
    monkeypatch.setattr(api, "client_ip", lambda request: None)
    principal = deps.Principal("user", user, tenant, "org_admin")
    session = SimpleNamespace(get=AsyncMock(return_value=SimpleNamespace(timezone="Asia/Tehran")))
    payload = api.ReportInput(
        name="Report", instructions="New criteria", interval_hours=6, enabled=False
    )
    await api.edit_report(row.id, payload, None, principal, session)
    assert row.next_run_at is None and not row.enabled
    assert run.instructions == "Old criteria"
    payload.enabled = True
    await api.edit_report(row.id, payload, None, principal, session)
    assert row.enabled and row.next_run_at > now
    assert row.window_start == window_cursor


async def test_create_run_accepts_an_explicit_window_start(monkeypatch):
    now = datetime.now(UTC)
    row = ScheduledReport(
        id=uuid4(),
        tenant_id=uuid4(),
        name="Report",
        instructions="Criteria",
        window_start=now - timedelta(hours=1),
    )
    monkeypatch.setattr(reports.outbox, "stage", AsyncMock())

    class Session:
        async def execute(self, query):
            return Result([])

        def add(self, run):
            self.run = run
            run.id = uuid4()

        async def flush(self):
            pass

    start = now - timedelta(days=9)
    run = await reports.create_run(
        Session(), row, now, "Asia/Tehran", "manual", str(uuid4()), None, from_date=start
    )
    assert run.from_date == start
    assert run.to_date == now


async def test_reanalyze_reuses_source_window_with_current_criteria(monkeypatch):
    tenant, user = uuid4(), uuid4()
    now = datetime.now(UTC)
    source = SimpleNamespace(
        id=uuid4(),
        report_id=uuid4(),
        from_date=now - timedelta(days=2),
        to_date=now - timedelta(days=1),
        timezone="Asia/Tehran",
        status="failed",
    )
    report = SimpleNamespace(id=source.report_id, name="Current", instructions="Current criteria")
    created = SimpleNamespace(id=uuid4())
    monkeypatch.setattr(api, "load_run", AsyncMock(return_value=source))
    monkeypatch.setattr(api, "get_report", AsyncMock(return_value=report))
    create = AsyncMock(return_value=created)
    monkeypatch.setattr(api, "create_run", create)
    record = AsyncMock()
    monkeypatch.setattr(api.audit, "record", record)
    monkeypatch.setattr(api, "client_ip", lambda request: None)
    session = SimpleNamespace(execute=AsyncMock(return_value=Result(None)))
    principal = deps.Principal("user", user, tenant, "org_admin")
    key = uuid4()

    assert (
        await api.reanalyze_run(
            source.id, api.RunRequest(idempotency_key=key), None, principal, session
        )
        is created
    )
    called = create.await_args
    assert called.args[1] is report
    assert called.args[2] == source.to_date
    assert called.args[3] == "Asia/Tehran"
    assert called.args[4] == "manual"
    assert called.args[5] == str(key)
    assert called.kwargs["from_date"] == source.from_date
    assert record.await_args.kwargs["action"] == "scheduled_report.run.reanalyze"


async def test_reanalyze_idempotency_returns_existing_run_without_queueing(monkeypatch):
    tenant, user = uuid4(), uuid4()
    existing = SimpleNamespace(id=uuid4())
    monkeypatch.setattr(
        api, "load_run", AsyncMock(return_value=SimpleNamespace(id=uuid4(), report_id=uuid4()))
    )
    create = AsyncMock()
    monkeypatch.setattr(api, "create_run", create)
    session = SimpleNamespace(execute=AsyncMock(return_value=Result(existing)))
    principal = deps.Principal("user", user, tenant, "org_admin")

    assert (
        await api.reanalyze_run(
            uuid4(), api.RunRequest(idempotency_key=uuid4()), None, principal, session
        )
        is existing
    )
    create.assert_not_awaited()


@pytest.mark.parametrize("status,deleted", [("running", False), ("succeeded", True)])
async def test_delete_run_removes_only_finished_reports(monkeypatch, status, deleted):
    tenant, user, run_id = uuid4(), uuid4(), uuid4()
    row = SimpleNamespace(id=run_id, report_id=uuid4(), status=status)
    monkeypatch.setattr(api, "load_run", AsyncMock(return_value=row))
    record = AsyncMock()
    monkeypatch.setattr(api.audit, "record", record)
    monkeypatch.setattr(api, "client_ip", lambda request: None)
    session = SimpleNamespace(delete=AsyncMock())
    principal = deps.Principal("user", user, tenant, "org_admin")

    if deleted:
        await api.delete_run(run_id, None, principal, session)
        session.delete.assert_awaited_once_with(row)
        assert record.await_args.kwargs["action"] == "scheduled_report.run.delete"
    else:
        with pytest.raises(ApiError) as error:
            await api.delete_run(run_id, None, principal, session)
        assert error.value.code == "conflict"
        session.delete.assert_not_awaited()


async def test_shared_run_is_readable_without_login_and_rejects_invalid_links(monkeypatch):
    app = FastAPI()
    app.include_router(api.router)
    install_error_handlers(app)
    tenant_id, run_id = uuid4(), uuid4()
    run = SimpleNamespace(
        name="Daily",
        title="Call report",
        from_date=datetime(2026, 12, 5, tzinfo=UTC),
        to_date=datetime(2026, 12, 6, tzinfo=UTC),
        timezone="Asia/Tehran",
        instructions="Count calls",
        content="## Full report",
        charts=[{"type": "bar"}],
        coverage={"calls": 4, "internal": "not public"},
        sources=[{"call_id": str(uuid4())}],
        memory_snapshot=[{"content": "not public"}],
    )
    get = AsyncMock(return_value=SimpleNamespace(status="active"))
    execute = AsyncMock(return_value=Result(run))

    @asynccontextmanager
    async def tenant_session(lookup_id):
        assert lookup_id == tenant_id
        yield SimpleNamespace(get=get, execute=execute)

    monkeypatch.setattr(api, "session_scope", tenant_session)
    monkeypatch.setattr(api.ratelimit, "enforce", AsyncMock())
    token = "".join(api.report_share.parts(tenant_id, run_id))[1:]
    wrong_token = ("B" if token[0] == "A" else "A") + token[1:]
    path = "/v1/scheduled-reports/shared"
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        for invalid in ("", str(run_id), wrong_token):
            response = await client.get(path, headers={"X-Report-Share": invalid})
            assert response.status_code == 404
            assert response.json()["error"]["code"] == "scheduled_report_link_unavailable"
        execute.assert_not_awaited()

        response = await client.get(path, headers={"X-Report-Share": token})
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["x-robots-tag"] == "noindex, nofollow"
        data = response.json()
        assert data["content"] == run.content
        assert data["charts"] == run.charts
        assert data["coverage"]["calls"] == 4
        assert data["source_count"] == 1
        assert "internal" not in data["coverage"]
        assert not {"memory_snapshot", "sources", "id", "model", "report_id"} & data.keys()
        filters = execute.call_args.args[0].compile().params.values()
        assert {tenant_id, run_id, "succeeded"} <= set(filters)

        execute.return_value = Result()
        assert (await client.get(path, headers={"X-Report-Share": token})).status_code == 404
        assert (await client.patch(path, headers={"X-Report-Share": token})).status_code == 405
