"""Every messenger bot error code has a Persian help article with an actionable fix."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.errors import ERROR_STATUS, RETRYABLE_CODES
from app.services.help_content import sanitize_help_html

MIGRATION = Path(__file__).parents[1] / "apps/api/alembic/versions/0177_messenger_bots_help.py"

# The codes this article is responsible for: everything the bot path can raise.
BOT_CODES = {
    "messenger_bot_token_invalid",
    "messenger_chat_unreachable",
    "messenger_not_linked",
    "messenger_pairing_invalid",
    "messenger_file_too_large",
    "messenger_rate_limited",
    "messenger_provider_unreachable",
    "messenger_send_timeout",
    "messenger_send_failed",
    "messenger_update_invalid",
    "messenger_webhook_secret_invalid",
    "messenger_platform_unsupported",
}


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("messenger_bots_help_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_extends_the_messenger_schema_head(migration: ModuleType) -> None:
    assert migration.down_revision == "0176_messenger_proxy_help"
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", migration.SLUG)
    assert "." not in migration.SLUG


def test_every_registered_code_is_covered_exactly_once(migration: ModuleType) -> None:
    codes = [row[0] for row in migration.CODES]
    assert len(codes) == len(set(codes))
    assert set(codes) == BOT_CODES
    assert set(codes) <= set(ERROR_STATUS)


def test_no_messenger_code_is_left_without_an_article(migration: ModuleType) -> None:
    """The completeness check: a new `messenger_*` code must not ship undocumented.

    The two proxy codes are documented by `0176`, so they are the only ones exempt here. When
    another messenger code is added, this test fails until the article covers it.
    """
    documented = {row[0] for row in migration.CODES} | {
        "messenger_proxy_invalid",
        "messenger_proxy_unreachable",
    }
    assert {code for code in ERROR_STATUS if code.startswith("messenger_")} <= documented


def test_the_article_is_persian_and_names_every_code(migration: ModuleType) -> None:
    for text in (migration.TITLE, migration.SUMMARY, migration.BODY):
        assert re.search(r"[؀-ۿ]", text)
    for code, *_ in migration.CODES:
        assert code in migration.BODY, code


def test_the_article_follows_the_symptom_cause_fix_verify_prevention_shape(
    migration: ModuleType,
) -> None:
    for heading in ("نشانه", "علت", "رفع مشکل", "بررسی درستی", "پیشگیری"):
        assert heading in migration.BODY, heading


def test_every_quick_action_names_a_next_step(migration: ModuleType) -> None:
    for _, _, title, action in migration.CODES:
        assert title.strip() and action.strip()
        assert re.search(r"[؀-ۿ]", title)
        assert re.search(r"[؀-ۿ]", action)


def test_the_timeout_is_explained_as_unknown_not_failed(migration: ModuleType) -> None:
    """The one message an operator must not be told to retry blindly."""
    assert "messenger_send_timeout" in migration.BODY
    assert "نامعلوم" in migration.BODY
    # The article must say the retry is manual here, and why.
    assert "ارسال مجدد" in migration.BODY
    assert "دوبار" in migration.BODY


def test_only_the_safe_codes_are_marked_retryable(migration: ModuleType) -> None:
    """A timeout is explicitly excluded: no client idempotency key exists on these APIs."""
    assert "messenger_send_timeout" not in RETRYABLE_CODES
    for code in RETRYABLE_CODES & BOT_CODES:
        assert code in {
            "messenger_rate_limited",
            "messenger_provider_unreachable",
            "messenger_send_failed",
        }


def test_the_article_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, _plain = sanitize_help_html(migration.BODY)
    assert cleaned.count("<li>") == migration.BODY.count("<li>")
    assert "<script" not in cleaned.lower()
    assert "PUBLIC_BASE_URL" in cleaned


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
    # One statement per execute, and no trailing semicolon — the project's migration rule.
    assert all(";" not in sql for sql, _ in statements)
    for _sql, params in statements:
        assert params.get("slug") == migration.SLUG
    by_code = {params["code"]: params for sql, params in statements if "help_error_codes" in sql}
    assert set(by_code) == {code for code, *_ in migration.CODES}
    assert all(p["severity"] in {"info", "warning", "error"} for p in by_code.values())

    statements.clear()
    migration.downgrade()
    assert len([s for s in statements if "DELETE FROM help_error_codes" in s[0]]) == len(
        migration.CODES
    )
    assert len([s for s in statements if "DELETE FROM help_articles" in s[0]]) == 1
    assert all(";" not in sql for sql, _ in statements)
