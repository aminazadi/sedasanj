"""A store build's payment refusal is documented and keeps the migration chain linear."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from app.errors import ERROR_STATUS
from app.services.help_content import sanitize_help_html

VERSIONS = Path(__file__).parents[1] / "apps/api/alembic/versions"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, VERSIONS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_store_only_refusal_is_registered_and_documented() -> None:
    module = _load("0181_jalase_store_only_help")
    assert module.down_revision == "0180_meeting_diarize_help"
    assert module.CODE == "payment_store_only"
    assert ERROR_STATUS[module.CODE] == 422
    cleaned, plain = sanitize_help_html(module.PARAGRAPH_HTML)
    assert "<h2>" in cleaned and "<p>" in cleaned
    assert module.CODE in plain
    # The next step is an action, not just a status: the article must name the screen.
    assert "پلن و مصرف" in plain


def test_the_revision_continues_the_store_chain_without_a_second_child() -> None:
    """`alembic heads` is the authority; this pins the one thing a new revision can break."""
    modules = [_load(path.stem) for path in VERSIONS.glob("*.py")]
    assert [m.revision for m in modules].count("0181_jalase_store_only_help") == 1
    children = [
        m.revision for m in modules if "0180_meeting_diarize_help" in _downs(m.down_revision)
    ]
    assert children == ["0181_jalase_store_only_help"]


def _downs(value: object) -> tuple[object, ...]:
    return value if isinstance(value, tuple) else (value,)
