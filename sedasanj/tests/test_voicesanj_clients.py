from __future__ import annotations

import asyncio
import json
import socket
from unittest.mock import patch

import httpx
import pytest

from app.config import Settings
from app.services.platform import assert_provider_host_public, normalize_provider_base_url
from app.services.provider_errors import ProviderError
from app.services.voicesanj import VoiceSanjClient, correct_transcript
from worker_asr.engine import VoiceSanjEngine, build_engine
from worker_llm.client import VoiceSanjChatClient, build_client


def _voicesanj_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "environment": "development",
        "asr_engine": "voicesanj",
        "llm_client": "voicesanj",
        "voicesanj_base_url": "http://aiservice.voicesanj.ir",
        "voicesanj_api_key": "test-key",
        "voicesanj_asr_model": "buzzasr-persian",
        "voicesanj_llm_model": "dorna-8b-q4_k_m",
        "voicesanj_poll_interval_seconds": 0.01,
        "voicesanj_poll_timeout_seconds": 5.0,
        "llama_server_urls": "http://unused:8081",
        "llm_model": "unused",
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


def test_build_engine_selects_voicesanj() -> None:
    engine = build_engine(_voicesanj_settings())
    assert isinstance(engine, VoiceSanjEngine)
    assert engine.model_name == "buzzasr-persian"


@pytest.mark.parametrize(
    ("url", "normalized"),
    [
        ("http://aiservice.voicesanj.ir", "https://aiservice.voicesanj.ir"),
        ("https://ai.example.com/", "https://ai.example.com"),
        ("http://192.168.1.20:8000", "http://192.168.1.20:8000"),
        ("http://[::1]:8000/", "http://[::1]:8000"),
    ],
)
def test_provider_base_url_accepts_domain_or_ip(url: str, normalized: str) -> None:
    assert normalize_provider_base_url(url) == normalized


@pytest.mark.parametrize(
    "url",
    [
        "https://ai.example.com/v1",
        "http://ai.example.com?token=secret",
        "http://user:secret@ai.example.com",
        "http://169.254.169.254",
        "http://ai.example.com:99999",
        "ftp://ai.example.com",
    ],
)
def test_provider_base_url_rejects_paths_and_invalid_hosts(url: str) -> None:
    with pytest.raises(ValueError):
        normalize_provider_base_url(url)


@pytest.mark.asyncio
async def test_provider_host_rejects_metadata_dns(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_getaddrinfo(host: str, port: object, **kwargs: object) -> list[tuple]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 0))]

    monkeypatch.setattr("app.services.platform.socket.getaddrinfo", fake_getaddrinfo)
    with pytest.raises(ValueError):
        await assert_provider_host_public("http://metadata.google.internal")


@pytest.mark.asyncio
async def test_provider_host_allows_private_compose_names(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_getaddrinfo(host: str, port: object, **kwargs: object) -> list[tuple]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.20", 0))]

    monkeypatch.setattr("app.services.platform.socket.getaddrinfo", fake_getaddrinfo)
    await assert_provider_host_public("http://aiservice")


@pytest.mark.asyncio
async def test_provider_host_rejects_literal_link_local() -> None:
    with pytest.raises(ValueError):
        await assert_provider_host_public("http://169.254.169.254")


def test_build_client_points_at_voicesanj() -> None:
    client = build_client(_voicesanj_settings(voicesanj_poll_timeout_seconds=1800.0))
    assert isinstance(client, VoiceSanjChatClient)
    assert client._base == "http://aiservice.voicesanj.ir"
    assert client._model == "dorna-8b-q4_k_m"
    assert client._poll_timeout == 1470.0
    assert client._client.headers["Authorization"] == "Bearer test-key"
    assert client._client.headers["User-Agent"] == "cbi-voice-analytics/httpx"
    assert client._client.headers["Accept"] == "application/json"


def test_voicesanj_chat_poll_timeout_stays_inside_analysis_deadline() -> None:
    client = VoiceSanjChatClient(
        _voicesanj_settings(
            analysis_timeout_seconds=600.0,
            voicesanj_poll_timeout_seconds=1800.0,
        )
    )
    assert client._poll_timeout == 570.0


async def test_voicesanj_chat_submits_polls_and_fetches_result() -> None:
    seen: dict[str, object] = {}
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.method == "POST":
            seen.update(json.loads(request.content))
            seen["key"] = request.headers["Idempotency-Key"]
            return httpx.Response(202, json={"task_id": "t1", "status": "queued"})
        if request.url.path.endswith("/result"):
            return httpx.Response(
                200,
                json={
                    "object": "chat.completion",
                    "choices": [{"message": {"content": '{"summary":"ok"}'}}],
                    "usage": {"completion_tokens": 4},
                },
            )
        return httpx.Response(200, json={"status": "succeeded"})

    client = VoiceSanjChatClient(_voicesanj_settings())
    await client._client.aclose()
    client._client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        headers={"Authorization": "Bearer test-key"},
    )
    try:
        content = await client.complete("سیستم", "کاربر")
    finally:
        await client.close()

    assert content == '{"summary":"ok"}'
    assert calls == ["/v1/chat/tasks", "/v1/tasks/t1", "/v1/tasks/t1/result"]
    assert isinstance(seen["key"], str)
    assert seen["max_tokens"] == 1200
    assert "response_format" not in seen
    assert "stream" not in seen


async def test_voicesanj_chat_does_not_duplicate_a_rejected_request() -> None:
    requests = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        return httpx.Response(
            504,
            text="<html><title>504 Gateway Time-out</title></html>",
        )

    client = VoiceSanjChatClient(_voicesanj_settings())
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(ProviderError) as caught:
            await client.complete("سیستم", "کاربر")
    finally:
        await client.close()

    assert requests == 1
    assert caught.value.code == "llm_provider_timeout"
    assert "<html>" not in caught.value.detail


async def test_voicesanj_chat_uses_same_idempotency_key_on_retry() -> None:
    keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            keys.append(request.headers["Idempotency-Key"])
            return httpx.Response(202, json={"task_id": "t1"})
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={"choices": [{"message": {"content": "done"}}]})
        return httpx.Response(200, json={"status": "succeeded"})

    for _ in range(2):
        client = VoiceSanjChatClient(_voicesanj_settings(), request_namespace="run-1")
        await client._client.aclose()
        client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        try:
            assert await client.complete("سیستم", "کاربر") == "done"
        finally:
            await client.close()
    assert keys[0] == keys[1]


async def test_voicesanj_chat_rejects_provider_result_url() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(
                202, json={"task_id": "t1", "status_url": "http://127.0.0.1/admin"}
            )
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
        assert request.url.path == "/v1/tasks/t1"
        return httpx.Response(200, json={"status": "succeeded"})

    client = VoiceSanjChatClient(_voicesanj_settings())
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        assert await client.complete("system", "user") == "ok"
    finally:
        await client.close()


async def test_voicesanj_chat_polls_until_queued_task_succeeds() -> None:
    states = iter(["queued", "running", "succeeded"])
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.method == "POST":
            return httpx.Response(202, json={"task_id": "t1"})
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
        return httpx.Response(200, json={"status": next(states)})

    client = VoiceSanjChatClient(_voicesanj_settings())
    client._poll_interval = 0
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        assert await client.complete("system", "user") == "ok"
    finally:
        await client.close()
    assert paths.count("/v1/chat/tasks") == 1
    assert paths.count("/v1/tasks/t1") == 3
    assert paths[-1] == "/v1/tasks/t1/result"


async def test_voicesanj_chat_uses_configured_aiservice_ninerouter_path() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/ninerouter/chat/completions"
        assert json.loads(request.content)["model"] == "chat-model"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "پاسخ"}}]},
        )

    client = VoiceSanjChatClient(
        _voicesanj_settings(aiservice_chat_path="/v1/ninerouter/chat/completions"),
        purpose="chat",
    )
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        content = await client.complete("system", "user", json_object=False, model="chat-model")
    finally:
        await client.close()

    assert content == "پاسخ"


async def test_voicesanj_chat_appends_ninerouter_prompt() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["messages"][0]["content"] == "system\n\nراهنمای تکمیلی"
        return httpx.Response(200, json={"choices": [{"message": {"content": "پاسخ"}}]})

    client = VoiceSanjChatClient(
        _voicesanj_settings(
            aiservice_chat_path="/v1/ninerouter/chat/completions",
            ninerouter_chat_prompt="راهنمای تکمیلی",
        ),
        purpose="chat",
    )
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        assert await client.complete("system", "user", json_object=False) == "پاسخ"
    finally:
        await client.close()


async def test_voicesanj_analysis_uses_configured_aiservice_ninerouter_path() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/ninerouter/chat/completions"
        body = json.loads(request.content)
        assert body["model"] == "analysis-model"
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"sentiment":"neutral"}'}}]},
        )

    client = VoiceSanjChatClient(
        _voicesanj_settings(aiservice_analysis_path="/v1/ninerouter/chat/completions"),
        purpose="analysis",
    )
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        content = await client.complete("system", "user", json_object=True, model="analysis-model")
    finally:
        await client.close()

    assert content == '{"sentiment":"neutral"}'


async def test_voicesanj_analysis_appends_ninerouter_prompt() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["messages"][0]["content"] == "system\n\nدستور تحلیل"
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    client = VoiceSanjChatClient(
        _voicesanj_settings(
            aiservice_analysis_path="/v1/ninerouter/chat/completions",
            ninerouter_analysis_prompt="دستور تحلیل",
        ),
        purpose="analysis",
    )
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        assert await client.complete("system", "user") == "{}"
    finally:
        await client.close()


async def test_voicesanj_chat_rejects_failed_task_without_fetching_result() -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.method == "POST":
            return httpx.Response(202, json={"task_id": "t1"})
        return httpx.Response(200, json={"status": "failed", "error_code": "inference_error"})

    client = VoiceSanjChatClient(_voicesanj_settings())
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(ProviderError, match="inference_error") as caught:
            await client.complete("system", "user")
    finally:
        await client.close()
    assert caught.value.code == "llm_provider_task_failed"
    assert paths == ["/v1/chat/tasks", "/v1/tasks/t1"]


async def test_voicesanj_engine_polls_and_parses_segments(wav_file) -> None:
    path = wav_file(seconds=1.0)
    engine = VoiceSanjEngine(_voicesanj_settings())

    class SubmitResponse:
        status_code = 202
        text = '{"task_id":"t1","status":"queued"}'

        def json(self) -> dict[str, object]:
            return {
                "task_id": "t1",
                "status": "queued",
                "status_url": "/v1/tasks/t1",
                "result_url": "/v1/tasks/t1/result",
            }

    class StatusResponse:
        status_code = 200
        text = '{"status":"succeeded"}'

        def json(self) -> dict[str, object]:
            return {
                "task_id": "t1",
                "status": "succeeded",
                "status_url": "/v1/tasks/t1",
                "result_url": "/v1/tasks/t1/result",
            }

    class ResultResponse:
        status_code = 200
        text = '{"text":"سلام"}'

        def json(self) -> dict[str, object]:
            return {
                "text": "سلام",
                "language": "fa",
                "duration": 1.0,
                "duration_after_vad": 0.9,
                "model": "buzzasr-persian",
                "segments": [{"start": 0.0, "end": 0.7, "text": " سلام "}],
            }

    class FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self._gets = 0

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object):
            assert url.endswith("/v1/audio/transcriptions")
            assert kwargs["headers"]["Authorization"] == "Bearer test-key"
            assert kwargs["data"]["model"] == "buzzasr-persian"
            assert "prompt" not in kwargs["data"]
            assert set(kwargs["data"]) == {
                "model",
                "response_format",
                "beam_size",
                "vad_filter",
                "audio_encoding",
                "uncompressed_audio_bytes",
                "ensure_timestamps",
                "diarize",
                "turn_min_seconds",
                "turn_padding_seconds",
            }
            assert kwargs["data"]["audio_encoding"] == "gzip"
            assert kwargs["files"]["file"][2] == "application/gzip"
            assert set(kwargs["files"]) == {"file"}
            return SubmitResponse()

        async def get(self, url: str, **kwargs: object):
            self._gets += 1
            if url.endswith("/result"):
                return ResultResponse()
            return StatusResponse()

    with patch("app.services.voicesanj.httpx.AsyncClient", FakeClient):
        rows = await engine.transcribe(path)
    assert rows[0].text == "سلام"
    assert rows[0].t_end_ms == 700


async def test_voicesanj_allows_custom_asr_model(wav_file) -> None:
    client = VoiceSanjClient(_voicesanj_settings())

    class RejectedResponse:
        status_code = 400
        text = "{}"

    class FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> RejectedResponse:
            assert url.endswith("/v1/audio/transcriptions")
            assert kwargs["data"]["model"] == "custom-asr"  # type: ignore[index]
            return RejectedResponse()

    with (
        patch("app.services.voicesanj.httpx.AsyncClient", FakeClient),
        pytest.raises(ProviderError),
    ):
        await client.transcribe(wav_file(seconds=1.0), model="  custom-asr  ")

    with pytest.raises(ProviderError) as caught:
        await client.transcribe(wav_file(seconds=1.0), model="   ")

    assert caught.value.code == "asr_provider_model"
    assert caught.value.retryable is False


async def test_voicesanj_multiple_asr_models_use_async_multipart(wav_file) -> None:
    multipart_body = b""

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal multipart_body
        multipart_body = await request.aread()
        return httpx.Response(
            200,
            json={
                "text": "سلام",
                "model": "whisper-large-v3",
                "segments": [{"start": 0.0, "end": 0.5, "text": "سلام"}],
            },
        )

    original_client = httpx.AsyncClient

    def mock_client(*args: object, **kwargs: object) -> httpx.AsyncClient:
        kwargs["transport"] = httpx.MockTransport(handler)
        return original_client(*args, **kwargs)

    client = VoiceSanjClient(_voicesanj_settings())
    with patch("app.services.voicesanj.httpx.AsyncClient", side_effect=mock_client):
        result = await client.transcribe(
            wav_file(seconds=1.0),
            model="whisper-large-v3",
            models=["whisper-large-v3", "buzzasr-persian"],
        )

    assert result["text"] == "سلام"
    assert multipart_body.count(b'name="models"') == 2
    assert b"whisper-large-v3" in multipart_body
    assert b"buzzasr-persian" in multipart_body


async def test_correct_transcript_times_out() -> None:
    settings = _voicesanj_settings(voicesanj_correction_timeout_seconds=0.01)

    async def slow_correction(self: VoiceSanjClient, text: str, *, model: str | None = None) -> str:
        await asyncio.sleep(0.05)
        return "نباید برگردد"

    with (
        patch.object(VoiceSanjClient, "correct_text", slow_correction),
        pytest.raises(TimeoutError),
    ):
        await correct_transcript(settings, "متن خام")


async def test_correct_transcript_rejects_changed_speaker_structure() -> None:
    settings = _voicesanj_settings()

    async def broken_correction(
        self: VoiceSanjClient, text: str, *, model: str | None = None
    ) -> str:
        return "سلام. بفرمایید."

    source = "[caller 00:00] سلام\n[agent  00:01] بفرمایید"
    with (
        patch.object(VoiceSanjClient, "correct_text", broken_correction),
        pytest.raises(ValueError, match="speaker markers"),
    ):
        await correct_transcript(settings, source)


async def test_correct_text_uses_process_endpoint() -> None:
    client = VoiceSanjClient(_voicesanj_settings())

    class SubmitResponse:
        status_code = 202
        text = "{}"

        def json(self) -> dict[str, object]:
            return {
                "task_id": "c1",
                "status": "queued",
                "status_url": "/v1/tasks/c1",
                "result_url": "/v1/tasks/c1/result",
            }

    class StatusResponse:
        status_code = 200
        text = "{}"

        def json(self) -> dict[str, object]:
            return {
                "task_id": "c1",
                "status": "succeeded",
                "result_url": "/v1/tasks/c1/result",
            }

    class ResultResponse:
        status_code = 200
        text = "{}"

        def json(self) -> dict[str, object]:
            return {
                "model": "dorna-8b-q4_k_m",
                "operation": "correction",
                "corrected_text": "متن اصلاح‌شده",
                "uncertain_items": [],
            }

    class FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object):
            assert url.endswith("/v1/text/process")
            assert kwargs["json"]["operation"] == "correction"
            return SubmitResponse()

        async def get(self, url: str, **kwargs: object):
            if url.endswith("/result"):
                return ResultResponse()
            return StatusResponse()

    with patch("app.services.voicesanj.httpx.AsyncClient", FakeClient):
        assert await client.correct_text("متن خام") == "متن اصلاح‌شده"


async def test_voicesanj_list_models() -> None:
    client = VoiceSanjClient(_voicesanj_settings())
    seen: list[str] = []

    class ModelsResponse:
        status_code = 200
        text = '{"data":[]}'

        def json(self) -> dict[str, object]:
            return {
                "data": [
                    {"id": "dorna-8b-q4_k_m", "kind": "llm"},
                    {
                        "id": "custom-llm",
                        "kind": "llm",
                        "owned_by": "openai",
                        "source": "9router",
                    },
                    {"id": "shenava-koochik-v1-5-rnnt", "kind": "asr"},
                    {"id": "embed-live", "kind": "embedding", "owned_by": "9router"},
                    {"id": "decision-live", "kind": "decision"},
                ]
            }

    class HealthResponse:
        status_code = 200
        text = "{}"

        def json(self) -> dict[str, object]:
            return {
                "installed_models": [
                    "dorna-8b-q4_k_m",
                    "shenava-koochik-v1-5-rnnt",
                    "decision-live",
                ]
            }

    class FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, url: str, **kwargs: object) -> object:
            seen.append(url)
            if url.endswith("/v1/models"):
                assert kwargs["params"] == {"kind": "all"}
                return ModelsResponse()
            if url.endswith("/health"):
                return HealthResponse()
            raise AssertionError(url)

    with patch("app.services.voicesanj.httpx.AsyncClient", FakeClient):
        rows = await client.list_models()
    assert any(url.endswith("/v1/models") for url in seen)
    assert any(url.endswith("/health") for url in seen)
    assert not any("/api/models" in url for url in seen)
    by_id = {row["id"]: row for row in rows}
    assert by_id["shenava-koochik-v1-5-rnnt"]["kind"] == "asr"
    assert by_id["shenava-koochik-v1-5-rnnt"]["available"] is True
    assert by_id["dorna-8b-q4_k_m"]["kind"] == "llm"
    assert by_id["custom-llm"]["kind"] == "llm"
    assert by_id["custom-llm"]["available"] is True
    assert by_id["embed-live"]["kind"] == "embedding"
    assert by_id["embed-live"]["available"] is True
    assert by_id["decision-live"]["kind"] == "decision"
    assert "buzzasr-persian" not in by_id


async def test_voicesanj_validate_api_key_uses_user_endpoint() -> None:
    client = VoiceSanjClient(_voicesanj_settings())
    seen: list[str] = []

    class OkResponse:
        status_code = 200
        text = '{"data":[]}'

        def json(self) -> dict[str, object]:
            return {"data": []}

    class FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, url: str, **kwargs: object) -> OkResponse:
            seen.append(url)
            assert kwargs["headers"]["Authorization"] == "Bearer test-key"
            return OkResponse()

    with patch("app.services.voicesanj.httpx.AsyncClient", FakeClient):
        await client.validate_api_key()
    assert seen == ["http://aiservice.voicesanj.ir/v1/models"]


def test_sync_route_read_timeout_covers_local_model_generation() -> None:
    sync = VoiceSanjChatClient(
        _voicesanj_settings(
            aiservice_analysis_path="/v1/chat/completions",
            voicesanj_sync_read_timeout_seconds=120.0,
        )
    )
    durable = VoiceSanjChatClient(_voicesanj_settings(aiservice_analysis_path="/v1/chat/tasks"))
    assert sync._client.timeout.read == 120.0
    assert durable._client.timeout.read == 30.0


async def test_native_tool_call_timeout_becomes_a_provider_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow local model", request=request)

    client = VoiceSanjChatClient(
        _voicesanj_settings(aiservice_analysis_path="/v1/chat/completions")
    )
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderError) as raised:
        await client.complete_with_tools("system", "user", [{"type": "function"}])
    assert raised.value.code == "llm_provider_timeout"
    assert raised.value.retryable is True
    await client.close()


def _client_for_polling(**overrides: object) -> VoiceSanjClient:
    client = VoiceSanjClient(_voicesanj_settings(**overrides))
    client._poll_interval = 0.001
    return client


async def test_stable_asr_key_is_deterministic_and_option_sensitive() -> None:
    from app.services.voicesanj import stable_asr_key

    form: dict[str, str | list[str]] = {"model": "m", "beam_size": "5"}
    assert stable_asr_key("abc", form, 0) == stable_asr_key("abc", dict(form), 0)
    assert stable_asr_key("abc", form, 0) != stable_asr_key("abc", form, 1)
    assert stable_asr_key("abc", form, 0) != stable_asr_key("abd", form, 0)
    assert stable_asr_key("abc", form, 0) != stable_asr_key("abc", {**form, "beam_size": "1"}, 0)


async def test_poll_survives_transient_errors_and_keeps_the_same_task() -> None:
    calls = {"status": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={"text": "ok", "segments": []})
        calls["status"] += 1
        if calls["status"] == 1:
            raise httpx.ConnectError("down")
        if calls["status"] == 2:
            return httpx.Response(503, headers={"Retry-After": "0"}, json={"error": "busy"})
        return httpx.Response(200, json={"task_id": "t1", "status": "succeeded"})

    client = _client_for_polling()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        result = await client._await_task(http, {"task_id": "t1", "status": "queued"}, kind="asr")
    assert result["text"] == "ok"
    assert calls["status"] == 3


async def test_poll_gives_up_retryably_after_a_long_outage() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    client = _client_for_polling()
    client._outage_tolerance = 0.0
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(ProviderError) as caught:
            await client._await_task(http, {"task_id": "t1", "status": "queued"}, kind="asr")
    assert caught.value.code == "asr_provider_unreachable"
    assert caught.value.retryable is True


async def test_long_queue_wait_is_not_a_processing_timeout() -> None:
    states = iter(["queued", "queued", "queued", "running", "succeeded"])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={"text": "ok", "segments": []})
        return httpx.Response(200, json={"task_id": "t1", "status": next(states)})

    client = _client_for_polling()
    client._poll_timeout = 0.05  # processing budget is tiny; queued time must not consume it
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        result = await client._await_task(http, {"task_id": "t1", "status": "queued"}, kind="asr")
    assert result["text"] == "ok"


async def test_queue_wait_has_its_own_ceiling() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"task_id": "t1", "status": "queued"})

    client = _client_for_polling()
    client._queue_wait_timeout = 0.02
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(RuntimeError, match="waited too long"):
            await client._await_task(http, {"task_id": "t1", "status": "queued"}, kind="asr")


async def test_asr_resubmits_when_key_matches_a_stale_failed_task(wav_file) -> None:
    path = wav_file(seconds=1.0)
    keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            keys.append(request.headers["Idempotency-Key"])
            if len(keys) == 1:
                return httpx.Response(
                    202, json={"task_id": "old", "status": "failed", "error": "boom"}
                )
            return httpx.Response(200, json={"text": "hello", "segments": []})
        raise AssertionError(request.url)

    client = _client_for_polling()
    real = httpx.AsyncClient

    def factory(*args: object, **kwargs: object) -> httpx.AsyncClient:
        kwargs["transport"] = httpx.MockTransport(handler)
        return real(*args, **kwargs)  # type: ignore[arg-type]

    import app.services.voicesanj as module

    original = module.httpx.AsyncClient
    module.httpx.AsyncClient = factory  # type: ignore[assignment,misc]
    try:
        result = await client.transcribe(path, model="buzzasr-persian")
    finally:
        module.httpx.AsyncClient = original  # type: ignore[misc]
    assert result["text"] == "hello"
    assert len(keys) == 2 and keys[0] != keys[1]
    assert keys[0].endswith("-g0") and keys[1].endswith("-g1")
