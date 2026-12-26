from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import Principal, current_user, tenant_session
from app.errors import install_error_handlers
from app.models import PbxExtension
from app.routers import voice
from app.services.panel_access import request_sections


def test_voice_access(monkeypatch):
    monkeypatch.setattr(voice, "get_settings", lambda: SimpleNamespace(voice_enabled=True))
    tenant, operator, admin = uuid4(), uuid4(), uuid4()
    row = PbxExtension(id=uuid4(), tenant_id=tenant, extension="101", active=True, user_id=operator)
    session = AsyncMock(spec=AsyncSession)
    monkeypatch.setattr(voice.audit, "record", AsyncMock())
    app = FastAPI()
    app.include_router(voice.router)
    install_error_handlers(app)
    principal = Principal(kind="user", id=operator, tenant_id=tenant, role="operator")
    app.dependency_overrides[current_user] = lambda: principal
    app.dependency_overrides[tenant_session] = lambda: session
    client = TestClient(app)
    status = "/v1/voice/status"
    credentials = "/v1/voice/credentials"
    patch = f"/v1/extensions/{row.id}/voice"
    assert request_sections(status, "GET") == request_sections(credentials, "POST") == ()
    assert request_sections(patch, "PATCH") == ("extensions",)
    disabled = {
        "enabled": False,
        "extension": None,
        "ready": False,
        "reason": None,
        "bridge_online": False,
        "gateway_routes_ready": False,
        "trunk_registered": False,
        "registration_revision": None,
    }
    enabled = {
        "enabled": True,
        "extension": "101",
        "ready": False,
        "reason": None,
        "bridge_online": False,
        "gateway_routes_ready": False,
        "trunk_registered": False,
        "registration_revision": None,
    }
    session.scalar.return_value = None
    response = client.get(status)
    assert response.status_code == 200 and response.json() == disabled
    assert response.headers["cache-control"] == "no-store"
    response = client.post(credentials)
    assert response.status_code == 403 and response.json()["error"]["code"] == "SS-VOICE-0002"
    grant = {"enabled": True, "user_id": str(operator)}
    bridge = "/v1/voice/bridge"
    assert request_sections(bridge, "GET") == request_sections("/v1/module/installations", "GET")
    presence = "/v1/voice/presence"
    assert request_sections(presence, "GET") == ("extensions",)
    assert client.get(presence).status_code == 403
    assert client.get(bridge).status_code == 403
    assert client.get("/v1/voice/operators").status_code == 403
    assert client.patch(patch, json=grant).status_code == 403
    principal = Principal(kind="user", id=admin, tenant_id=tenant, role="org_admin")
    response = client.get(bridge)
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"online": False, "host_uuid": None}
    response = client.get(presence)
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"states": {}}
    redis, host = AsyncMock(), uuid4()
    session.scalar.return_value = host
    monkeypatch.setattr(voice.ratelimit, "redis_connection", lambda: redis)
    redis.get.return_value = "1"
    response = client.get(bridge)
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"online": True, "host_uuid": str(host)}
    redis.get.assert_awaited_once_with(f"pbx:bridge:{tenant}:{host}")
    redis.get.side_effect = ConnectionError
    assert client.get(bridge).json()["error"]["code"] == "SS-VOICE-0004"
    for values in [(None, '{"101":8}'), ("sid", None)]:
        redis.mget.return_value = values
        assert client.get(presence).json() == {"states": {}}
    redis.mget.return_value = ("sid", '{"101":0,"102":8}')
    session.scalars.return_value = ["101"]
    response = client.get(presence)
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"states": {"101": 0}}
    for raw in ("[]", "null", '{"101":"8"}', '{"101":true}'):
        redis.mget.return_value = ("sid", raw)
        assert client.get(presence).json() == {"states": {}}
    key = f"pbx:bridge:{tenant}:{host}"
    redis.mget.assert_awaited_with(key, key + ":states")
    statement = session.scalars.await_args.args[0]
    assert host in statement.compile().params.values()
    assert list(statement.compile().params.values()).count(tenant) == 2
    assert "pbx_extensions.active IS true" in str(statement)
    assert "pbx_extensions.voice_user_id = users.id" in str(statement)
    redis.mget.side_effect = ConnectionError
    assert client.get(presence).json()["error"]["code"] == "SS-VOICE-0005"
    session.scalars.return_value = [operator]
    response = client.get("/v1/voice/operators")
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == [str(operator)]
    for invalid in ("1", "010", "110", "911"):
        row.extension = invalid
        session.scalar.return_value = row
        response = client.patch(patch, json=grant)
        assert response.status_code == 409 and response.json()["error"]["code"] == "SS-VOICE-0001"
        assert row.voice_user_id is None
    row.extension = "101"
    session.scalar.side_effect = [None, row, row, None, row, operator, row]
    assert client.patch(patch, json=grant).status_code == 404
    assert client.patch(patch, json={**grant, "user_id": str(admin)}).status_code == 409
    response = client.patch(patch, json=grant)
    assert response.status_code == 409 and response.json()["error"]["code"] == "SS-VOICE-0001"
    assert row.voice_user_id is None
    assert client.patch(patch, json=grant).json() == enabled
    assert row.voice_user_id == operator
    row.active = False
    assert client.patch(patch, json={"enabled": False}).json() == disabled
    assert row.voice_user_id is None
    principal = Principal(kind="user", id=operator, tenant_id=tenant, role="operator")
    session.scalar.side_effect = None
    session.scalar.return_value = "101"
    assert client.get(status).json() == enabled
    response = client.post(credentials)
    assert response.status_code == 503 and response.json()["error"]["code"] == "SS-VOICE-0003"


def test_voice_disabled_keeps_grant_but_fails_closed(monkeypatch):
    tenant, operator = uuid4(), uuid4()
    principal = Principal(kind="user", id=operator, tenant_id=tenant, role="operator")
    session = AsyncMock(spec=AsyncSession)
    session.scalar.return_value = "101"
    monkeypatch.setattr(voice, "get_settings", lambda: SimpleNamespace(voice_enabled=False))
    app = FastAPI()
    app.include_router(voice.router)
    install_error_handlers(app)
    app.dependency_overrides[current_user] = lambda: principal
    app.dependency_overrides[tenant_session] = lambda: session
    client = TestClient(app)

    response = client.get("/v1/voice/status")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "enabled": True,
        "extension": "101",
        "ready": False,
        "reason": "disabled",
        "bridge_online": False,
        "gateway_routes_ready": False,
        "trunk_registered": False,
        "registration_revision": None,
    }
    for path in ("/v1/voice/credentials", "/v1/voice/ice"):
        response = client.post(path)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "SS-VOICE-0003"
    assert session.scalar.await_count == 3
