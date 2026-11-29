"""The admin route check must explain why a capability would not reach 9Router."""

from __future__ import annotations

from typing import Any

import pytest

from app.routers import admin as admin_router
from app.services.provider_errors import ProviderError

pytestmark = pytest.mark.asyncio


class _Client:
    def __init__(
        self,
        models: dict[str, list[str]] | None = None,
        error: ProviderError | None = None,
    ) -> None:
        self._models = models or {}
        self._error = error
        self.closed = False

    async def health(self) -> dict[str, Any]:
        if self._error is not None:
            raise self._error
        return {"ok": True, "version": "0.5.123"}

    async def list_models(self, kind: str) -> list[dict[str, Any]]:
        if self._error is not None:
            raise self._error
        return [{"id": model_id} for model_id in self._models.get(kind, [])]

    async def close(self) -> None:
        self.closed = True


def _patch(monkeypatch: pytest.MonkeyPatch, values: dict[str, str], client: _Client) -> None:
    async def fake_effective_models(session: Any) -> dict[str, str]:
        return values

    async def fake_runtime(session: Any, payload: Any = None) -> Any:
        return object()

    monkeypatch.setattr(admin_router, "effective_models", fake_effective_models)
    monkeypatch.setattr(admin_router, "_ninerouter_runtime", fake_runtime)
    monkeypatch.setattr(admin_router, "NineRouterClient", lambda settings: client)


def _item(result: dict[str, Any], capability: str) -> dict[str, Any]:
    return next(row for row in result["capabilities"] if row["capability"] == capability)


async def test_route_check_reports_local_providers_without_touching_the_gateway(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client()
    _patch(monkeypatch, {}, client)

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    assert result["gateway"] is None
    assert result["gateways"] == []
    assert result["ok"] is True
    assert {row["status"] for row in result["capabilities"]} == {"local"}
    assert client.closed is False


async def test_route_check_accepts_a_model_that_the_gateway_lists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(models={"chat": ["Claude-free-opencode"]})
    _patch(
        monkeypatch,
        {
            "analysis_provider": "ninerouter_direct",
            "ninerouter_analysis_model": "Claude-free-opencode",
        },
        client,
    )

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    assert result["gateway"] == {
        "provider": "ninerouter_direct",
        "label": "9Router",
        "status": "connected",
        "url": "",
        "version": "0.5.123",
        "message": "",
    }
    assert _item(result, "analysis") == {
        "capability": "analysis",
        "provider": "ninerouter_direct",
        "gateway": "9Router",
        "model": "Claude-free-opencode",
        "status": "ok",
        "code": None,
        "message": "",
        "steps": [
            {
                "provider": "ninerouter_direct",
                "label": "9Router",
                "model": "Claude-free-opencode",
                "mode": "sync",
                "status": "ok",
                "code": None,
                "message": "",
            }
        ],
    }
    assert result["ok"] is True
    assert client.closed is True


async def test_route_check_flags_a_model_missing_from_the_gateway_catalog(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(models={"chat": ["some-other-model"]})
    _patch(
        monkeypatch,
        {"assistant_provider": "ninerouter_direct", "ninerouter_assistant_model": "ghost-model"},
        client,
    )

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    item = _item(result, "assistant")
    assert item["status"] == "error"
    assert item["code"] == "gateway_model_missing"
    assert "ghost-model" in item["message"]
    assert result["ok"] is False


async def test_route_check_requires_a_direct_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(models={"chat": ["Claude-free-opencode"]})
    _patch(monkeypatch, {"decision_provider": "ninerouter_direct"}, client)

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    item = _item(result, "decision")
    assert item["code"] == "ninerouter_model_missing"
    assert result["ok"] is False


async def test_route_check_reports_an_unreachable_gateway(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(error=ProviderError("gateway_unreachable", "اتصال برقرار نشد", retryable=True))
    _patch(
        monkeypatch,
        {"asr_ai_provider": "ninerouter_direct", "ninerouter_asr_model": "openai/whisper-1"},
        client,
    )

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    assert result["gateway"]["status"] == "unreachable"
    assert _item(result, "asr")["code"] == "gateway_unreachable"
    assert _item(result, "analysis")["status"] == "local"
    assert client.closed is True


async def test_route_check_takes_the_first_correction_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(models={"chat": ["first-model", "second-model"]})
    _patch(
        monkeypatch,
        {
            "correction_provider": "ninerouter_direct",
            "ninerouter_correction_models": '["first-model", "second-model"]',
        },
        client,
    )

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    assert _item(result, "correction")["model"] == "first-model"
    assert _item(result, "correction")["status"] == "ok"


async def test_route_check_walks_the_stored_chain_and_flags_a_dead_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(models={"chat": ["Claude-free-opencode"]})
    _patch(
        monkeypatch,
        {
            "analysis_chain": (
                '[{"provider": "ninerouter_direct", "model": "Claude-free-opencode"},'
                ' {"provider": "ninerouter_direct", "model": "ghost-model"}]'
            )
        },
        client,
    )

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    item = _item(result, "analysis")
    assert item["status"] == "ok"
    assert [step["status"] for step in item["steps"]] == ["ok", "error"]
    assert item["steps"][1]["code"] == "gateway_model_missing"
    assert result["ok"] is False


async def test_route_check_lists_a_local_fallback_as_local(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _Client(models={"chat": ["Claude-free-opencode"]})
    _patch(
        monkeypatch,
        {
            "analysis_chain": (
                '[{"provider": "ninerouter_direct", "model": "Claude-free-opencode"},'
                ' {"provider": "aiservice", "model": ""}]'
            )
        },
        client,
    )

    result = await admin_router.check_provider_routes(staff=object(), session=object())

    item = _item(result, "analysis")
    assert [step["mode"] for step in item["steps"]] == ["sync", "durable"]
    assert item["steps"][1]["status"] == "local"
    assert result["ok"] is True
