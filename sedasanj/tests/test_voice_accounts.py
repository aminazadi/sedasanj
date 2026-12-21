import secrets
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import voice_sync
from app.deps import Principal, current_user, tenant_session
from app.errors import install_error_handlers
from app.routers import voice
from app.services import voice_accounts as accounts


@pytest.mark.asyncio
async def test_gateway_inventory_and_access(monkeypatch, tmp_path):
    tenant, host, user = uuid4(), uuid4(), uuid4()
    settings = SimpleNamespace(
        voice_gateway_secret=SecretStr(secrets.token_hex(32)),
        voice_turn_secret=SecretStr(secrets.token_hex(32)),
    )
    monkeypatch.setattr(accounts, "get_settings", lambda: settings)
    redis = AsyncMock()
    module_key = uuid4()
    redis.mget.side_effect = [["online"], [None]]
    redis.pipeline = MagicMock()
    pipe = MagicMock()
    pipe.execute = AsyncMock()
    redis.pipeline.return_value.__aenter__.return_value = pipe
    monkeypatch.setattr(accounts.ratelimit, "redis_connection", lambda: redis)
    session = AsyncMock()
    session.scalar.return_value = host
    session.execute.return_value = [("101", user)]
    scope = MagicMock()
    scope.return_value.__aenter__.return_value = session
    monkeypatch.setattr(accounts.db, "session_scope", scope)
    monkeypatch.setattr(
        accounts, "_installations", AsyncMock(return_value=[(tenant, host, module_key)])
    )
    peers, routes, targets = await accounts.inventory(redis, settings.voice_gateway_secret)
    generation = pipe.set.call_args.args[1]
    redis.mget.side_effect = None
    binding = next(iter(next(iter(targets.values())).values()))
    redis.mget.return_value = ["online", generation, binding]
    monkeypatch.setattr(voice_sync, "ROOT", tmp_path)
    commands = []
    monkeypatch.setattr(voice_sync, "cli", commands.append)
    voice_sync.apply(peers, routes)
    assert (tmp_path / "voice-peers.conf").stat().st_mode & 0o077 == 0
    assert commands == ["dialplan reload", "module reload res_pjsip.so"]
    app = FastAPI()
    app.include_router(voice.router)
    install_error_handlers(app)
    app.dependency_overrides[current_user] = lambda: Principal(
        kind="user", id=user, tenant_id=tenant, role="operator"
    )
    api_session = AsyncMock()
    api_session.scalar.side_effect = ["101", host] * 4
    app.dependency_overrides[tenant_session] = lambda: api_session
    client = TestClient(app)
    assert client.get("/v1/voice/status").json() == {
        "enabled": True,
        "extension": "101",
        "ready": True,
    }
    result = client.post("/v1/voice/credentials")
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["username"] in routes
    assert result.json()["password"] in peers
    for values in [[None, generation, binding], ["online", "rotated", binding]]:
        redis.mget.return_value = values
        assert client.post("/v1/voice/credentials").status_code == 503
    redis.mget.return_value = [None]
    assert await accounts.inventory(redis, settings.voice_gateway_secret) == ("", "", {})
    bad = uuid4()
    monkeypatch.setattr(
        accounts,
        "_installations",
        AsyncMock(return_value=[(bad, uuid4(), uuid4()), (tenant, host, module_key)]),
    )

    def scoped(t):
        if t == bad:
            raise RuntimeError("tenant offline")
        return scope(t)

    monkeypatch.setattr(accounts.db, "session_scope", scoped)
    redis.mget.side_effect = [["live", "live"], [generation]]
    assert await accounts.inventory(redis, settings.voice_gateway_secret) == (
        peers,
        routes,
        targets,
    )


@pytest.mark.asyncio
async def test_module_trunk_requires_bound_installation_and_live_gateway(monkeypatch):
    tenant, host = uuid4(), uuid4()
    principal = Principal(
        kind="api_key", id=uuid4(), tenant_id=tenant, role="agent", key_kind="integration"
    )
    control = AsyncMock()
    scope = MagicMock()
    scope.return_value.__aenter__.return_value = control
    monkeypatch.setattr(voice, "control_session_scope", scope)
    session, redis = AsyncMock(), AsyncMock()
    monkeypatch.setattr(voice.ratelimit, "redis_connection", lambda: redis)
    settings = SimpleNamespace(
        voice_gateway_secret=SecretStr(secrets.token_hex(32)), voice_turn_secret=None
    )
    monkeypatch.setattr(voice, "get_settings", lambda: settings)
    response = voice.Response()
    control.scalar.return_value = None
    with pytest.raises(voice.ApiError):
        await voice.module_trunk(host, principal, session, response)
    params = control.scalar.await_args.args[0].compile().params.values()
    assert all(
        value in params for value in (tenant, principal.id, str(host), "freepbx-recuploader")
    )
    control.scalar.return_value = uuid4()
    session.scalar.return_value = None
    with pytest.raises(voice.ApiError):
        await voice.module_trunk(host, principal, session, response)
    session.scalar.return_value = uuid4()
    for leases in [(None, "1"), ("sid", None)]:
        redis.mget.return_value = leases
        with pytest.raises(voice.ApiError):
            await voice.module_trunk(host, principal, session, response)
    redis.mget.return_value = ["sid", "1"]
    result = await voice.module_trunk(host, principal, session, response)
    assert response.headers["cache-control"] == "no-store"
    trunk = voice.voice_gateway.trunk_name(tenant, host, principal.id)
    assert voice.voice_gateway.trunk_name(tenant, host, uuid4()) != trunk
    assert result["username"] == trunk
    assert SecretStr(result["password"]) == voice.voice_gateway.password(
        settings.voice_gateway_secret, trunk, "trunk"
    )
