"""Bifrost speaks the same inference contract as 9Router but a different control plane."""

from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.services.ai_gateways import BIFROST, NINE_ROUTER
from app.services.ninerouter import BifrostClient, direct_client, is_direct
from app.services.provider_errors import ProviderError
from worker_llm.client import LlamaClient


def _settings(**updates: object) -> Settings:
    return Settings(
        environment="development",
        bifrost_base_url="http://bifrost.test:8080",
        bifrost_api_key="sk-bf-super-secret",
        bifrost_connect_timeout_seconds=1,
        bifrost_read_timeout_seconds=10,
    ).model_copy(update=updates)


def _client(handler: httpx.MockTransport) -> BifrostClient:
    client = BifrostClient(_settings())
    client._client = httpx.AsyncClient(  # noqa: SLF001 - contract-test transport
        transport=handler,
        headers=client._headers,  # noqa: SLF001 - preserve production headers
    )
    return client


def test_bifrost_is_a_direct_provider() -> None:
    assert is_direct(BIFROST.provider)
    assert is_direct(NINE_ROUTER.provider)
    assert not is_direct("aiservice")


def test_direct_client_picks_the_active_gateway() -> None:
    bifrost = direct_client(_settings(active_ai_provider="bifrost_direct"))
    nine_router = direct_client(
        _settings(
            active_ai_provider="ninerouter_direct",
            ninerouter_base_url="https://router.test",
            ninerouter_api_key="9r_secret",
        )
    )
    assert isinstance(bifrost, BifrostClient)
    assert bifrost.flavor is BIFROST
    assert nine_router.flavor is NINE_ROUTER


@pytest.mark.asyncio
async def test_health_uses_the_bifrost_endpoint_without_a_version_gate() -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        assert request.headers["Authorization"] == "Bearer sk-bf-super-secret"
        return httpx.Response(200, json={"status": "ok", "components": {}})

    client = _client(httpx.MockTransport(handler))
    try:
        health = await client.health()
    finally:
        await client.close()

    assert paths == ["/health"]
    assert health == {"status": "ok", "components": {}}


@pytest.mark.asyncio
async def test_health_reports_an_unreachable_gateway_on_503() -> None:
    client = _client(httpx.MockTransport(lambda request: httpx.Response(503, json={})))
    try:
        with pytest.raises(ProviderError) as excinfo:
            await client.health()
    finally:
        await client.close()
    assert excinfo.value.code == "gateway_unreachable"


@pytest.mark.asyncio
async def test_model_catalog_is_filtered_from_the_single_list() -> None:
    rows = [
        {"id": "openai/gpt-4o-mini"},
        {"id": "openai/whisper-1", "description": "speech to text"},
        {"id": "openai/text-embedding-3-small"},
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        return httpx.Response(200, json={"data": rows})

    client = _client(httpx.MockTransport(handler))
    try:
        chat = await client.list_models("chat")
        stt = await client.list_models("stt")
        embedding = await client.list_models("embedding")
    finally:
        await client.close()

    assert [row["id"] for row in chat] == ["openai/gpt-4o-mini"]
    assert [row["id"] for row in stt] == ["openai/whisper-1"]
    assert [row["id"] for row in embedding] == ["openai/text-embedding-3-small"]


@pytest.mark.asyncio
async def test_a_bare_model_id_is_rejected_before_spending_a_request() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(200, json={"data": []})

    client = _client(httpx.MockTransport(handler))
    try:
        with pytest.raises(ProviderError) as excinfo:
            await client.chat({"model": "gpt-4o-mini", "messages": []})
    finally:
        await client.close()

    assert excinfo.value.code == "bifrost_model_format"
    assert calls == []


def test_shared_llm_client_reports_missing_bifrost_credentials() -> None:
    with pytest.raises(ProviderError) as raised:
        LlamaClient(_settings(active_ai_provider="bifrost_direct", openai_api_key=None))

    assert raised.value.code == "bifrost_configuration"
    assert raised.value.retryable is False


@pytest.mark.parametrize("mode", ["complete", "tools", "stream"])
async def test_shared_llm_client_validates_the_requested_bifrost_model(mode: str) -> None:
    settings = _settings(
        active_ai_provider="bifrost_direct",
        llama_server_urls="http://bifrost.test:8080",
        openai_api_key="synthetic-credential",
        llm_model="openai/default",
    )
    client = LlamaClient(settings)
    await client._client.aclose()  # noqa: SLF001 - replace the transport for this test

    def unexpected_request(request: httpx.Request) -> httpx.Response:
        pytest.fail("An invalid Bifrost model must be rejected before making a request")

    client._client = httpx.AsyncClient(transport=httpx.MockTransport(unexpected_request))  # noqa: SLF001
    try:
        with pytest.raises(ProviderError) as raised:
            if mode == "stream":
                async for _ in client.stream("system", "user", model="bare-model"):
                    pass
            elif mode == "tools":
                await client.complete_with_tools("system", "user", [], model="bare-model")
            else:
                await client.complete("system", "user", model="bare-model")
    finally:
        await client.close()

    assert raised.value.code == "bifrost_model_format"
    assert raised.value.retryable is False


@pytest.mark.asyncio
async def test_chat_accepts_a_provider_prefixed_model() -> None:
    bodies: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(request.content.decode())
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-1",
                "model": "openai/gpt-4o-mini",
                "choices": [{"message": {"role": "assistant", "content": "ok"}, "index": 0}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 1},
            },
        )

    client = _client(httpx.MockTransport(handler))
    try:
        payload = await client.chat(
            {"model": "openai/gpt-4o-mini", "messages": [{"role": "user", "content": "hi"}]}
        )
    finally:
        await client.close()

    assert payload["choices"][0]["message"]["content"] == "ok"
    assert "openai/gpt-4o-mini" in bodies[0]
