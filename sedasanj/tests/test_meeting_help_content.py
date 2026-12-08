"""Every meeting API error code has a help page, and the seeded articles are well formed."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.errors import ERROR_STATUS
from app.services.help_content import sanitize_help_html

VERSIONS = Path(__file__).parents[1] / "apps/api/alembic/versions"
MIGRATION = VERSIONS / "0094_meetings_help_content.py"
TEXT_MIGRATION = VERSIONS / "0096_meeting_text_help_content.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("meetings_help_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def text_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("meeting_text_help_migration", TEXT_MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_meeting_code_has_a_help_row(
    migration: ModuleType, text_migration: ModuleType
) -> None:
    seeded = {code for code, *_ in migration.ERRORS} | {code for code, *_ in text_migration.ERRORS}
    # Later migrations seed single codes with raw SQL rather than an ERRORS table.
    for name in (
        "0118_storage_deletions.py",
        "0180_meeting_diarize_help.py",
        "0206_meeting_processing_requests.py",
    ):
        later = (VERSIONS / name).read_text(encoding="utf-8")
        seeded |= set(re.findall(r"SELECT '(meeting_[a-z_]+)'", later)) | set(
            re.findall(r'^(?:\s+|CODE = )"(meeting_[a-z_]+)",?$', later, re.MULTILINE)
        )
    assert seeded >= {code for code in ERROR_STATUS if code.startswith("meeting_")}
    assert "tenant_instructions_too_long" in seeded
    assert text_migration.down_revision == "0095_meeting_text_ingest"
    assert all(len(code) <= 40 for code in seeded)
    assert migration.down_revision == "0093_meetings"


def test_slugs_are_dot_free_and_unique(migration: ModuleType) -> None:
    slugs = [slug for slug, *_ in migration.ARTICLES] + [
        migration._slug(c) for c, *_ in migration.ERRORS
    ]
    assert {"meetings-overview", "meetings-connect-app", "meetings-processing-states"} <= set(slugs)
    assert len(slugs) == len(set(slugs))
    assert all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug) for slug in slugs)


def test_error_articles_name_an_action_and_the_code(migration: ModuleType) -> None:
    for code, _title, severity, cause, steps, quick in migration.ERRORS:
        assert severity in ("info", "warning", "error", "critical")
        body_html, body_plain = migration._body(migration.error_blocks(cause, steps, code))
        assert code in body_plain and steps and quick
        assert re.search(r"[؀-ۿ]", body_plain)
        cleaned, _plain = sanitize_help_html(body_html)
        assert "<ol>" in cleaned


def test_article_html_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    for _slug, _title, _summary, blocks in migration.ARTICLES:
        body_html, _plain = migration._body(blocks)
        cleaned, _ = sanitize_help_html(body_html)
        assert cleaned.count("<li>") == body_html.count("<li>")


def test_upgrade_binds_every_value(migration: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    statements: list[tuple[str, dict]] = []

    class Bind:
        def execute(self, statement, params=None):
            statements.append((str(statement), params or {}))
            return self

        def scalar_one(self):
            return 1

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()
    inserts = [s for s in statements if "INTO help_error_codes" in s[0]]
    assert len(inserts) == len(migration.ERRORS)
    assert all(";" not in sql for sql, _ in statements)
