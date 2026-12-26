import base64
import hmac
import secrets
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.deps import Principal, current_user, tenant_session
from app.errors import ApiError, install_error_handlers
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


def test_internal_turn_server_is_added_when_configured(monkeypatch):
    tenant, operator = uuid4(), uuid4()
    settings = SimpleNamespace(
        voice_turn_secret=SecretStr(secrets.token_hex(32)),
        voice_turn_internal_host="172.29.47.88",
    )
    monkeypatch.setattr(voice_turn, "get_settings", lambda: settings)
    servers = voice_turn.ice_servers(tenant, operator)
    assert len(servers) == 2
    assert servers[0]["urls"] == [
        "turn:turn.sedasanj.ir:3478?transport=udp",
        "turn:turn.sedasanj.ir:3478?transport=tcp",
        "turns:turn.sedasanj.ir:5349?transport=tcp",
    ]
    assert servers[1]["urls"] == [
        "turn:172.29.47.88:3478?transport=udp",
        "turn:172.29.47.88:3478?transport=tcp",
    ]
    assert servers[1]["username"] == servers[0]["username"]
    assert servers[1]["credential"] == servers[0]["credential"]
    settings.voice_turn_internal_host = "turn.sedasanj.ir"
    assert len(voice_turn.ice_servers(tenant, operator)) == 1
    settings.voice_turn_internal_host = "not a host!"
    with pytest.raises(ApiError) as error:
        voice_turn.ice_servers(tenant, operator)
    assert error.value.code == "SS-VOICE-0003"


@pytest.mark.parametrize("target", ["", "172.31.203.2"])
def test_turn_advertises_relay_reachable_by_gateway(tmp_path, target):
    import subprocess
    from pathlib import Path

    root = Path(__file__).parents[1] / "deploy/voice"
    script = (root / "turn.sh").read_text().split("unset VOICE_TURN_SECRET")[0]
    script = (
        script.replace("/tmp/turnserver.conf", "./output.conf")
        .replace("/tmp/turnserver.new", "./output.new")
        .replace("tls=/tls", "tls=.")
        .replace("/turnserver.conf", "turnserver.conf")
    )
    for name in ("fullchain.pem", "key.pem"):
        (tmp_path / name).write_text("fixture")
    (tmp_path / "turnserver.conf").write_text((root / "turnserver.conf").read_text())
    subprocess.run(
        ["sh", "-eu"],
        input=script,
        text=True,
        cwd=tmp_path,
        check=True,
        env={
            "VOICE_PRIVATE_IP": "192.0.2.1",
            "VOICE_PUBLIC_IP": "198.51.100.1",
            "VOICE_RELAY_TARGET": target,
            "VOICE_TURN_SECRET": secrets.token_hex(32),
        },
    )
    lines = (tmp_path / "output.conf").read_text().splitlines()
    assert "relay-ip=192.0.2.1" in lines
    assert "denied-peer-ip=0.0.0.0-255.255.255.255" in lines
    if target:
        assert not any(line.startswith("external-ip=") for line in lines)
        assert [line for line in lines if line.startswith("allowed-peer-ip=")] == [
            "allowed-peer-ip=172.31.203.2"
        ]
    else:
        assert "external-ip=198.51.100.1/192.0.2.1" in lines


@pytest.mark.parametrize("filename", ["0232_voice_media_help.py", "0234_voice_relay_help.py"])
def test_browser_media_error_has_reversible_help(monkeypatch, filename):
    import runpy
    from pathlib import Path

    root = Path(__file__).parents[1]
    migration = runpy.run_path(str(root / "apps/api/alembic/versions" / filename))
    values = migration["_VALUES"]
    assert values["code"] in (root / "web/client/src/components/voice/media.ts").read_text()
    assert "TURN" in values["body"]
    statements = []
    bind = SimpleNamespace(execute=lambda sql, params: statements.append((str(sql), params)))
    monkeypatch.setattr(migration["context"], "get_x_argument", lambda **kwargs: {})
    monkeypatch.setattr(migration["op"], "get_bind", lambda: bind)
    migration["upgrade"]()
    migration["downgrade"]()
    assert [sql.split()[0] for sql, _ in statements] == ["INSERT", "INSERT", "DELETE", "DELETE"]
    assert all(params == values for _, params in statements)
