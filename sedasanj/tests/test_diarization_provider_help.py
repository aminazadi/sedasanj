"""Choosing the diarization provider has a Persian next step, and a bad choice is an ApiError.

Two separate guarantees live here:

* ``resolve_runtime`` turns a configuration answer (a gateway picked with no model) into the
  code the app already renders, instead of letting a ``ProviderError`` become a 500.
* migration ``0183_diarization_provider_help`` appends the provider section to the existing
  ``meeting_diarization_failed`` error article, so the deep link keeps working.
"""

from __future__ import annotations

import importlib.util
import re
from contextlib import asynccontextmanager
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.config import Settings
from app.errors import ApiError
from app.services import diarization_proxy, platform
from app.services.help_content import sanitize_help_html
from app.services.provider_errors import ProviderError

VERSIONS = Path(__file__).resolve().parents[1] / "apps/api/alembic/versions"
MIGRATION = VERSIONS / "0183_diarization_provider_help.py"


@pytest.fixture(scope="module")
def migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("diarization_provider_help", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def test_a_gateway_without_a_model_returns_the_code_the_app_renders(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    control = object()

    @asynccontextmanager
    async def session_scope(tenant_id: None, *, staff: bool):
        assert tenant_id is None and staff
        yield control

    monkeypatch.setattr(diarization_proxy, "session_scope", session_scope)
    # The proxy imports the function by name, so the patch has to land on its own module.
    monkeypatch.setattr(
        diarization_proxy,
        "resolve_provider_settings",
        AsyncMock(
            side_effect=ProviderError(
                "ninerouter_model_missing",
                "برای ردیف مستقیم 9Router مدلی انتخاب نشده است.",
                retryable=False,
            )
        ),
    )

    with pytest.raises(ApiError) as raised:
        await diarization_proxy.resolve_runtime()

    assert raised.value.code == "meeting_diarization_failed"
    assert "9Router" in raised.value.message
    assert raised.value.retryable is False


async def test_a_gateway_failure_names_the_gateway_and_keeps_one_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A gateway 400 used to surface as its own ProviderError code, which has no help page."""

    class _Gateway:
        async def diarize(
            self, _path: Path, *, model: str, num_speakers: int | None = None
        ) -> dict[str, object]:
            raise ProviderError("diarize_provider_response", "پاسخ گیت‌وی نامعتبر است.")

        async def close(self) -> None:
            pass

    monkeypatch.setattr(diarization_proxy, "_gateway_client", lambda _runtime: _Gateway())

    import tempfile

    runtime = Settings(environment="development").model_copy(
        update={"diarization_provider": "bifrost_direct", "bifrost_diarization_model": "openai/d"}
    )
    with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
        path = Path(handle.name)
        path.write_bytes(b"RIFF")
        with pytest.raises(ApiError) as raised:
            await diarization_proxy.post_audio(
                meeting_id=uuid4(),
                path=path,
                filename="m.wav",
                num_speakers=None,
                status_prefix="/v1/meetings/x/diarize",
                runtime=runtime,
            )

    assert raised.value.code == "meeting_diarization_failed"
    assert "Bifrost" in raised.value.message
    assert "پاسخ گیت‌وی نامعتبر است." in raised.value.message


def test_the_migration_extends_the_code_article_the_deep_link_uses(migration: ModuleType) -> None:
    """A second article would be invisible: /help/errors/<code> resolves the linked row."""
    assert migration.down_revision == "0182_ai_chain_help"
    assert f"error-{migration.CODE.replace('_', '-')}" == migration.SLUG
    seeded = (VERSIONS / "0094_meetings_help_content.py").read_text(encoding="utf-8")
    # 0094 builds the slug with _slug(code); this migration must match that form exactly.
    assert 'return "error-" + code.replace("_", "-")' in seeded
    assert f'"{migration.CODE}",' in seeded


def test_the_section_is_persian_and_names_the_operator_steps(migration: ModuleType) -> None:
    assert re.search(r"[؀-ۿ]", migration.PARAGRAPH_HTML)
    for label in ("مدل‌ها و مسیرها", "تشخیص گویندگان", "تست اتصال", "/v1/audio/diarize"):
        assert label in migration.PARAGRAPH_HTML, label
    for heading in ("علت", "رفع مشکل", "بررسی درستی", "پیشگیری"):
        assert f"<h2>{heading}</h2>" in migration.PARAGRAPH_HTML, heading


def test_the_updated_row_points_at_the_new_section(migration: ModuleType) -> None:
    # The 0094 row said "the text is still usable", which is wrong now: analysis stops.
    assert migration.SEVERITY == "error"
    assert "مدل‌ها و مسیرها" in migration.QUICK_ACTION
    assert migration.ORIGINAL_SEVERITY == "warning"


def test_the_body_survives_the_shared_sanitizer(migration: ModuleType) -> None:
    cleaned, plain = sanitize_help_html(migration.PARAGRAPH_HTML)
    assert cleaned.count("<li>") == migration.PARAGRAPH_HTML.count("<li>")
    assert "<script" not in cleaned
    assert migration.CODE in plain
    # The plain-text twin carries the same advice the HTML does, for search and the app.
    assert "تشخیص گویندگان" in migration.PARAGRAPH_PLAIN
    assert migration.CODE in migration.PARAGRAPH_PLAIN


def test_upgrade_appends_the_section_and_corrects_the_row(
    migration: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    statements: list[tuple[str, dict[str, object]]] = []

    class Bind:
        def execute(self, statement: object, params: dict[str, object] | None = None) -> Bind:
            statements.append((str(statement), params or {}))
            return self

    monkeypatch.setattr(migration.op, "get_bind", lambda: Bind())
    migration.upgrade()

    assert len(statements) == 2
    appended = statements[0][0]
    assert "UPDATE help_articles" in appended and "body_html = body_html ||" in appended
    assert statements[0][1]["slug"] == migration.SLUG
    assert "UPDATE help_error_codes" in statements[1][0]
    assert statements[1][1]["severity"] == migration.SEVERITY
    assert statements[1][1]["code"] == migration.CODE
    assert all(";" not in sql for sql, _ in statements)

    statements.clear()
    migration.downgrade()
    assert "replace(body_html" in statements[0][0]
    assert statements[1][1]["severity"] == migration.ORIGINAL_SEVERITY
