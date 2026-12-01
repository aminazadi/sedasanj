"""``/readyz`` must probe the gateway the LLM steps actually use.

The probe used to read the env ``llm_client`` and the AISERVICE address only, so a
deployment whose analysis capability pointed at a direct gateway reported "ok" while that
gateway was down — the workers then failed every analysis job against a green readiness.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from app.config import Settings
from app.routers import health
from app.services.ai_gateways import NINE_ROUTER
from app.services.provider_errors import ProviderError


def _settings(**updates: Any) -> Settings:
    values: dict[str, Any] = {
        "llm_client": "voicesanj",
        "ninerouter_base_url": "http://9router.test:20128",
        "ninerouter_api_key": "sk-nr-secret",
        "ninerouter_connect_timeout_seconds": 1,
        "ninerouter_read_timeout_seconds": 10,
    }
    values |= updates
    return Settings(**values)


class _Probe:
    """Records the runtime ``/readyz`` resolved and serves a scripted gateway health."""

    def __init__(self, runtime: Settings, *, transport: httpx.AsyncBaseTransport | None = None):
        self.runtime = runtime
        self.transport = transport
        self.capabilities: list[str | None] = []

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        probe = self

        async def resolve(_session: Any, *, capability: str | None = None, **_kwargs: Any):
            probe.capabilities.append(capability)
            return probe.runtime

        @asynccontextmanager
        async def sessionmaker():
            yield SimpleNamespace()

        monkeypatch.setattr(health, "get_sessionmaker", lambda: sessionmaker)
        monkeypatch.setattr(health, "resolve_provider_settings", resolve)
        if self.transport is not None:
            original = health.direct_client

            def build(runtime: Settings):
                client = original(runtime)
                client._client = httpx.AsyncClient(  # noqa: SLF001 - scripted transport
                    transport=self.transport, headers=client._headers
                )
                return client

            monkeypatch.setattr(health, "direct_client", build)


@pytest.mark.asyncio
async def test_a_healthy_direct_gateway_is_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == NINE_ROUTER.health_path
        assert request.headers["authorization"] == "Bearer sk-nr-secret"
        return httpx.Response(200, json={"version": "0.5.2", "status": "ok"})

    runtime = _settings(active_ai_provider=NINE_ROUTER.provider)
    probe = _Probe(runtime, transport=httpx.MockTransport(handler))
    probe.install(monkeypatch)

    assert await health._check_llm() is True
    # The analysis capability decides which gateway and model the LLM steps use.
    assert probe.capabilities == ["analysis"]


@pytest.mark.asyncio
async def test_an_unreachable_direct_gateway_is_not_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    runtime = _settings(active_ai_provider=NINE_ROUTER.provider)
    probe = _Probe(runtime, transport=httpx.MockTransport(handler))
    probe.install(monkeypatch)

    assert await health._check_llm() is False


@pytest.mark.asyncio
async def test_a_gateway_reporting_not_ready_is_not_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    # 9Router answers its health path with 503 while its store dependencies are down.
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"status": "degraded"})

    runtime = _settings(active_ai_provider=NINE_ROUTER.provider)
    probe = _Probe(runtime, transport=httpx.MockTransport(handler))
    probe.install(monkeypatch)

    assert await health._check_llm() is False


@pytest.mark.asyncio
async def test_an_unsafe_gateway_version_is_not_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"version": "0.4.9", "status": "ok"})

    runtime = _settings(active_ai_provider=NINE_ROUTER.provider)
    probe = _Probe(runtime, transport=httpx.MockTransport(handler))
    probe.install(monkeypatch)

    assert await health._check_llm() is False


@pytest.mark.asyncio
async def test_a_gateway_without_credentials_is_not_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    runtime = _settings(active_ai_provider=NINE_ROUTER.provider, ninerouter_api_key="")
    called = False

    def build(_runtime: Settings) -> None:
        nonlocal called
        called = True
        raise ProviderError("ninerouter_configuration", "no key")

    @asynccontextmanager
    async def sessionmaker():
        yield SimpleNamespace()

    async def resolve(_session: Any, **_kwargs: Any) -> Settings:
        return runtime

    monkeypatch.setattr(health, "get_sessionmaker", lambda: sessionmaker)
    monkeypatch.setattr(health, "resolve_provider_settings", resolve)
    monkeypatch.setattr(health, "direct_client", build)

    assert await health._check_llm() is False
    assert called


@pytest.mark.asyncio
async def test_an_unusable_provider_selection_is_not_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    @asynccontextmanager
    async def sessionmaker():
        yield SimpleNamespace()

    async def resolve(_session: Any, **_kwargs: Any) -> Settings:
        raise ProviderError("ninerouter_model_missing", "برای اجرای مستقیم مدل الزامی است.")

    monkeypatch.setattr(health, "get_sessionmaker", lambda: sessionmaker)
    monkeypatch.setattr(health, "resolve_provider_settings", resolve)

    assert await health._check_llm() is False


@pytest.mark.asyncio
async def test_the_aiservice_path_still_probes_its_own_endpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"data": []})

    runtime = _settings(
        active_ai_provider="aiservice",
        voicesanj_base_url="http://aiservice.test:8080",
        voicesanj_api_key="sk-ai-secret",
    )
    probe = _Probe(runtime)
    probe.install(monkeypatch)

    transport = httpx.MockTransport(handler)
    original = httpx.AsyncClient

    def patched(**kwargs: Any) -> httpx.AsyncClient:
        return original(transport=transport, **kwargs)

    monkeypatch.setattr(health.httpx, "AsyncClient", patched)

    assert await health._check_llm() is True
    assert seen == ["http://aiservice.test:8080/v1/models"]
