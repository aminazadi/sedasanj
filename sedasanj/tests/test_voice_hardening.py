from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from app.config import Settings
from app.services.help_content import sanitize_help_html

MIGRATION = Path(__file__).parents[1] / "apps/api/alembic/versions/0224_voice_hardening.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("voice_hardening_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_voice_hardening_extends_head_and_documents_the_new_contract(migration: ModuleType) -> None:
    assert migration.revision == "0224_voice_hardening"
    assert migration.down_revision == "0223_voice_agent"
    assert Settings.model_fields["voice_enabled"].default is False
    assert "VOICE_ENABLED" in migration.ACCESS_BODY
    assert "Feature Code" in migration.ACCESS_BODY
    assert "voice_presence_contexts" in migration.PRESENCE_BODY
    assert "Snapshot خالی" in migration.PRESENCE_BODY
    cleaned, _ = sanitize_help_html(migration._html(migration.ACCESS_BODY))
    assert "<script" not in cleaned


def test_voice_hardening_upgrade_and_downgrade_are_bound_and_reversible(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict]] = []

    class Bind:
        def execute(self, statement, params=None):
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()
    assert len(statements) == 3
    assert all("UPDATE help_" in sql and ";" not in sql for sql, _ in statements)
    assert any(params.get("body") == migration.ACCESS_BODY for _, params in statements)
    assert any(params.get("body") == migration.PRESENCE_BODY for _, params in statements)

    statements.clear()
    migration.downgrade()
    assert len(statements) == 3
    assert any(params.get("body") == migration.OLD_ACCESS_BODY for _, params in statements)
    assert any(params.get("body") == migration.OLD_PRESENCE_BODY for _, params in statements)
