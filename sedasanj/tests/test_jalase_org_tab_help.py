"""The Jalase-Negar organization-tab article: one head, one article, no new error code."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.services.help_content import sanitize_help_html

MIGRATION = Path(__file__).parents[1] / "apps/api/alembic/versions/0179_jalase_org_tab_help.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("jalase_org_tab_help", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_extends_the_help_head_with_a_dot_free_slug(migration: ModuleType) -> None:
    assert migration.down_revision == "0178_messenger_bot_disable_help"
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", migration.SLUG)
    assert "." not in migration.SLUG


def test_one_article_is_added_and_removed(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict[str, object]]] = []

    class Bind:
        def execute(self, statement: object, params: dict[str, object] | None = None) -> Bind:
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()

    assert len(statements) == 1
    assert "INTO help_articles" in statements[0][0]
    assert statements[0][1]["slug"] == "jalase-org-connection"
    # The connection states reuse the pairing endpoint, so they add no error code.
    assert "INTO help_error_codes" not in statements[0][0]
    assert all(";" not in sql for sql, _ in statements)

    statements.clear()
    migration.downgrade()
    assert len(statements) == 1
    assert "DELETE FROM help_articles" in statements[0][0]
    assert statements[0][1]["slug"] == "jalase-org-connection"


def test_it_covers_all_three_connection_states_and_the_switch(
    migration: ModuleType,
) -> None:
    for text in (migration.TITLE, migration.SUMMARY, migration.BODY):
        assert re.search(r"[؀-ۿ]", text)
    for heading in ("نشانه", "رفع مشکل", "تأیید"):
        assert heading in migration.BODY, heading
    for state in ("فقط حساب شخصی", "حساب شخصی + سازمان", "فقط سازمان"):
        assert state in migration.BODY, state
    # Who sees the recording, and what disconnecting does to the phone, are the two
    # points a shared device makes urgent.
    assert "سوییچ" in migration.BODY
    assert "حذف نمی‌شوند" in migration.BODY


def test_the_article_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, plain = sanitize_help_html(migration.BODY)
    assert cleaned.count("<li>") == migration.BODY.count("<li>")
    assert "<script" not in cleaned.lower()
    assert plain.strip()
