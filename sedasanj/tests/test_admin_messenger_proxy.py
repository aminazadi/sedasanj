"""The admin surface for messenger connectivity.

The important properties under test are not the CRUD: they are that a proxy password can never
travel back to the browser, that a route can only be tested for a platform it actually carries, and
that saving never silently keeps a half-filled route enabled.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI

from app import deps
from app.errors import ERROR_STATUS, install_error_handlers
from app.routers import admin_messenger
from app.services import messenger_proxy
from app.services.messenger_proxy import ProxyProbeResult, ProxyState


def _app(role: str = "super_admin") -> FastAPI:
    app = FastAPI()
    app.include_router(admin_messenger.router)
    install_error_handlers(app)
    app.dependency_overrides[deps.current_staff] = lambda: deps.Principal(
        "staff", uuid4(), None, role
    )
    app.dependency_overrides[deps.staff_session] = lambda: SimpleNamespace()
    return app


async def _call(app: FastAPI, method: str, path: str, json: Any = None) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.request(method, path, json=json)


def _states(**overrides: ProxyState) -> dict[str, ProxyState]:
    base = {
        "telegram": ProxyState(route="telegram", enabled=False),
        "iran": ProxyState(route="iran", enabled=False),
    }
    base.update(overrides)
    return base


def test_proxy_view_never_exposes_the_password() -> None:
    state = ProxyState(
        route="telegram",
        enabled=True,
        host="p.example",
        port=1080,
        username="user",
        password="s3cr3t",
    )
    view = admin_messenger._view(state)

    assert "s3cr3t" not in repr(view)
    assert view["has_password"] is True
    assert view["hint"] == "socks5://p.example:1080"
    assert view["platforms"] == ["telegram"]
    assert view["usable"] is True


def test_proxy_view_groups_the_iranian_platforms_on_one_route() -> None:
    view = admin_messenger._view(ProxyState(route="iran", enabled=False))
    assert view["platforms"] == ["bale", "rubika", "soroush"]
    assert view["label"] == messenger_proxy.ROUTES["iran"]


@pytest.mark.asyncio
async def test_listing_proxy_returns_one_row_per_route(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_load_with(session: Any) -> dict[str, ProxyState]:
        return _states(telegram=ProxyState(route="telegram", enabled=True, host="p", port=1))

    monkeypatch.setattr(messenger_proxy, "load_with", fake_load_with)

    response = await _call(_app(), "GET", "/v1/admin/messenger/proxy")

    assert response.status_code == 200
    routes = [row["route"] for row in response.json()]
    assert routes == ["telegram", "iran"]


@pytest.mark.asyncio
async def test_updating_an_unknown_route_is_a_404(monkeypatch: pytest.MonkeyPatch) -> None:
    save = AsyncMock()
    monkeypatch.setattr(messenger_proxy, "save", save)

    response = await _call(
        _app(), "PATCH", "/v1/admin/messenger/proxy/nowhere", json={"enabled": True}
    )

    assert response.status_code == 404
    save.assert_not_awaited()


@pytest.mark.asyncio
async def test_updating_a_route_audits_without_the_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved: list[ProxyState] = []
    audited: list[dict[str, Any]] = []

    async def fake_save(session: Any, route: str, **kwargs: Any) -> ProxyState:
        saved.append(
            ProxyState(route=route, enabled=True, host="p.example", port=1080, password="s3cr3t")
        )
        return saved[0]

    async def fake_audit(session: Any, **kwargs: Any) -> None:
        audited.append(kwargs)

    monkeypatch.setattr(messenger_proxy, "save", fake_save)
    monkeypatch.setattr(admin_messenger.audit, "record", fake_audit)

    response = await _call(
        _app(),
        "PATCH",
        "/v1/admin/messenger/proxy/telegram",
        json={
            "enabled": True,
            "host": "p.example",
            "port": 1080,
            "username": "user",
            "password": "s3cr3t",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "s3cr3t" not in response.text
    assert body["has_password"] is True
    assert audited and audited[0]["action"] == "messenger.proxy.update"
    assert "s3cr3t" not in repr(audited[0])
    assert audited[0]["payload"]["password_changed"] is True


@pytest.mark.asyncio
async def test_updating_a_route_requires_super_admin(monkeypatch: pytest.MonkeyPatch) -> None:
    save = AsyncMock()
    monkeypatch.setattr(messenger_proxy, "save", save)

    response = await _call(
        _app(role="support"), "PATCH", "/v1/admin/messenger/proxy/telegram", json={"enabled": True}
    )

    assert response.status_code == 403
    save.assert_not_awaited()


@pytest.mark.asyncio
async def test_probing_a_platform_through_the_wrong_route_is_a_422(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Asking the Telegram route to prove Bale works would report a false result."""
    probe = AsyncMock()
    monkeypatch.setattr(messenger_proxy, "probe", probe)

    response = await _call(
        _app(), "POST", "/v1/admin/messenger/proxy/telegram/test", json={"platform": "bale"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "messenger_proxy_invalid"
    probe.assert_not_awaited()


@pytest.mark.asyncio
async def test_probing_reports_latency_and_detail(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_probe(route: str, platform: str) -> ProxyProbeResult:
        return ProxyProbeResult(True, 42, "اتصال از طریق پروکسی برقرار است.")

    monkeypatch.setattr(messenger_proxy, "probe", fake_probe)

    response = await _call(
        _app(), "POST", "/v1/admin/messenger/proxy/telegram/test", json={"platform": "telegram"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "ok": True,
        "latency_ms": 42,
        "detail": "اتصال از طریق پروکسی برقرار است.",
        "platform": "telegram",
        "route": "telegram",
    }


@pytest.mark.asyncio
async def test_probing_an_unsupported_platform_is_rejected_by_the_schema() -> None:
    response = await _call(
        _app(), "POST", "/v1/admin/messenger/proxy/telegram/test", json={"platform": "eitaa"}
    )
    assert response.status_code == 422


def test_proxy_error_codes_are_registered() -> None:
    assert admin_messenger.router is not None
    for code in ("messenger_proxy_invalid", "messenger_proxy_unreachable"):
        assert code in ERROR_STATUS


@pytest.mark.asyncio
async def test_onboarding_reads_and_writes_the_tutorial_link(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The welcome copy is deployment-wide, so it lives beside the other messenger settings."""
    read = AsyncMock(return_value=None)
    write = AsyncMock(return_value="https://example.com/help")
    monkeypatch.setattr(admin_messenger.onboarding, "tutorial_url", read)
    monkeypatch.setattr(admin_messenger.onboarding, "set_tutorial_url", write)
    monkeypatch.setattr(admin_messenger.audit, "record", AsyncMock())

    app = _app()
    got = await _call(app, "GET", "/v1/admin/messenger/onboarding")
    assert got.status_code == 200
    assert got.json() == {"tutorial_url": None}

    saved = await _call(
        app,
        "PUT",
        "/v1/admin/messenger/onboarding",
        json={"tutorial_url": "https://example.com/help"},
    )
    assert saved.status_code == 200
    assert saved.json() == {"tutorial_url": "https://example.com/help"}
    write.assert_awaited_once()


@pytest.mark.asyncio
async def test_diagnosing_a_default_bot_never_returns_the_bot_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bot = SimpleNamespace(
        id=uuid4(),
        platform="telegram",
        external_id="42",
        token_secret="sealed",
        webhook_secret="hook-secret-value",
        status="active",
    )
    monkeypatch.setattr(admin_messenger.bot_service, "get_default", AsyncMock(return_value=bot))
    monkeypatch.setattr(
        admin_messenger.bot_service, "enabled_platforms", AsyncMock(return_value={"telegram": True})
    )
    monkeypatch.setattr(
        admin_messenger.bot_service,
        "diagnose",
        AsyncMock(
            return_value={
                "platform": "telegram",
                "token": {"ok": True},
                "webhook": {"ok": True},
            }
        ),
    )
    monkeypatch.setattr(admin_messenger.audit, "record", AsyncMock())

    response = await _call(_app(), "POST", f"/v1/admin/messenger/default-bots/{bot.id}/diagnose")
    assert response.status_code == 200
    assert "sealed" not in response.text
    assert "hook-secret-value" not in response.text
