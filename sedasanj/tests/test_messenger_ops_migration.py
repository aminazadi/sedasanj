"""The ops migration: one column, one article, and the article an operator can act on."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.services.help_content import sanitize_help_html

MIGRATION = (
    Path(__file__).parents[1] / "apps/api/alembic/versions/0178_messenger_bot_disable_help.py"
)


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("messenger_ops_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_extends_the_messenger_bots_article_head(migration: ModuleType) -> None:
    assert migration.down_revision == "0177_messenger_bots_help"
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", migration.SLUG)
    assert "." not in migration.SLUG


def test_the_column_and_the_article_are_added_and_removed_together(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict]] = []

    class Bind:
        def execute(self, statement, params=None):
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    monkeypatch.setattr(migration.op, "execute", lambda sql: statements.append((str(sql), {})))
    migration.upgrade()

    # `IF NOT EXISTS` so a database that already has the column from a partial deploy converges.
    assert any("auth_failures" in sql and "ADD COLUMN" in sql for sql, _ in statements)
    assert len([s for s in statements if "INTO help_articles" in s[0]]) == 1
    # No error-code rows: the codes themselves are documented by `0177`.
    assert not [s for s in statements if "INTO help_error_codes" in s[0]]
    assert all(";" not in sql for sql, _ in statements)

    statements.clear()
    migration.downgrade()
    assert any("DROP COLUMN" in sql for sql, _ in statements)
    assert len([s for s in statements if "DELETE FROM help_articles" in s[0]]) == 1
    assert all(";" not in sql for sql, _ in statements)


def test_the_article_is_persian_and_actionable(migration: ModuleType) -> None:
    for text in (migration.TITLE, migration.SUMMARY, migration.BODY):
        assert re.search(r"[؀-ۿ]", text)
    for heading in ("نشانه", "علت", "رفع مشکل", "بررسی", "پیشگیری"):
        assert heading in migration.BODY, heading
    # The article tells the operator the software switched it off, and that only a new token helps.
    assert "messenger_bot_token_invalid" in migration.BODY
    assert "توکن تازه" in migration.BODY


def test_the_article_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, plain = sanitize_help_html(migration.BODY)
    assert cleaned.count("<li>") == migration.BODY.count("<li>")
    assert "<script" not in cleaned.lower()
    assert plain.strip()
