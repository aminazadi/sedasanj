"""The admin log console reads Loki and the AI ring buffer, and never returns a secret.

These tests cover the pure parts: LogQL building, line normalisation/redaction, the time window
and the diagnostics findings. Network calls are integration behaviour and are exercised against a
running deployment, not here.
"""

from __future__ import annotations

import importlib.util
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType

import pytest

from app.config import Settings
from app.errors import ERROR_STATUS, ApiError
from app.logging import _SkipSelfAccessFilter
from app.routers import admin_logs
from app.services import logs_console
from app.services.logs_console import LogsUnavailable

VERSIONS = Path(__file__).resolve().parents[1] / "apps/api/alembic/versions"
MIGRATION = VERSIONS / "0184_logs_console_help.py"


@pytest.fixture(scope="module")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("logs_console_help", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_platform_query_uses_the_container_regex(settings: Settings) -> None:
    query = logs_console.build_query(settings, source="platform")
    assert query == f'{{container=~"{settings.logs_platform_container_regex}"}}'


def test_query_adds_level_and_search_filters(settings: Settings) -> None:
    query = logs_console.build_query(
        settings,
        source="platform",
        containers=["cbi-api-1", "cbi-worker-emotion-1"],
        levels=["ERROR", "warning"],
        search='connection "reset"',
    )
    assert r'container=~"^(cbi\-api\-1|cbi\-worker\-emotion\-1)$"' in query
    assert 'level=~"^(error|warn)$"' in query
    assert '|= "connection \\"reset\\""' in query


def test_remote_source_cannot_be_used_as_loki(settings: Settings) -> None:
    with pytest.raises(LogsUnavailable) as caught:
        logs_console.build_query(settings, source="aiservice")
    assert caught.value.code == "logs_source_invalid"


def test_normalize_line_parses_json_and_redacts_secrets() -> None:
    item = logs_console.normalize_line(
        timestamp_ns=1_700_000_000_000_000_000,
        line='{"level":"ERROR","service":"worker","message":"call failed",'
        '"code":"processing_timeout","request_id":"r1",'
        '"authorization":"Bearer sk_live_secretsecret"}',
        container="cbi-worker-llm-1",
        stream="stderr",
        level_label="error",
    )
    assert item["level"] == "error"
    assert item["service"] == "worker"
    assert item["fields"]["code"] == "processing_timeout"
    assert "sk_live_secretsecret" not in item["raw"]
    assert "[REDACTED]" in item["raw"]


def test_plain_text_line_infers_level() -> None:
    item = logs_console.normalize_line(
        timestamp_ns=1_700_000_000_000_000_000,
        line="2025-01-01 ERROR boom",
        container="cbi-api-1",
    )
    assert item["level"] == "error"
    assert item["message"] == "2025-01-01 ERROR boom"


def test_parse_bound_rejects_garbage() -> None:
    with pytest.raises(LogsUnavailable) as caught:
        logs_console.parse_bound("not-a-date", datetime.now(UTC))
    assert caught.value.code == "logs_query_invalid"


def test_window_rejects_a_zero_or_reversed_range(settings: Settings) -> None:
    now = datetime.now(UTC)
    with pytest.raises(ApiError) as caught:
        admin_logs._window(
            settings,
            minutes=15,
            start=now.isoformat(),
            end=(now - timedelta(minutes=1)).isoformat(),
        )
    assert caught.value.code == "logs_query_invalid"


def test_window_rejects_a_range_beyond_the_limit(settings: Settings) -> None:
    now = datetime.now(UTC)
    with pytest.raises(ApiError) as caught:
        admin_logs._window(
            settings,
            minutes=15,
            start=(now - timedelta(hours=settings.logs_max_window_hours + 1)).isoformat(),
            end=now.isoformat(),
        )
    assert caught.value.code == "logs_query_invalid"


def _snapshot(**overrides: object) -> dict:
    snapshot: dict = {
        "generated_at": datetime.now(UTC).isoformat(),
        "jobs": [],
        "calls": [],
        "analysis_runs": [],
        "meetings": [],
        "meeting_documents": [],
        "call_analysis_steps": [],
        "meeting_analysis_steps": [],
        "outbox": {"pending": 0, "oldest_seconds": None},
    }
    snapshot.update(overrides)
    return snapshot


def test_stuck_emotion_job_is_a_critical_finding() -> None:
    findings = logs_console.build_findings(
        _snapshot(
            jobs=[
                {
                    "kind": "emotion",
                    "status": "queued",
                    "count": 2,
                    "oldest_seconds": logs_console.JOB_STUCK_SECONDS + 5,
                }
            ]
        ),
        log_items=[],
        last_seen={},
        now=datetime.now(UTC),
    )
    assert any(item["severity"] == "critical" and "لحن" in item["title"] for item in findings)


def test_stuck_meeting_document_points_at_output_generation() -> None:
    findings = logs_console.build_findings(
        _snapshot(
            meeting_documents=[
                {
                    "status": "running",
                    "count": 1,
                    "oldest_seconds": logs_console.DOCUMENT_STUCK_SECONDS + 10,
                }
            ]
        ),
        log_items=[],
        last_seen={},
        now=datetime.now(UTC),
    )
    assert any("خروجی جلسه" in item["title"] for item in findings)


def test_error_logs_report_the_most_common_codes() -> None:
    item = {
        "level": "error",
        "fields": {"code": "processing_timeout"},
    }
    findings = logs_console.build_findings(
        _snapshot(),
        log_items=[item, item],
        last_seen={},
        now=datetime.now(UTC),
    )
    assert any("processing_timeout × 2" in sub["detail"] for sub in findings)


def test_every_console_code_has_a_help_row(migration: ModuleType) -> None:
    codes = {code for code, *_ in migration.CODES}
    assert codes <= set(ERROR_STATUS)
    assert migration.revision == "0184_logs_console_help"
    assert migration.down_revision == "0183_diarization_provider_help"


def test_console_routes_are_mounted_under_admin() -> None:
    paths = {route.path for route in admin_logs.router.routes}
    assert paths == {
        "/v1/admin/logs/meta",
        "/v1/admin/logs/query",
        "/v1/admin/logs/export",
        "/v1/admin/logs/diagnostics",
    }


def test_console_access_lines_are_skipped_by_the_logger() -> None:
    skip = _SkipSelfAccessFilter()

    def access(message: str, name: str = "uvicorn.access") -> logging.LogRecord:
        return logging.LogRecord(
            name=name,
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )

    assert not skip.filter(access("GET /v1/admin/logs/query?source=platform HTTP/1.1"))
    assert not skip.filter(access("GET /v1/admin/logs/export HTTP/1.1"))
    assert skip.filter(access("GET /v1/admin/users HTTP/1.1"))
    # An application log line that merely names the path is still useful and must be kept.
    assert skip.filter(access("console route failed", name="app.routers.admin_logs"))


def test_normalize_streams_drops_the_console_own_requests() -> None:
    payload = {
        "data": {
            "result": [
                {
                    "stream": {"container": "cbi-api-1", "service": "api", "level": "info"},
                    "values": [
                        [
                            "1700000000000000000",
                            '{"level":"info","message":"GET /v1/admin/logs/query"}',
                        ],
                        [
                            "1700000000000000001",
                            '{"level":"info","message":"GET /v1/admin/users"}',
                        ],
                    ],
                }
            ]
        }
    }
    items = logs_console.normalize_streams(payload)
    assert [item["message"] for item in items] == ["GET /v1/admin/users"]


def test_item_to_text_has_a_full_timestamp_and_level() -> None:
    item = logs_console.normalize_line(
        timestamp_ns=1_700_000_000_000_000_000,
        line='{"level":"error","service":"worker","message":"boom","call_id":"c1"}',
        container="cbi-worker-llm-1",
    )
    text = logs_console.item_to_text(item)
    assert text.startswith("2023-11-14T")
    assert "ERROR" in text
    assert "cbi-worker-llm-1/worker" in text
    assert "call_id=c1" in text


@pytest.mark.asyncio
async def test_export_text_has_a_header_and_a_dated_filename(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    item = logs_console.normalize_line(
        timestamp_ns=1_700_000_000_000_000_000,
        line='{"level":"info","message":"exported line"}',
        container="cbi-api-1",
    )

    async def fake_query(*_args: object, **_kwargs: object) -> dict:
        return {"items": [item], "truncated": False}

    monkeypatch.setattr(logs_console, "query_loki", fake_query)
    now = datetime.now(UTC)
    result = await logs_console.export_logs(
        None,  # type: ignore[arg-type]
        settings,
        source="platform",
        start=now - timedelta(minutes=15),
        end=now,
    )
    assert result["filename"].startswith("sedasanj-logs-")
    assert result["filename"].endswith(".txt")
    assert "# generated_at:" in result["text"]
    assert "# window_start:" in result["text"]
    assert "exported line" in result["text"]
    assert result["count"] == 1
