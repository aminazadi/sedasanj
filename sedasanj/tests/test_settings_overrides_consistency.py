"""Drift guards for the admin settings surface.

The override catalog (OVERRIDE_KEYS), the admin PATCH schema (SettingsUpdate)
and the public settings view must stay in lock-step. These tests fail whenever
a key is added to one layer without the others, which is how half-configured
admin knobs have historically appeared.
"""

from __future__ import annotations

import inspect

import pytest

from app.config import Settings
from app.schemas import SettingsUpdate
from app.services.platform import OVERRIDE_KEYS, settings_public_view

# Keys whose raw values are secrets: the public view must expose only a
# *_configured flag for them, never the value itself.
SECRET_OVERRIDE_KEYS = {
    "api_key",
    "asr_api_key",
    "decision_api_key",
    "embedding_api_key",
    "ninerouter_api_key",
    "bifrost_api_key",
    "openai_api_key",
    "deepseek_api_key",
}


def test_every_override_key_is_patchable() -> None:
    assert not set(OVERRIDE_KEYS) - set(SettingsUpdate.model_fields)


def test_every_override_key_is_visible_in_public_view() -> None:
    source = inspect.getsource(settings_public_view)
    for key in OVERRIDE_KEYS:
        if key in SECRET_OVERRIDE_KEYS:
            assert f'"{key}_configured"' in source, key
        else:
            assert f'"{key}"' in source, key


def test_every_model_field_is_an_override_key() -> None:
    model_fields = {
        name
        for name in SettingsUpdate.model_fields
        if name.endswith("_model") or name.endswith("_models")
    }
    assert not model_fields - set(OVERRIDE_KEYS)


@pytest.mark.asyncio
async def test_public_view_defaults_cover_new_admin_knobs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """llm_max_tokens / voice sentiment / correction policy render with defaults."""
    from app.services import platform as platform_service

    base = Settings(environment="development")
    monkeypatch.setattr(platform_service, "get_settings", lambda: base)

    class _Result:
        def scalars(self) -> list[object]:
            return []

        def scalar_one_or_none(self) -> None:
            return None

    class FakeSession:
        async def execute(self, statement: object) -> _Result:
            return _Result()

        async def get(self, model: object, key: object) -> None:
            return None

    payload = await settings_public_view(FakeSession())  # type: ignore[arg-type]

    assert payload["llm_max_tokens"] == base.llm_max_tokens
    assert isinstance(payload["llm_max_tokens"], int)
    assert payload["voice_sentiment_enabled"] is base.voice_sentiment_enabled
    assert payload["voice_sentiment_model"] == base.voice_sentiment_model
    assert payload["voice_sentiment_timeout_seconds"] == float(base.voice_sentiment_timeout_seconds)
    assert payload["voice_sentiment_max_concurrent_jobs"] == base.max_concurrent_emotion_jobs
    assert payload["correction_failure_policy"] == "continue_with_source"
    versions = payload["prompt_versions"]
    assert versions == sorted(versions)
    assert versions
    assert all(isinstance(item, str) for item in versions)
