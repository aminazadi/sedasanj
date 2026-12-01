"""The chain and gateway-configuration codes have a Persian help article with a next step."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from app.errors import ERROR_STATUS
from app.services.help_content import sanitize_help_html

VERSIONS = Path(__file__).resolve().parents[1] / "apps/api/alembic/versions"
MIGRATION = VERSIONS / "0182_ai_chain_help.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ai_chain_help_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, VERSIONS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _downs(value: object) -> tuple[object, ...]:
    return value if isinstance(value, tuple) else (value,)


def test_it_extends_the_help_head_with_a_dot_free_slug(migration: ModuleType) -> None:
    assert migration.down_revision == "0181_jalase_store_only_help"
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", migration.SLUG)
    modules = [_load(path.stem) for path in VERSIONS.glob("*.py") if path.name != "__init__.py"]
    assert [m.revision for m in modules].count("0182_ai_chain_help") == 1
    children = [
        m.revision for m in modules if "0181_jalase_store_only_help" in _downs(m.down_revision)
    ]
    assert children == ["0182_ai_chain_help"]


def test_every_code_is_named_once_and_actually_raised(migration: ModuleType) -> None:
    codes = [row[0] for row in migration.CODES]
    assert len(codes) == len(set(codes))
    assert set(codes) == {
        "llm_chain_exhausted",
        "gateway_unreachable",
        "ninerouter_configuration",
        "bifrost_configuration",
        "ninerouter_unsafe_version",
        "ninerouter_model_missing",
        "bifrost_model_format",
        "gateway_model_missing",
    }
    # A help row for a code nothing raises teaches nobody anything.
    source_root = Path(__file__).resolve().parents[1] / "apps"
    sources = "\n".join(path.read_text(encoding="utf-8") for path in source_root.rglob("*.py"))
    for code in codes:
        assert f'"{code}"' in sources, code


def test_the_article_is_persian_and_names_every_code(migration: ModuleType) -> None:
    assert re.search(r"[؀-ۿ]", migration.TITLE)
    assert re.search(r"[؀-ۿ]", migration.SUMMARY)
    for code, *_ in migration.CODES:
        assert code in migration.BODY, code
    # The route check is the one screen that explains a broken row; the article must send
    # the operator there rather than leaving "contact support" as the only advice.
    for label in ("بررسی مسیرها", "تست اتصال", "پردازش مجدد"):
        assert label in migration.BODY, label


def test_the_article_follows_the_symptom_cause_fix_verify_prevention_shape(
    migration: ModuleType,
) -> None:
    for heading in ("نشانه", "علت", "رفع مشکل", "بررسی درستی", "پیشگیری"):
        assert heading in migration.BODY, heading


def test_the_body_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, plain = sanitize_help_html(migration.BODY)
    assert cleaned.count("<li>") == migration.BODY.count("<li>")
    assert "<script" not in cleaned
    assert "llm_chain_exhausted" in plain


def test_known_api_codes_keep_their_own_status(migration: ModuleType) -> None:
    """Chain codes are worker-side; an API code of the same name would collide in the table."""
    worker_codes = {row[0] for row in migration.CODES}
    assert worker_codes.isdisjoint(ERROR_STATUS)


def test_upgrade_inserts_the_article_and_every_code(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict[str, object]]] = []

    class Bind:
        def execute(self, statement: object, params: dict[str, object] | None = None) -> Bind:
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()

    articles = [sql for sql, _ in statements if "INTO help_articles" in sql]
    rows = [sql for sql, _ in statements if "INTO help_error_codes" in sql]
    assert len(articles) == 1
    assert len(rows) == len(migration.CODES)
    assert all("ON CONFLICT" in sql for sql, _ in statements)
    assert all(";" not in sql for sql, _ in statements)
    assert {params["code"] for _sql, params in statements if "code" in params} == {
        row[0] for row in migration.CODES
    }

    statements.clear()
    migration.downgrade()
    assert len([sql for sql, _ in statements if "DELETE FROM help_error_codes" in sql]) == len(
        migration.CODES
    )
    assert len([sql for sql, _ in statements if "DELETE FROM help_articles" in sql]) == 1
