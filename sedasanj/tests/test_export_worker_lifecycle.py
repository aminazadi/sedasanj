from contextlib import nullcontext
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.models import ExportJob
from app.services.export_center import jobs, worker


@pytest.fixture
def run(monkeypatch, caplog):
    caplog.set_level("INFO", logger=worker.__name__)
    job = ExportJob(id=uuid4(), tenant_id=uuid4(), kind="calls", status="queued", attempts=0)
    session = AsyncMock()
    session.scalar.return_value = job
    storage = AsyncMock()
    outbox = AsyncMock()
    monkeypatch.setattr(jobs, "stage_outbox", outbox)
    for module in (jobs, worker):
        monkeypatch.setattr(module, "session_scope", lambda _: nullcontext(session))
    monkeypatch.setattr(worker, "get_storage", lambda: storage)
    monkeypatch.setattr(
        jobs,
        "get_settings",
        lambda: SimpleNamespace(export_artifact_ttl_days=1, export_active_jobs_per_tenant=2),
    )

    async def build(job, *, path, on_item, **kwargs):
        path.write_bytes(b"zip")
        await on_item(1, 1)
        return SimpleNamespace(items=1, issues={})

    monkeypatch.setattr(worker.calls, "build", build)

    async def execute():
        return await worker.run_export({}, {"tenant_id": job.tenant_id, "export_id": job.id})

    return SimpleNamespace(
        job=job, session=session, execute=execute, storage=storage, outbox=outbox
    )


@pytest.mark.parametrize("upload_error", [False, True])
async def test_cancel_during_upload_wins_even_over_retry(run, caplog, upload_error):
    async def upload(*args):
        run.job.cancel_requested_at = datetime.now(UTC)
        if upload_error:
            raise RuntimeError("private path")

    run.storage.put_path.side_effect = upload
    run.storage.delete.side_effect = RuntimeError("private path")
    assert await run.execute() == "canceled"
    assert run.job.status == "canceled" and run.job.error_code is None
    run.storage.delete.assert_awaited_once_with(run.job.object_key)
    run.outbox.assert_not_awaited()
    record = caplog.records[-1]
    assert record.extra_fields["cleanup_failed"]
    assert not record.exc_info and "private path" not in str(record.__dict__)
    assert all(record.extra_fields[k] >= 0 for k in ("duration_ms", "build_ms", "upload_ms"))


async def test_expired_retry_gets_fresh_key_and_duplicate_skips(run):
    run.job.status = "expired"
    run.session.get.return_value = run.job
    run.session.scalar.return_value = 0
    await jobs.retry(run.session, run.job)
    run.session.scalar.return_value = run.job
    assert await run.execute() == "succeeded"
    assert run.job.object_key and run.job.size_bytes == 3
    assert await run.execute() == "skipped"
    run.storage.put_path.assert_awaited_once()
    run.storage.delete.assert_not_awaited()


async def test_cancel_before_upload_skips_storage(run):
    run.session.scalar.side_effect = [run.job, run.job.id, run.job.id, None, run.job]
    assert await run.execute() == "canceled"
    run.storage.put_path.assert_not_awaited()
    run.outbox.assert_not_awaited()


async def test_reclaimed_upload_only_deletes_old_attempt(run):
    async def reclaim(*args):
        run.session.scalar.return_value = None

    run.storage.put_path.side_effect = reclaim
    assert await run.execute() == "superseded"
    run.storage.delete.assert_awaited_once_with(run.job.object_key)
    assert jobs.artifact_key(run.job) != run.job.object_key
    statement = str(run.session.scalar.await_args.args[0])
    assert "export_jobs.object_key =" in statement and "FOR UPDATE" in statement


async def test_timeout_suggests_shorter_range_without_retry(run, monkeypatch):
    error = ApiError("worker_timeout", "private query", retryable=False)
    monkeypatch.setattr(worker.calls, "build", AsyncMock(side_effect=error))
    assert await run.execute() == "worker_timeout"
    assert run.job.status == "failed" and "بازه" in run.job.error_detail
    assert "private query" not in run.job.error_detail
    run.outbox.assert_not_awaited()


async def test_prepare_failure_sanitized_and_requeued(run, monkeypatch, caplog):
    error = ApiError("export_storage_unavailable", "private path", retryable=True)
    monkeypatch.setattr(worker, "get_storage", Mock(side_effect=error))
    assert await run.execute() == error.code
    assert run.job.status == "queued" and run.job.error_code == error.code
    run.outbox.assert_awaited_once()
    assert "private path" not in run.job.error_detail
    assert "private path" not in str(caplog.records[-1].__dict__)
    assert caplog.records[-1].extra_fields["failure_stage"] == "prepare"


async def test_cancel_reloads_locked_status_and_reconcile_honors_request(run):
    async def reload(*args, **kwargs):
        assert kwargs["populate_existing"] and kwargs["with_for_update"]
        run.job.status = "running"
        return run.job

    run.session.get.side_effect = reload
    await jobs.request_cancel(run.session, run.job)
    assert run.job.cancel_requested_at and run.job.status == "running"
    run.session.scalars.return_value = Mock(all=lambda: [run.job])
    assert await jobs.reconcile_tenant(run.session, run.job.tenant_id) == 0
    assert run.job.status == "canceled"
    run.outbox.assert_not_awaited()
