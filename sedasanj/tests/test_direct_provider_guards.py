from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.config import Settings
from app.services import platform
from app.services.provider_errors import ProviderError


def _session(rows: list[SimpleNamespace]) -> SimpleNamespace:
    return SimpleNamespace(
        get=AsyncMock(return_value=None),
        execute=AsyncMock(return_value=SimpleNamespace(scalars=lambda: rows)),
    )


def _rows(**values: str) -> list[SimpleNamespace]:
    return [SimpleNamespace(key=key, value=value) for key, value in values.items()]


async def test_direct_provider_without_a_model_fails_explicitly(monkeypatch) -> None:
    # Previously an empty direct model silently reused the local model id, so the gateway
    # answered 400/404 and the panel still looked correctly configured.
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    session = _session(_rows(analysis_provider="ninerouter_direct"))

    with pytest.raises(ProviderError) as error:
        await platform.resolve_provider_settings(session, capability="analysis")

    assert error.value.code == "ninerouter_model_missing"
    assert error.value.retryable is False


async def test_direct_analysis_does_not_overwrite_the_decision_model(monkeypatch) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    session = _session(
        _rows(
            analysis_provider="ninerouter_direct",
            ninerouter_analysis_model="claude-free",
            decision_provider="ninerouter_direct",
            ninerouter_decision_model="decision-model",
        )
    )

    runtime = await platform.resolve_provider_settings(session, capability="analysis")

    assert runtime.active_ai_provider == "ninerouter_direct"
    assert runtime.llm_model == "claude-free"
    assert runtime.decision_model != "claude-free"


async def test_gateway_tagged_models_stay_selectable(monkeypatch) -> None:
    from app.services.voicesanj import _from_gateway

    assert _from_gateway({"source": "9router"})
    assert _from_gateway({"owned_by": "bifrost"})
    assert _from_gateway({"architecture": "9router"})
    assert not _from_gateway({"source": "", "owned_by": "", "architecture": "whisper"})


# --- Speaker diarization ---------------------------------------------------------------
#
# Diarization used to be a fixed aiservice call, so the operator could not choose where the
# speaker analysis of SedaSanj and of the Jalase-Negar app runs. It is now a capability with
# its own provider, model and gateway credentials.


async def test_diarization_defaults_to_aiservice(monkeypatch) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    session = _session(_rows())

    runtime = await platform.resolve_provider_settings(session, capability="diarization")

    assert runtime.diarization_provider == "aiservice"
    assert runtime.active_ai_provider == "aiservice"


async def test_diarization_runs_on_the_selected_gateway(monkeypatch) -> None:
    from cryptography.fernet import Fernet

    from app.services.platform_secrets import encrypt_secret

    key = Fernet.generate_key().decode()
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    monkeypatch.setattr(
        "app.services.platform_secrets.get_settings",
        lambda: Settings(platform_secrets_key=key),
    )
    session = _session(
        _rows(
            diarization_provider="bifrost_direct",
            bifrost_diarization_model="openai/diarize",
            bifrost_base_url="http://bifrost.test",
            bifrost_api_key=encrypt_secret("bifrost-secret"),
        )
    )

    runtime = await platform.resolve_provider_settings(session, capability="diarization")

    assert runtime.diarization_provider == "bifrost_direct"
    assert runtime.active_ai_provider == "bifrost_direct"
    assert runtime.diarization_model == "openai/diarize"
    assert runtime.bifrost_base_url == "http://bifrost.test"


async def test_diarization_on_a_gateway_without_a_model_fails_explicitly(monkeypatch) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    session = _session(_rows(diarization_provider="ninerouter_direct"))

    with pytest.raises(ProviderError) as error:
        await platform.resolve_provider_settings(session, capability="diarization")

    assert error.value.code == "ninerouter_model_missing"
    assert error.value.retryable is False


async def test_the_diarization_choice_does_not_leak_into_the_chat_model(monkeypatch) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    session = _session(
        _rows(
            diarization_provider="ninerouter_direct",
            ninerouter_diarization_model="openai/diarize",
            llm_model="local-chat",
        )
    )

    runtime = await platform.resolve_provider_settings(session, capability="diarization")

    assert runtime.diarization_model == "openai/diarize"
    assert runtime.llm_model == "local-chat"
