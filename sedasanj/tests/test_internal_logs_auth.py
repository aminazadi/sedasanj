from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app import deps
from app.config import Settings
from app.errors import install_error_handlers
from app.routers import admin_logs, internal_logs
from app.services import logs_console

TOKEN = "internal-logs-test-token-not-for-deployment"


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    settings = Settings(mcp_internal_token=TOKEN, loki_url="http://loki")
    monkeypatch.setattr(internal_logs, "get_settings", lambda: settings)
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(internal_logs.router)
    app.include_router(admin_logs.router)
    app.dependency_overrides[deps.settings_dep] = lambda: settings
    return app


async def test_mcp_tools_work_with_only_an_internal_token(
    api: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = AsyncMock(spec=AsyncSession)
    opened_sessions = []

    @asynccontextmanager
    async def session_scope(tenant_id: None, *, staff: bool) -> AsyncIterator[AsyncSession]:
        opened_sessions.append((tenant_id, staff))
        yield session

    monkeypatch.setattr(internal_logs, "session_scope", session_scope)
    monkeypatch.setattr(
        logs_console, "discover_loki", AsyncMock(return_value={"containers": [], "services": []})
    )
    query = AsyncMock(return_value={"entries": []})
    diagnostics = AsyncMock(return_value={"findings": []})
    monkeypatch.setattr(logs_console, "query_loki", query)
    monkeypatch.setattr(logs_console, "diagnostics", diagnostics)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api),
        base_url="http://api",
        headers={"X-Internal-Token": TOKEN},
    ) as client:
        response = await client.get("/internal/logs/meta")
        assert response.status_code == 200, response.text
        assert response.json()["loki"]["available"]
        response = await client.get("/internal/logs/query?level=error&level=fatal")
        assert response.status_code == 200, response.text
        assert response.json() == {"entries": []}
        assert query.await_args.kwargs["levels"] == ["error", "fatal"]
        assert opened_sessions == []
        response = await client.get("/internal/logs/diagnostics?minutes=60")
        assert response.status_code == 200, response.text
        assert response.json() == {"findings": []}
        assert opened_sessions == [(None, True)]
        assert diagnostics.await_args.args[0] is session
        assert diagnostics.await_args.kwargs["minutes"] == 60


async def test_internal_token_scope_and_rejection(api: FastAPI) -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api), base_url="http://api"
    ) as client:
        for route in ("meta", "query", "diagnostics"):
            for headers in ({}, {"X-Internal-Token": "wrong-token"}):
                response = await client.get(f"/internal/logs/{route}", headers=headers)
                assert response.status_code == 401
                assert response.json()["error"]["code"] == "unauthorized"
            response = await client.get(
                f"/v1/admin/logs/{route}", headers={"X-Internal-Token": TOKEN}
            )
            assert response.status_code == 401
