import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock
from uuid import uuid4
from zipfile import ZipFile

import pytest

from app.errors import ApiError
from app.models import Call, ExportJob
from app.services.export_center import jobs, params, reports
from app.services.export_center.bundle import BundleWriter, safe_name
from app.services.storage import MemoryStorage

TENANT = uuid4()


async def test_history_filters_both_count_and_page_by_tehran_request_date() -> None:
    from app.routers.exports import list_exports

    session = AsyncMock()
    session.scalar.return_value = 0
    session.scalars.return_value = Mock(all=lambda: [])
    principal = Mock(tenant_id=TENANT, role="org_admin")
    await list_exports(
        principal,
        session,
        kind="calls",
        status_filter="failed",
        from_="2026-12-21",
        to="2026-12-21",
    )
    for query in (session.scalar, session.scalars):
        statement = query.await_args.args[0]
        values = statement.compile().params.values()
        assert "calls" in values and "failed" in values
        assert datetime(2026, 12, 20, 20, 30, tzinfo=UTC) in values
        assert datetime(2026, 12, 21, 20, 29, 59, 999999, tzinfo=UTC) in values


async def test_report_search_and_multiselect() -> None:
    job = ExportJob(
        tenant_id=TENANT, options={"requester_role": "org_admin"}, filters={"q": "فروش"}
    )
    session = AsyncMock()
    session.execute.return_value = Mock(mappings=lambda: [])
    assert await reports.search_runs(job, session, 20) == []
    stmt = session.execute.await_args.args[0]
    assert set(stmt.selected_columns.keys()) == {"id", "title", "name", "created_at"}
    assert "%فروش%" in stmt.compile().params.values()
    ids = [uuid4(), uuid4()]
    job.filters = {"run_ids": [str(i) for i in ids]}
    values = reports._statement(job).compile().params.values()
    assert ids in values and TENANT in values and "succeeded" in values
    for invalid in ([], ["bad"], [None], "bad"):
        job.filters = {"run_ids": invalid}
        with pytest.raises(ApiError):
            reports._statement(job)


def test_params_validate_the_json_filter_payload() -> None:
    assert params.mapping(None) == {}
    assert params.mapping({"q": "x"}) == {"q": "x"}
    with pytest.raises(ApiError):
        params.mapping(["not", "a", "mapping"])
    assert params.text({"q": "  hi  "}, "q") == "hi"
    assert params.text({"q": ""}, "q") is None
    assert params.text({}, "q") is None
    with pytest.raises(ApiError):
        params.text({"q": 5}, "q")
    with pytest.raises(ApiError):
        params.text({"q": "x" * 300}, "q")
    assert params.date({"from": "1405/01/01"}, "from") == "1405/01/01"
    assert params.date({}, "from") is None
    assert params.flag({}, "audio") is False
    assert params.flag({"audio": True}, "audio") is True
    with pytest.raises(ApiError):
        params.flag({"audio": "yes"}, "audio")
    assert params.choice({}, "format", ("pdf", "md")) == "pdf"
    assert params.choice({"format": "md"}, "format", ("pdf", "md")) == "md"
    with pytest.raises(ApiError):
        params.choice({"format": "zip"}, "format", ("pdf", "md"))
    assert params.choices({}, "formats", ("md", "pdf")) == ("md", "pdf")
    assert params.choices({"formats": ["pdf"]}, "formats", ("md", "pdf")) == ("pdf",)
    with pytest.raises(ApiError):
        params.choices({"formats": ["docx"]}, "formats", ("md", "pdf"))


def test_safe_name_strips_traversal_and_bounds_length() -> None:
    assert safe_name("../../etc/passwd") == "etc/passwd"
    assert safe_name("/a/./b//c") == "a/b/c"
    assert safe_name("") == "file"
    long = safe_name("x" * 400)
    assert len(long) == 200


async def test_bundle_streams_storage_and_writes_a_manifest(tmp_path) -> None:
    storage = MemoryStorage()
    await storage.put("tenant/call.wav", b"RIFF" * 100)
    path = tmp_path / "bundle.zip"
    with BundleWriter(path, byte_limit=1_000_000) as bundle:
        bundle.add_text("calls.csv", "id\n1\n")
        await bundle.add_storage("audio/1.wav", storage, "tenant/call.wav")
        bundle.add_manifest({"count": 1})
    with ZipFile(path) as archive:
        assert archive.namelist() == ["calls.csv", "audio/1.wav", "manifest.json"]
        assert archive.read("audio/1.wav") == b"RIFF" * 100
        assert json.loads(archive.read("manifest.json")) == {"count": 1}


async def test_bundle_refuses_to_cross_the_byte_limit(tmp_path) -> None:
    storage = MemoryStorage()
    await storage.put("big", b"x" * 2048)
    with (
        pytest.raises(ApiError) as error,
        BundleWriter(tmp_path / "bundle.zip", byte_limit=1024) as bundle,
    ):
        await bundle.add_storage("big.bin", storage, "big")
    assert error.value.code == "export_too_large"


def _job(**overrides: object) -> ExportJob:
    values: dict[str, object] = {
        "id": uuid4(),
        "tenant_id": TENANT,
        "kind": "calls",
        "format": "zip",
        "status": "succeeded",
        "progress_done": 10,
        "progress_total": 10,
        "item_count": 10,
        "object_key": "exports/t/j/bundle.zip",
        "expires_at": datetime.now(UTC) + timedelta(days=1),
    }
    values.update(overrides)
    return ExportJob(**values)


def test_view_exposes_download_only_for_a_live_artifact() -> None:
    live = jobs.view(_job())
    assert live["can_download"] is True
    assert live["can_cancel"] is False
    assert live["can_retry"] is False
    expired = jobs.view(_job(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert expired["can_download"] is False
    running = jobs.view(_job(status="running"))
    assert running["can_cancel"] is True
    failed = jobs.view(_job(status="failed", object_key=None))
    assert failed["can_retry"] is True
    assert failed["can_download"] is False


def test_call_audio_filename_includes_numbers_once_and_a_unique_id() -> None:
    from app.services.export_center import calls

    started = datetime(2026, 12, 20, 10, tzinfo=UTC)
    same_number = Call(
        id=uuid4(),
        caller_number="۰۹۱۲۱۲۳۴۵۶۷",
        dialed_number="+989121234567",
        started_at=started,
    )
    assert calls.audio_filename(same_number) == (
        f"audio/2026-12-20/09121234567-{same_number.id}.wav"
    )
    distinct = Call(
        id=uuid4(),
        caller_number="09121234567",
        dialed_number="02188888888",
        started_at=started,
    )
    assert calls.audio_filename(distinct) == (
        f"audio/2026-12-20/09121234567-02188888888-{distinct.id}.wav"
    )
    empty = Call(id=uuid4(), caller_number=None, dialed_number=None, started_at=None)
    assert calls.audio_filename(empty) == f"audio/unknown/unknown-{empty.id}.wav"


async def test_a_hung_call_query_is_reported_as_worker_timeout() -> None:
    from sqlalchemy import select
    from sqlalchemy.exc import DBAPIError

    from app.services.export_center import calls

    class QueryCanceled(Exception):
        sqlstate = "57014"

    session = AsyncMock()
    timeout = QueryCanceled("canceling statement due to statement timeout")
    session.execute.side_effect = [Mock(), DBAPIError("SELECT 1", {}, timeout)]
    with pytest.raises(ApiError) as error:
        await calls._execute(session, select(1))
    assert error.value.code == "worker_timeout"
    assert "statement_timeout" in str(session.execute.await_args_list[0].args[0])

    canceled = QueryCanceled("canceling statement due to user request")
    session.execute.side_effect = [Mock(), DBAPIError("SELECT 1", {}, canceled)]
    with pytest.raises(DBAPIError):
        await calls._execute(session, select(1))


@pytest.mark.parametrize("filters", [{}, {"include_audio": False}, {"include_audio": True}])
async def test_meeting_estimate_counts_only_requested_audio(filters) -> None:
    from app.services.export_center import meetings

    job = _job(kind="meetings", options={"requester_role": "org_admin"}, filters=filters)
    session = AsyncMock()
    session.scalar.side_effect = [2, 10**12]
    audio = filters.get("include_audio", False)
    assert await meetings.estimate(job, session) == (2, 10**12 if audio else 0)
    assert session.scalar.await_count == (2 if audio else 1)


async def test_retention_retries_orphans_without_touching_live_or_unrelated_keys(monkeypatch):
    storage = MemoryStorage()
    monkeypatch.setattr(jobs, "get_storage", lambda: storage)
    job = _job()
    old, running, published, recent = [jobs.artifact_key(job) for _ in range(4)]
    other = jobs.artifact_key(_job(tenant_id=uuid4()))
    assistant = f"exports/{TENANT}/{uuid4()}.json"
    keys = {old, running, published, recent, other, assistant}
    for key in keys:
        await storage.put(key, b"data")
        if key != recent:
            storage.modified[key] -= timedelta(days=1)
    session = AsyncMock()
    session.scalars.side_effect = [Mock(all=lambda: []), [running, published]] * 2
    delete = storage.delete
    storage.delete = AsyncMock(side_effect=OSError())
    await jobs.expire_for_tenant(session, TENANT)
    storage.delete.assert_awaited_once_with(old)
    stmt = session.scalars.await_args.args[0]
    values = stmt.compile().params.values()
    assert TENANT in values and ["running", "succeeded"] in values
    storage.delete = delete
    await jobs.expire_for_tenant(session, TENANT)
    assert set(storage.objects) == keys - {old}
