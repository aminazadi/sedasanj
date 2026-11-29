from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

MIGRATION_DIR = Path(__file__).resolve().parents[1] / "apps" / "api" / "alembic" / "versions"
MIGRATIONS = (
    "0020_tenant_database_control_plane.py",
    "0021_identity_projection_outbox.py",
    "0022_tenant_backups.py",
    "0023_projection_state.py",
    "0024_hybrid_knowledge.py",
    "0025_sales_kpi_center.py",
    "0026_balance_cache_integrity.py",
    "0048_quick_demo.py",
    "0050_scheduled_reports.py",
    "0051_annual_plan_monthly_quotas.py",
    "0052_scheduled_report_retries.py",
    "0054_help_center.py",
    "0055_module_diagnostics.py",
    "0056_module_release_compat.py",
    "0057_contacts.py",
    "0058_transcript_chunks_any_dimension.py",
    "0059_contact_geo.py",
    "0061_assistant_exports.py",
    "0072_operator_call_coachings.py",
    "0093_meetings.py",
    "0097_jalase_negar_releases.py",
    "0175_messenger_tables.py",
)


def _load_migration(filename: str) -> ModuleType:
    path = MIGRATION_DIR / filename
    spec = importlib.util.spec_from_file_location(f"test_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("filename", MIGRATIONS)
def test_asyncpg_migrations_execute_one_command_at_a_time(
    filename: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    migration = _load_migration(filename)
    statements: list[str] = []
    monkeypatch.setattr(migration.op, "execute", statements.append)

    migration.upgrade()

    assert statements
    assert all(";" not in statement for statement in statements)


def test_annual_plan_migration_publishes_expected_tariffs_and_keeps_live_legacy() -> None:
    migration = _load_migration("0051_annual_plan_monthly_quotas.py")
    statements: list[str] = []
    migration.op.execute = statements.append

    migration.upgrade()

    sql = "\n".join(statements)
    assert "9900000" in sql
    assert "29900000" in sql
    assert "59900000" in sql
    assert "WHEN 'demo' THEN 7000" in sql
    assert "WHEN 'bronze' THEN 6000" in sql
    assert "WHEN 'silver' THEN 5000" in sql
    assert "WHEN 'gold' THEN 4000" in sql
    assert "s.period_end <= now()" in sql


class _ScalarResult:
    def __init__(self, value: object) -> None:
        self.value = value

    def scalar_one_or_none(self) -> object:
        return self.value


class _AgeBind:
    def __init__(self, graph_exists: bool, age_available: bool = True) -> None:
        self.graph_exists = graph_exists
        self.age_available = age_available
        self.statements: list[str] = []

    def execute(self, statement: object, params: object = None) -> _ScalarResult:
        sql = str(statement)
        self.statements.append(sql)
        if "FROM pg_available_extensions" in sql:
            return _ScalarResult(1 if self.age_available else None)
        if "FROM ag_catalog.ag_graph" in sql:
            return _ScalarResult(1 if self.graph_exists else None)
        return _ScalarResult(None)


@pytest.mark.parametrize("graph_exists", [False, True])
def test_apache_age_migration_is_idempotent(
    graph_exists: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    migration = _load_migration("0031_apache_age_graph.py")
    bind = _AgeBind(graph_exists)
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)

    migration.upgrade()

    assert bind.statements[0] == "SELECT 1 FROM pg_available_extensions WHERE name = 'age'"
    assert bind.statements[1] == "CREATE EXTENSION IF NOT EXISTS age"
    assert any("GRANT USAGE ON SCHEMA ag_catalog" in sql for sql in bind.statements)
    assert any("GRANT USAGE, CREATE ON SCHEMA tenant_graph" in sql for sql in bind.statements)
    create_graph = [sql for sql in bind.statements if "create_graph" in sql]
    assert bool(create_graph) is not graph_exists


@pytest.mark.parametrize("graph_exists", [False, True])
def test_apache_age_repair_migration_is_idempotent(
    graph_exists: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    migration = _load_migration("0032_repair_apache_age_graph.py")
    bind = _AgeBind(graph_exists)
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)

    migration.upgrade()

    assert bind.statements[0] == "SELECT 1 FROM pg_available_extensions WHERE name = 'age'"
    assert bind.statements[1] == "CREATE EXTENSION IF NOT EXISTS age"
    assert any("GRANT USAGE ON SCHEMA ag_catalog" in sql for sql in bind.statements)
    assert any("GRANT USAGE, CREATE ON SCHEMA tenant_graph" in sql for sql in bind.statements)
    create_graph = [sql for sql in bind.statements if "create_graph" in sql]
    assert bool(create_graph) is not graph_exists


@pytest.mark.parametrize("graph_exists", [False, True])
def test_assistant_index_repair_migration_is_idempotent(
    graph_exists: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    migration = _load_migration("0033_repair_assistant_indexes.py")
    bind = _AgeBind(graph_exists)
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)

    migration.upgrade()

    assert bind.statements[0] == "SELECT 1 FROM pg_available_extensions WHERE name = 'age'"
    assert bind.statements[1] == "CREATE EXTENSION IF NOT EXISTS age"
    assert any("GRANT USAGE ON SCHEMA ag_catalog" in sql for sql in bind.statements)
    assert any("UPDATE platform_settings SET value = 'native'" in sql for sql in bind.statements)
    create_graph = [sql for sql in bind.statements if "create_graph" in sql]
    assert bool(create_graph) is not graph_exists


@pytest.mark.parametrize(
    ("filename", "updates_settings"),
    [
        ("0031_apache_age_graph.py", False),
        ("0032_repair_apache_age_graph.py", False),
        ("0033_repair_assistant_indexes.py", True),
    ],
)
def test_apache_age_migrations_allow_unavailable_extension(
    filename: str, updates_settings: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    migration = _load_migration(filename)
    bind = _AgeBind(graph_exists=False, age_available=False)
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)

    migration.upgrade()

    assert bind.statements[0] == "SELECT 1 FROM pg_available_extensions WHERE name = 'age'"
    assert not any("CREATE EXTENSION" in sql for sql in bind.statements)
    assert not any("ag_catalog" in sql for sql in bind.statements)
    assert any("UPDATE platform_settings" in sql for sql in bind.statements) is updates_settings


@pytest.mark.parametrize("graph_exists", [False, True])
def test_apache_age_runtime_repair_is_idempotent(
    graph_exists: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    migration = _load_migration("0037_repair_apache_age_runtime.py")
    bind = _AgeBind(graph_exists)
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)

    migration.upgrade()

    assert "CREATE EXTENSION IF NOT EXISTS vector" in bind.statements
    assert "CREATE EXTENSION IF NOT EXISTS age" in bind.statements
    assert any("GRANT USAGE ON SCHEMA ag_catalog" in sql for sql in bind.statements)
    assert any("RETURN 1" in sql and "ag_catalog.cypher" in sql for sql in bind.statements)
    create_graph = [sql for sql in bind.statements if "create_graph" in sql]
    assert bool(create_graph) is not graph_exists


def test_knowledge_graph_labels_are_initialized(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    migration = _load_migration("0038_initialize_knowledge_graph_labels.py")
    bind = _AgeBind(graph_exists=True)
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)

    migration.upgrade()

    assert sum("create_vlabel" in sql for sql in bind.statements) == 4
    assert sum("create_elabel" in sql for sql in bind.statements) == 3
    assert any("GRANT SELECT, INSERT, UPDATE, DELETE" in sql for sql in bind.statements)


def test_article_thumbnail_seed_uses_distinct_parameters_for_varchar_and_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import Mock

    from sqlalchemy.dialects.postgresql.asyncpg import PGDialect_asyncpg

    migration = _load_migration("0127_article_thumbnails.py")
    bind = Mock()
    monkeypatch.setattr(migration.op, "execute", Mock())
    monkeypatch.setattr(migration.op, "get_bind", lambda: bind)
    migration.upgrade()
    statement, params = bind.execute.call_args.args
    compiled = statement.compile(dialect=PGDialect_asyncpg())
    # asyncpg cannot infer a single parameter as both varchar and text.
    assert compiled.positiontup == ["slug", "title", "summary", "body", "plain"]
    assert params["title"] == params["summary"] == params["plain"] == migration.TITLE
    assert params["body"] == migration.BODY
