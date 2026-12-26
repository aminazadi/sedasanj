import base64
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
        voice_enabled=True,
        voice_wg_public_key="",
        voice_gateway_secret=SecretStr(secrets.token_hex(32)),
        voice_turn_secret=SecretStr(secrets.token_hex(32)),
    )
    monkeypatch.setattr(accounts, "get_settings", lambda: settings)
    monkeypatch.setattr(voice, "get_settings", lambda: settings)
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
    peers, routes, targets, tunnels = await accounts.inventory(redis, settings.voice_gateway_secret)
    assert not tunnels
    generation = pipe.set.call_args.args[1]
    assert all(not call.args[0].endswith(":ready") for call in pipe.set.call_args_list)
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
    api_session.scalar.side_effect = ["101", host] * 7
    app.dependency_overrides[tenant_session] = lambda: api_session
    client = TestClient(app)
    status = client.get("/v1/voice/status")
    assert status.headers["cache-control"] == "no-store"
    revision = status.json()["registration_revision"]
    assert revision and client.get("/v1/voice/status").json()["registration_revision"] == revision
    assert status.json() == {
        "registration_revision": revision,
        "enabled": True,
        "extension": "101",
        "ready": True,
        "reason": None,
        "bridge_online": True,
        "gateway_routes_ready": True,
        "trunk_registered": True,
    }
    result = client.post("/v1/voice/credentials")
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["extension"] == "101"
    assert result.json()["username"] in routes
    assert result.json()["password"] in peers
    assert result.json()["relay_only"] is False
    settings.voice_wg_public_key = "configured"
    assert client.post("/v1/voice/credentials").json()["relay_only"] is True
    rotated, _ = accounts.account(settings.voice_gateway_secret, tenant, host, user, "rotated")
    redis.mget.return_value = ["online", "rotated", f"101:{rotated}"]
    updated = client.get("/v1/voice/status")
    assert updated.json()["ready"] and updated.json()["registration_revision"] != revision
    assert rotated not in updated.text
    for values in [[None, generation, binding], ["online", "rotated", binding]]:
        redis.mget.return_value = values
        assert client.post("/v1/voice/credentials").status_code == 503
    redis.mget.return_value = [None]
    assert await accounts.inventory(redis, settings.voice_gateway_secret) == ("", "", {}, [])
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
        [],
    )
    monkeypatch.setattr(
        accounts, "_installations", AsyncMock(return_value=[(tenant, host, module_key)])
    )
    server = base64.b64encode(b"s" * 32).decode()
    public = base64.b64encode(b"p" * 32).decode()
    redis.mget.side_effect = [["live"], ["live"], [generation]]
    redis.eval.side_effect = [None, [public, "10.203.2.3", 1234567890]]
    assert await accounts.inventory(redis, settings.voice_gateway_secret, server) == (
        "",
        "",
        {},
        [],
    )
    private, _, _, leases = await accounts.inventory(redis, settings.voice_gateway_secret, server)
    assert "transport=voice-private\ndeny=0.0.0.0/0\npermit=10.203.2.3/32" in private
    assert "deny=10.203.0.0/16" in private.split("(voice-browser)")[1]
    assert "deny=" not in peers
    assert leases == [
        {
            "username": next(iter(targets)),
            "public_key": public,
            "address": "10.203.2.3",
            "expires_at": 1234567890,
        }
    ]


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
        voice_enabled=True,
        voice_gateway_secret=SecretStr(secrets.token_hex(32)),
        voice_turn_secret=None,
        voice_wg_public_key="",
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
    public = base64.b64encode(b"p" * 32).decode()
    server = base64.b64encode(b"s" * 32).decode()
    app = FastAPI()
    app.include_router(voice.router)
    install_error_handlers(app)
    app.dependency_overrides[voice.ModuleKeyDep.__metadata__[0].dependency] = lambda: principal
    app.dependency_overrides[voice.ApiKeySession.__metadata__[0].dependency] = lambda: session
    client = TestClient(app)
    url = f"/v1/ingest/module/voice/{host}"

    def request(value):
        return client.post(url + "/tunnel", json={"public_key": value})

    assert request(public).status_code == 403
    settings.voice_wg_public_key = server
    assert client.get(url).status_code == 403
    for invalid in (
        server,
        "!" * 44,
        base64.b64encode(bytes(32)).decode(),
        base64.b64encode(b"\xff" * 32).decode(),
    ):
        assert request(invalid).status_code == 403
    control.scalar.return_value = None
    assert request(public).status_code == 403
    redis.eval.assert_not_awaited()
    control.scalar.return_value = uuid4()
    redis.eval.side_effect = ["offline", "conflict", "10.203.3.4"]
    assert request(public).status_code == 503
    assert request(public).status_code == 409
    answer = request(public)
    assert answer.headers["cache-control"] == "no-store"
    payload = answer.json()
    token = payload.pop("relay_token")
    assert len(token) == 64 and bytes.fromhex(token).hex() == token
    assert voice.voice_relay.digest(token) == redis.eval.await_args.args[-1]
    assert payload == {
        **result,
        "address": "10.203.3.4",
        "gateway": "10.203.0.1",
        "endpoint": "voice.sedasanj.ir:51820",
        "public_key": server,
        "expires_in": 90,
    }


@pytest.mark.asyncio
async def test_module_voice_disabled_fails_closed(monkeypatch):
    tenant, host = uuid4(), uuid4()
    principal = Principal(
        kind="api_key", id=uuid4(), tenant_id=tenant, role="agent", key_kind="integration"
    )
    settings = SimpleNamespace(voice_enabled=False)
    monkeypatch.setattr(voice, "get_settings", lambda: settings)
    control_scope = MagicMock()
    redis_connection = MagicMock()
    monkeypatch.setattr(voice, "control_session_scope", control_scope)
    monkeypatch.setattr(voice.ratelimit, "redis_connection", redis_connection)
    session = AsyncMock()

    for request in (
        voice.module_trunk(host, principal, session, voice.Response()),
        voice.module_tunnel(
            host,
            voice.TunnelRequest(public_key=base64.b64encode(b"p" * 32).decode()),
            principal,
            session,
            voice.Response(),
        ),
    ):
        with pytest.raises(voice.ApiError) as denied:
            await request
        assert denied.value.status_code == 503
        assert denied.value.code == "SS-VOICE-0003"
    control_scope.assert_not_called()
    redis_connection.assert_not_called()
    session.scalar.assert_not_awaited()
