from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.errors import ApiError
from app.models import PlatformSetting
from app.routers import admin
from app.schemas import SettingsUpdate
from app.services import contact_summary, platform
from app.services.llm_chain import capability_chain
from app.services.provider_errors import ProviderError
from worker_asr.engine import TinyAsrEngine
from worker_asr.main import _engine_for_job


async def test_local_job_ignores_remote_chain(monkeypatch):
    model = "tinyasr-en-fa-v1"
    base = Settings(asr_engine="tinyasr", tenant_databases_enabled=False)
    monkeypatch.setattr(platform, "get_settings", lambda: base)
    session = AsyncMock()
    rows = MagicMock()
    rows.scalars.return_value.all.return_value = [
        SimpleNamespace(key="asr_ai_provider", value="local"),
        SimpleNamespace(key="asr_model", value=model),
        SimpleNamespace(key="asr_chain", value='[{"provider":"openai_direct"}]'),
    ]
    session.execute.return_value = rows
    values = await platform.effective_models(session)
    assert platform.capability_model(values, "asr") == model
    assert [s.provider for s in capability_chain(values, "asr")] == ["local"]
    selected, _, runtime = await _engine_for_job({}, session, "aiservice", "remote-model")
    assert isinstance(selected, TinyAsrEngine)
    assert runtime.whisper_model == runtime.voicesanj_asr_model == model
    assert selected.model_name == model
    assert runtime.active_ai_provider == "local"
    assert not runtime.call_asr_fallback_models
    rows.scalars.return_value.all.return_value = []
    pinned, _, _ = await _engine_for_job({}, session, "local", model)
    assert isinstance(pinned, TinyAsrEngine)


def test_local_only_applies_to_recognition():
    SettingsUpdate(asr_ai_provider="local", asr_model="tinyasr-en-fa-v1")
    with pytest.raises(ValidationError):
        SettingsUpdate(contact_summary_provider="local")


def _admin_session(monkeypatch, engine):
    settings = Settings(asr_engine=engine, tenant_databases_enabled=False)
    monkeypatch.setattr(platform, "get_settings", lambda: settings)
    monkeypatch.setattr(admin, "get_settings", lambda: settings)
    monkeypatch.setattr(admin.audit, "record", AsyncMock())
    monkeypatch.setattr(admin, "client_ip", lambda _: "127.0.0.1")
    rows = {}
    session = MagicMock()
    session.flush = AsyncMock()
    session.get = AsyncMock(side_effect=lambda table, key: rows.get(key))
    session.add.side_effect = lambda row: rows.update({row.key: row})
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    result.scalars.return_value.all.side_effect = lambda: list(rows.values())
    session.execute = AsyncMock(return_value=result)
    return session


async def test_admin_settings_round_trip(monkeypatch):
    session = _admin_session(monkeypatch, "tinyasr")
    payload = SettingsUpdate(
        asr_ai_provider="local",
        asr_provider="voicesanj",
        asr_model="tinyasr-en-fa-v1",
        contact_summary_enabled=False,
        contact_summary_provider="aiservice",
        contact_summary_model="summary-model",
        contact_summary_history_limit=8,
        contact_summary_route="synchronous",
        contact_summary_prompt="custom",
        openai_contact_summary_model="gpt-example",
        bifrost_contact_summary_model="a/b",
        deepseek_contact_summary_model="deepseek-chat",
        ninerouter_contact_summary_model="test",
        ninerouter_direct_contact_summary_prompt="custom direct",
    )
    await admin.update_platform_settings(payload, MagicMock(), SimpleNamespace(id=uuid4()), session)
    result = await platform.settings_public_view(session)
    assert result["local_asr_available"] is True
    for key, value in payload.model_dump(exclude_none=True, exclude={"asr_provider"}).items():
        assert result[key] == value
    runtime = await platform.resolve_provider_settings(session, capability="contact_summary")
    assert runtime.active_ai_provider == "aiservice"
    assert runtime.voicesanj_llm_model == "summary-model"
    assert runtime.aiservice_chat_path.endswith("/chat/completions")
    remote = await platform.resolve_provider_settings(
        session, capability="asr", provider_override="aiservice"
    )
    assert remote.asr_engine == "voicesanj"


async def test_unavailable_local_never_falls_back_to_remote(monkeypatch):
    session = _admin_session(monkeypatch, "voicesanj")
    assert (await platform.settings_public_view(session))["local_asr_available"] is False
    with pytest.raises(ApiError, match="اجرای محلی"):
        await admin.update_platform_settings(
            SettingsUpdate(asr_ai_provider="local"), MagicMock(), MagicMock(), session
        )
    session.add.assert_not_called()
    session.add(PlatformSetting(key="asr_ai_provider", value="local"))
    with pytest.raises(ProviderError, match="اجرای محلی"):
        await platform.resolve_provider_settings(session, capability="asr")


async def test_direct_summary_does_not_share_local_asr_model(monkeypatch):
    session = _admin_session(monkeypatch, "tinyasr")
    monkeypatch.setattr(platform, "decrypt_secret", lambda _: "test")
    for key, value in {
        "asr_ai_provider": "local",
        "contact_summary_provider": "openai_direct",
        "openai_api_key": "test",
        "openai_contact_summary_model": "example",
        "ninerouter_direct_contact_summary_prompt": "short summary",
    }.items():
        session.add(PlatformSetting(key=key, value=value))
    runtime = await platform.resolve_provider_settings(session, capability="contact_summary")
    assert runtime.active_ai_provider == "openai_direct"
    assert runtime.llm_model == "example"
    assert runtime.ninerouter_direct_prompt == "short summary"


async def test_summary_privacy_and_fallback(monkeypatch):
    session = AsyncMock()
    contact = MagicMock()
    contact.scalar_one_or_none.return_value = SimpleNamespace(
        name="Test", company=None, notes="SECRET"
    )
    calls = MagicMock()
    calls.scalars.return_value.all.return_value = []
    session.execute.side_effect = [contact, calls]
    session.get.return_value = None

    @asynccontextmanager
    async def scope(_tenant):
        yield session

    models = {
        "contact_summary_include_notes": "False",
        "contact_summary_chain": (
            '[{"provider":"aiservice"},{"provider":"openai_direct","model":"test"}]'
        ),
    }
    monkeypatch.setattr(contact_summary, "session_scope", scope)
    monkeypatch.setattr(contact_summary, "effective_models", AsyncMock(return_value=models))
    monkeypatch.setattr(
        contact_summary, "effective_contact_summary_prompt", AsyncMock(return_value="base")
    )
    resolve = AsyncMock()
    monkeypatch.setattr(contact_summary, "resolve_provider_settings", resolve)
    first, second = AsyncMock(), AsyncMock()
    first.complete.side_effect = TimeoutError()
    second.complete.return_value = "done"
    monkeypatch.setattr(contact_summary, "build_client", MagicMock(side_effect=[first, second]))
    assert await contact_summary.generate(uuid4(), "09120000000") == "done"
    assert "SECRET" not in second.complete.await_args.args[0]
    assert resolve.await_args.kwargs["model_override"] == "test"
    first.close.assert_awaited_once()
    second.close.assert_awaited_once()
