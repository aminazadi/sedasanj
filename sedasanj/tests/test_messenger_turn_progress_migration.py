"""The messenger progress migration: the ledger check widens, the article comes and goes with it."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

MIGRATION = (
    Path(__file__).parents[1] / "apps/api/alembic/versions/0210_messenger_turn_progress_help.py"
)


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("messenger_turn_progress_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _capture(migration: ModuleType, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    statements: list[str] = []

    class Bind:
        def execute(self, statement, params=None):
            statements.append(str(statement))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    monkeypatch.setattr(migration.op, "execute", lambda sql: statements.append(str(sql)))
    return statements


def test_upgrade_allows_cancelled_and_publishes_the_article(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements = _capture(migration, monkeypatch)
    migration.upgrade()

    assert any("DROP CONSTRAINT" in sql for sql in statements)
    added = [sql for sql in statements if "ADD CONSTRAINT" in sql]
    assert len(added) == 1 and "'cancelled'" in added[0]
    assert len([sql for sql in statements if "INTO help_articles" in sql]) == 1
    assert all(not sql.rstrip().endswith(";") for sql in statements)


def test_downgrade_normalises_the_new_status_before_restoring_the_old_check(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements = _capture(migration, monkeypatch)
    migration.downgrade()

    normalised = next(index for index, sql in enumerate(statements) if "UPDATE" in sql)
    restored = next(index for index, sql in enumerate(statements) if "ADD CONSTRAINT" in sql)
    assert normalised < restored
    assert "'cancelled'" in statements[normalised]
    assert "'cancelled'" not in statements[restored]
    assert len([sql for sql in statements if "DELETE FROM help_articles" in sql]) == 1
