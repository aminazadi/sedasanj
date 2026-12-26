import asyncio
from datetime import UTC, datetime
from os import getenv
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from scripts import recover_operator_scores as recovery
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import models as m
from app.errors import ERROR_STATUS
from app.services import operator_scoring as scoring


def test_score_help():
    assert ERROR_STATUS["operator_score_unavailable"] == 409
    source = (
        Path(__file__).parents[1] / "apps/api/alembic/versions/0231_operator_score_help.py"
    ).read_text()
    assert "operator_score_unavailable" in source
    assert "INSERT INTO help_error_codes" in source


def test_assignment_is_historical_and_unambiguous():
    call = m.Call(direction="outbound", call_type="answered", agent_extension="۰۱۲")
    owner = m.User(id=uuid4(), display_name="Owner")
    assert scoring.score_target(call, [owner]) == (owner.id, "Owner", None)
    assert scoring.score_target(call, []) == (None, "داخلی 012", None)
    assert scoring.score_target(call, [owner, m.User()])[2] == "multiple_operators"
    call.pbx_evidence = "ambiguous"
    assert scoring.score_target(call, [])[2] == "unknown_extension"
    call.agent_extension = None
    call.pbx_evidence = None
    assert scoring.score_target(call, [])[2] == "unknown_extension"
    call.direction = "internal"
    assert scoring.score_target(call, [owner])[2] == "internal"
    call.direction = "inbound"
    call.call_type = "voicemail"
    assert scoring.score_target(call, [owner])[2] == "not_answered"


async def test_score_recovery_postgres(monkeypatch, capsys):
    url = getenv("PBX_TEST_DATABASE_URL")
    if not url:
        pytest.skip("requires an isolated PostgreSQL database")
    engine = create_async_engine(url)
    schema = f"scoring_{uuid4().hex}"
    try:
        async with engine.begin() as connection:
            await connection.execute(text("CREATE EXTENSION IF NOT EXISTS citext"))
            await connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
            await connection.execute(text(f"CREATE SCHEMA {schema}"))
            await connection.execute(text(f"SET LOCAL search_path TO {schema}, public"))
            tables = [
                m.Tenant,
                m.User,
                m.AudioObject,
                m.Call,
                m.CallOperatorAssignment,
                m.Transcript,
                m.TranscriptRevision,
                m.AsrTranscriptRevision,
                m.AnalysisRun,
                m.OperatorCallScore,
                m.OperatorScoreRubric,
            ]
            await connection.run_sync(
                lambda conn: m.Base.metadata.create_all(
                    conn, tables=[model.__table__ for model in tables]
                )
            )
        sessions = async_sessionmaker(
            engine.execution_options(schema_translate_map={None: schema}), expire_on_commit=False
        )
        tenant, call, run = uuid4(), uuid4(), uuid4()
        now = datetime.now(UTC)
        async with sessions.begin() as session:
            session.add(m.Tenant(id=tenant, name="test", price_per_minute_toman=0))
            await session.flush()
            session.add(
                m.Call(
                    id=call,
                    tenant_id=tenant,
                    asterisk_uniqueid="test",
                    agent_extension="101",
                    direction="inbound",
                    call_type="answered",
                    duration_ms=30000,
                    started_at=now,
                    ended_at=now,
                    status="completed",
                )
            )
            await session.flush()
            session.add(
                m.AnalysisRun(
                    id=run,
                    call_id=call,
                    tenant_id=tenant,
                    llm_model="test",
                    decision_model="direct",
                    prompt_version="test",
                    status="succeeded",
                )
            )
            session.add(
                m.Transcript(
                    call_id=call,
                    tenant_id=tenant,
                    asr_model="test",
                    asr_version="1",
                    full_text="conversation",
                )
            )
            await session.flush()
            session.add(
                m.OperatorCallScore(
                    call_id=call,
                    tenant_id=tenant,
                    analysis_run_id=run,
                    operator_label="test",
                    model="test",
                    status="ineligible",
                )
            )
        for module in [scoring, recovery]:
            monkeypatch.setattr(module, "session_scope", lambda _: sessions.begin())
        monkeypatch.setattr(scoring, "effective_models", AsyncMock(return_value={}))
        monkeypatch.setattr(
            scoring,
            "resolve_provider_settings",
            AsyncMock(return_value=SimpleNamespace(active_ai_provider="deepseek_direct")),
        )
        client = AsyncMock()
        monkeypatch.setattr(scoring, "AiServiceDecisionClient", lambda *a, **kw: client)

        def partial():
            return {
                "answers": {f"criterion_{i}": {"answer": 3, "abstained": i == 4} for i in range(5)}
            }

        client.decide.side_effect = [
            partial(),
            {"answers": {}},
            partial(),
            {"answers": {"criterion_4": {"answer": 4}}},
        ]
        await recovery.recover(tenant, 48, 100, False)
        assert "ineligible_with_extension" in capsys.readouterr().out
        client.decide.assert_not_called()
        assert await scoring.score_call(uuid4(), call, run) == "ineligible"
        await recovery.recover(tenant, 48, 100, True)
        async with sessions.begin() as session:
            score = (await session.scalars(select(m.OperatorCallScore))).one()
            assert score.status == "needs_review" and score.total_score is None
            assert len(score.criteria_scores) == 4
        assert await scoring.score_call(tenant, call, run) == "needs_review"
        assert await scoring.score_call(tenant, call, run, retry_review=True) == "succeeded"
        await asyncio.gather(*(scoring.score_call(tenant, call, run) for _ in range(2)))
        assert client.decide.call_count == 4
        assert list(client.decide.call_args.kwargs["questions"]) == ["criterion_4"]
        assert client.decide.call_args.kwargs["model"] == "direct"
        async with sessions.begin() as session:
            score = (await session.scalars(select(m.OperatorCallScore))).one()
            assert score.operator_id is None and score.operator_label == "داخلی 101"
            assert score.total_score == 80 and score.status == "succeeded"
    finally:
        async with engine.begin() as connection:
            await connection.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        await engine.dispose()
