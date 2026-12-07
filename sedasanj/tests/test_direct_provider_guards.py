from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import httpx
import pytest
from cryptography.fernet import Fernet

from app.config import Settings
from app.services import meeting_documents, platform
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


async def test_correction_handoff_snapshots_a_route_with_missing_models(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings(tenant_databases_enabled=False))
    session = _session(_rows(correction_provider="bifrost_direct", correction_enabled="true"))

    snapshot = await platform.resolve_provider_settings(
        session, capability="correction", defer_correction_validation=True
    )

    assert snapshot.correction_enabled is True
    assert snapshot.active_ai_provider == "bifrost_direct"
    assert snapshot.correction_text_models == []
    with pytest.raises(ProviderError) as raised:
        await platform.resolve_provider_settings(
            session, capability="correction", provider_override=snapshot.active_ai_provider
        )
    assert raised.value.code == "bifrost_model_missing"


@pytest.mark.parametrize("capability", ["asr", "analysis"])
async def test_chain_step_can_select_a_model_without_a_gateway_default(
    monkeypatch: pytest.MonkeyPatch, capability: str
) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings(tenant_databases_enabled=False))

    runtime = await platform.resolve_provider_settings(
        _session([]),
        capability=capability,
        provider_override="bifrost_direct",
        model_override="test/chain-model",
    )

    assert runtime.active_ai_provider == "bifrost_direct"
    assert (
        getattr(runtime, "asr_model_name" if capability == "asr" else "llm_model")
        == "test/chain-model"
    )


async def test_meeting_document_uses_its_explicit_route_when_the_default_is_incomplete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(platform, "get_settings", lambda: Settings(tenant_databases_enabled=False))
    settings_session = _session(_rows(meeting_provider="ninerouter_direct"))
    document = SimpleNamespace(
        status="queued",
        meeting_id=uuid4(),
        output_type_code="summary",
        output_type_version=1,
        input_values={},
        user_note=None,
    )
    meeting = SimpleNamespace(
        id=document.meeting_id, title="Test", started_at=datetime.now(UTC), duration_ms=0
    )
    rows = MagicMock()
    rows.all.return_value = []
    session = SimpleNamespace(
        get=AsyncMock(side_effect=[document, meeting]),
        execute=AsyncMock(return_value=SimpleNamespace(scalars=lambda: rows)),
    )

    @asynccontextmanager
    async def session_scope(*args: object, **kwargs: object):
        yield session

    async def resolve(_session: object, **kwargs):
        return await platform.resolve_provider_settings(settings_session, **kwargs)

    output_type = SimpleNamespace(
        llm_provider="bifrost_direct",
        llm_model="test/document-model",
        mode="summarize",
        map_instruction="Summarize",
        system_prompt="Summarize this document",
    )
    monkeypatch.setattr(meeting_documents, "session_scope", session_scope)
    monkeypatch.setattr(
        meeting_documents,
        "effective_models",
        AsyncMock(
            return_value={"meeting_provider": "ninerouter_direct", "meeting_block_chars": "1000"}
        ),
    )
    monkeypatch.setattr(meeting_documents, "resolve_provider_settings", resolve)
    monkeypatch.setattr(meeting_documents, "format_transcript", lambda *_: "Synthetic text")
    monkeypatch.setattr(meeting_documents.tenant_ai_instructions, "get", AsyncMock(return_value=""))
    monkeypatch.setattr(
        meeting_documents, "_load_type_version", AsyncMock(return_value=(output_type, {}))
    )

    ctx = await meeting_documents._load_context(uuid4(), uuid4())

    assert ctx is not None
    assert ctx.provider == ctx.runtime.active_ai_provider == "bifrost_direct"
    assert ctx.runtime.llm_model == "test/document-model"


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
