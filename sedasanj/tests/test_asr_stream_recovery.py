import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import AsrStreamShadowJob
from worker_asr import main


async def test_shadow_recovers_after_lost_receipt_and_commits_result_once(monkeypatch):
    url = os.getenv("ASR_SHADOW_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires an isolated PostgreSQL test database")
    engine = create_async_engine(url, hide_parameters=True)
    schema = f"shadow_test_{uuid4().hex}"
    tenant, other_tenant, call, job, upload, remote = (uuid4() for _ in range(6))
    revision = run_path(
        str(Path(__file__).parents[1] / "apps/api/alembic/versions/0211_asr_stream_shadow_jobs.py")
    )

    auto_revision = run_path(
        str(Path(__file__).parents[1] / "apps/api/alembic/versions/0212_asr_stream_auto_shadow.py")
    )

    def migrate(connection, direction):
        revisions = (
            (revision, auto_revision) if direction == "upgrade" else (auto_revision, revision)
        )
        with Operations.context(MigrationContext.configure(connection)):
            for migration in revisions:
                migration[direction]()

    maker = async_sessionmaker(engine, expire_on_commit=False)
    in_transaction = False

    @asynccontextmanager
    async def session_scope(tenant_id):
        nonlocal in_transaction
        async with maker.begin() as session:
            await session.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            await session.execute(text("SET LOCAL ROLE cbi_app"))
            await session.execute(
                text("SELECT set_config('app.tenant_id', :tenant, true)"),
                {"tenant": str(tenant_id)},
            )
            in_transaction = True
            try:
                yield session
            finally:
                in_transaction = False

    monkeypatch.setattr(main, "session_scope", session_scope)
    monkeypatch.setattr(
        main, "get_settings", lambda: SimpleNamespace(asr_stream_lab_tenant_id=tenant)
    )
    result = {
        "schema_version": 1,
        "pipeline_version": "test-v2",
        "model": "fixture",
        "tracks": [],
        "segments": [],
    }
    requests = []

    async def request(action, **fields):
        assert not in_transaction
        requests.append((action, fields))
        if action == "submit":
            if len(requests) == 1:
                # Process loses the committed remote receipt before storing it locally.
                raise TimeoutError
            return {"job_id": remote.hex, "pipeline_version": "test-v2"}
        assert fields == {"job_id": remote.hex}
        if action == "subscribe":
            return {"type": "terminal", "status": "succeeded", "pipeline_version": "test-v2"}
        return {"type": "result", "pipeline_version": "test-v2", "result": result}

    def worker():
        return {"asr_stream_lab": SimpleNamespace(request=request)}

    async def make_due():
        async with session_scope(tenant) as session:
            await session.execute(
                update(AsrStreamShadowJob)
                .where(AsrStreamShadowJob.id == job)
                .values(
                    next_attempt_at=datetime.now(UTC) - timedelta(seconds=1),
                )
            )

    try:
        async with engine.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
            await conn.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            await conn.execute(text(f'GRANT USAGE ON SCHEMA "{schema}" TO cbi_app'))
            await conn.execute(text("CREATE TABLE tenants (id uuid PRIMARY KEY)"))
            await conn.execute(text("CREATE TABLE calls (id uuid PRIMARY KEY)"))
            await conn.execute(text("INSERT INTO tenants VALUES (:tenant)"), {"tenant": tenant})
            await conn.execute(text("INSERT INTO calls VALUES (:call)"), {"call": call})
            await conn.run_sync(migrate, "upgrade")
        async with session_scope(tenant) as session:
            session.add(
                AsrStreamShadowJob(
                    id=job,
                    tenant_id=tenant,
                    call_id=call,
                    upload_id=upload,
                    model="fixture",
                    asset_sha256="f" * 64,
                    mode="mono_call",
                )
            )
        async with session_scope(other_tenant) as session:
            assert await session.get(AsrStreamShadowJob, job) is None
        await make_due()
        assert await main.reconcile_asr_stream_shadow(worker()) == 0
        assert len(requests) == 1
        assert await main.reconcile_asr_stream_shadow(worker()) == 0  # Lease still active.
        await make_due()
        assert await main.reconcile_asr_stream_shadow(worker()) == 1
        assert requests[0] == requests[1]
        async with session_scope(tenant) as session:
            row = await session.get(AsrStreamShadowJob, job)
            assert row and row.remote_job_id == remote and row.result is None
        await make_due()
        assert await main.reconcile_asr_stream_shadow(worker()) == 1
        async with session_scope(tenant) as session:
            row = await session.get(AsrStreamShadowJob, job)
            assert row and row.completed_at and row.result == result
        await make_due()
        assert await main.reconcile_asr_stream_shadow(worker()) == 0
        assert [action for action, _ in requests] == ["submit", "submit", "subscribe", "get_result"]
        async with engine.begin() as conn:
            await conn.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            await conn.run_sync(migrate, "downgrade")
            assert await conn.scalar(text("SELECT to_regclass('asr_stream_shadow_jobs')")) is None
    finally:
        async with engine.begin() as conn:
            await conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        await engine.dispose()
