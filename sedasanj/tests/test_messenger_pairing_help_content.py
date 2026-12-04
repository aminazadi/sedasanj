"""The pairing help article: Persian, actionable, and honest about what is not a code problem."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.services.help_content import sanitize_help_html

MIGRATION = Path(__file__).parents[1] / "apps/api/alembic/versions/0187_messenger_pairing_help.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("messenger_pairing_help_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_extends_the_known_head(migration: ModuleType) -> None:
    assert migration.down_revision == "0186_call_recovery"
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", migration.SLUG)
    assert "." not in migration.SLUG


def test_the_article_follows_the_required_shape(migration: ModuleType) -> None:
    for heading in ("نشانه", "علت", "رفع مشکل", "بررسی درستی", "پیشگیری"):
        assert heading in migration.BODY, heading


def test_it_is_persian_and_names_the_pairing_codes(migration: ModuleType) -> None:
    for text in (migration.TITLE, migration.SUMMARY, migration.BODY):
        assert re.search(r"[؀-ۿ]", text)
    for code in ("messenger_pairing_invalid", "messenger_not_linked"):
        assert code in migration.BODY


def test_it_explains_that_a_silent_bot_is_not_a_code_problem(migration: ModuleType) -> None:
    assert "بررسی وضعیت" in migration.BODY
    assert "MESSENGER_RUBIKA_ENABLED" in migration.BODY


def test_it_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, _plain = sanitize_help_html(migration.BODY)
    assert cleaned.count("<li>") == migration.BODY.count("<li>")
    assert "<script" not in cleaned.lower()


def test_upgrade_and_downgrade_bind_the_article(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict]] = []

    class Bind:
        def execute(self, statement, params=None):
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()

    assert len(statements) == 1
    sql, params = statements[0]
    assert "INTO help_articles" in sql
    assert ";" not in sql
    assert params["slug"] == migration.SLUG

    statements.clear()
    migration.downgrade()
    assert len(statements) == 1
    assert "DELETE FROM help_articles" in statements[0][0]
    assert statements[0][1]["slug"] == migration.SLUG
