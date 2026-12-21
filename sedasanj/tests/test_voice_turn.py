import base64
import hmac
import secrets
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.deps import Principal, current_user, tenant_session
from app.errors import install_error_handlers
from app.routers import voice
from app.services import voice_turn


def test_ice_authorization_and_turn_rest(monkeypatch):
    tenant, operator = uuid4(), uuid4()
    principal = Principal(kind="user", id=operator, tenant_id=tenant, role="operator")
    app = FastAPI()
    app.include_router(voice.router)
    install_error_handlers(app)
    app.dependency_overrides[current_user] = lambda: principal
    app.dependency_overrides[tenant_session] = lambda: AsyncMock()
    client = TestClient(app)
    status = voice.VoiceStatus()
    monkeypatch.setattr(voice, "voice_status", AsyncMock(return_value=status))
    settings = SimpleNamespace(voice_turn_secret=None)
    monkeypatch.setattr(voice_turn, "get_settings", lambda: settings)
    monkeypatch.setattr(voice_turn, "time", SimpleNamespace(time=lambda: 1000))
    url = "/v1/voice/ice"
    assert client.post(url).status_code == 403
    status.enabled = True
    assert client.post(url).status_code == 503
    status.ready = True
    assert client.post(url).status_code == 503
    key = secrets.token_hex(32)
    settings.voice_turn_secret = SecretStr(key)
    result = client.post(url)
    assert result.headers["cache-control"] == "no-store"
    assert key not in result.text
    server = result.json()[0]
    username = server["username"]
    assert username.startswith("1600:")
    assert username != voice_turn.ice_servers(uuid4(), operator)[0]["username"]
    expected = hmac.digest(key.encode(), username.encode(), "sha1")
    assert base64.b64decode(server["credential"]) == expected
