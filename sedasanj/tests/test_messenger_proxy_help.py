"""The messenger proxy error codes have a Persian help article with an actionable fix."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.errors import ERROR_STATUS, RETRYABLE_CODES
from app.services.help_content import sanitize_help_html

MIGRATION = Path(__file__).parents[1] / "apps/api/alembic/versions/0176_messenger_proxy_help.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("messenger_proxy_help_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_extends_the_messenger_schema_head(migration: ModuleType) -> None:
    assert migration.down_revision == "0175_messenger_tables"
    # Help slugs are dot-free: the web server 404s any path that looks like it has an extension.
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", migration.SLUG)
    assert "." not in migration.SLUG


def test_every_registered_code_is_covered_exactly_once(migration: ModuleType) -> None:
    codes = [row[0] for row in migration.CODES]
    assert len(codes) == len(set(codes))
    assert set(codes) == {"messenger_proxy_invalid", "messenger_proxy_unreachable"}
    assert set(codes) <= set(ERROR_STATUS)


def test_the_article_is_persian_and_names_both_codes(migration: ModuleType) -> None:
    assert re.search(r"[؀-ۿ]", migration.TITLE)
    assert re.search(r"[؀-ۿ]", migration.SUMMARY)
    assert re.search(r"[؀-ۿ]", migration.BODY)
    # An operator reaching this article by code must find that code in the text.
    for code, *_ in migration.CODES:
        assert code in migration.BODY


def test_the_article_follows_the_symptom_cause_fix_verify_prevention_shape(
    migration: ModuleType,
) -> None:
    for heading in ("نشانه", "علت", "رفع مشکل", "بررسی درستی", "پیشگیری"):
        assert heading in migration.BODY, heading


def test_the_article_tells_the_operator_where_to_go(migration: ModuleType) -> None:
    """Every error must leave the user with a next step, not just a diagnosis."""
    assert "اتصال پیام‌رسان‌ها" in migration.BODY
    assert "تست اتصال" in migration.BODY
    for _, _, _, action in migration.CODES:
        assert action.strip()
        assert re.search(r"[؀-ۿ]", action)


def test_the_article_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, _plain = sanitize_help_html(migration.BODY)
    assert cleaned.count("<li>") == migration.BODY.count("<li>")
    assert "<script" not in cleaned.lower()
    # The console snippets must survive sanitising, or the article loses its instructions.
    assert "socks5" in cleaned


def test_neither_proxy_code_is_retried_blindly(migration: ModuleType) -> None:
    """A bad setting or a dead proxy is a configuration problem: a retry only repeats it."""
    for code, *_ in migration.CODES:
        assert code not in RETRYABLE_CODES


def test_upgrade_and_downgrade_bind_every_value(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict]] = []

    class Bind:
        def execute(self, statement, params=None):
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()

    articles = [s for s in statements if "INTO help_articles" in s[0]]
    rows = [s for s in statements if "INTO help_error_codes" in s[0]]
    assert len(articles) == 1
    assert len(rows) == len(migration.CODES)
    assert all(";" not in sql for sql, _ in statements)
    # Every bound parameter must actually be present, or the insert fails at runtime.
    for _sql, params in statements:
        assert params.get("slug") == migration.SLUG
    sources = {params["code"]: params for sql, params in statements if "help_error_codes" in sql}
    assert set(sources) == {code for code, *_ in migration.CODES}
    assert all(params["severity"] in {"info", "warning", "error"} for params in sources.values())

    statements.clear()
    migration.downgrade()
    assert len([s for s in statements if "DELETE FROM help_error_codes" in s[0]]) == len(
        migration.CODES
    )
    assert len([s for s in statements if "DELETE FROM help_articles" in s[0]]) == 1
    assert all(";" not in sql for sql, _ in statements)
