from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from cryptography.fernet import Fernet

from app.config import Settings
from app.services import platform
from app.services.platform_secrets import encrypt_secret
from app.services.provider_errors import ProviderError
from worker_llm import main as llm_main
from worker_llm.client import LlamaClient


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


@pytest.mark.parametrize("gateway", ["ninerouter", "bifrost"])
@pytest.mark.parametrize("status", [200, 402])
async def test_direct_analysis_uses_the_gateway_from_admin_settings(
    monkeypatch: pytest.MonkeyPatch, gateway: str, status: int
) -> None:
    settings = Settings(
        llm_client="llama",
        platform_secrets_key=Fernet.generate_key().decode(),
        tenant_databases_enabled=False,
        worker_metrics_port=0,
    )
    monkeypatch.setattr(platform, "get_settings", lambda: settings)
    monkeypatch.setattr("app.services.platform_secrets.get_settings", lambda: settings)
    monkeypatch.setattr(llm_main, "get_settings", lambda: settings)
    monkeypatch.setattr(llm_main, "configure_logging", lambda *args: None)
    monkeypatch.setattr(llm_main, "start_metrics_server", lambda *args: None)
    monkeypatch.setattr(llm_main, "_report", AsyncMock())
    monkeypatch.setattr(LlamaClient, "_record", AsyncMock())
    content = json.dumps(
        {
            "summary": "Test summary",
            "sentiment": {"overall": "neutral", "score": 0},
            "intent": "other",
        }
    )
    response = (
        {"choices": [{"message": {"content": content}}]}
        if status == 200
        else {"error": {"code": "insufficient_balance_error"}}
    )
    post = AsyncMock(return_value=httpx.Response(status, json=response))
    monkeypatch.setattr(LlamaClient, "_post_chat", post)
    ctx = {}
    await llm_main.startup(ctx)

    session = _session(
        _rows(
            analysis_provider=f"{gateway}_direct",
            **{
                f"{gateway}_base_url": "https://gateway.test",
                f"{gateway}_analysis_model": "test/analysis-model",
                f"{gateway}_api_key": encrypt_secret("synthetic-credential"),
            },
        )
    )
    runtime = await platform.resolve_provider_settings(session, capability="analysis")
    analysis = llm_main._run_model_analysis(
        client=ctx["client"],
        runtime=runtime,
        tenant_id=uuid4(),
        call_id=uuid4(),
        text="Synthetic transcript.",
        prompt_version="extract-fa-v3",
        system_prompt=None,
        memory_context=None,
        model=runtime.llm_model,
        run_id=uuid4(),
    )
    if status == 200:
        result, _ = await analysis
        assert result.summary == "Test summary"
    else:
        with pytest.raises(ProviderError) as error:
            await analysis
        assert error.value.code == "llm_provider_credit"
        assert error.value.retryable is False

    post.assert_awaited_once()
    url, body = post.call_args.args
    assert url == "https://gateway.test/v1/chat/completions"
    assert body["model"] == "test/analysis-model"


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
