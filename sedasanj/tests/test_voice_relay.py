import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI, WebSocketDisconnect
from fastapi.testclient import TestClient

from app.routers import voice
from app.services import voice_relay as relay

PATH = "/v1/ingest/module/voice/relay"


def test_relay_handshake_and_binary_datagrams(monkeypatch):
    app = FastAPI()
    app.include_router(voice.router)
    redis = AsyncMock()
    monkeypatch.setattr(relay.ratelimit, "redis_connection", lambda: redis)
    monkeypatch.setattr(relay.ratelimit, "enforce", AsyncMock())
    token = relay.new_token()
    auth = {"Authorization": f"Bearer {token}"}
    with TestClient(app) as client, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as edge:
        edge.bind(("127.0.0.1", 0))
        edge.settimeout(2)
        monkeypatch.setattr(relay, "_EDGE", edge.getsockname())
        for path, headers in (
            (PATH, {}),
            (PATH + "?x=1", auth),
            (PATH, {"Authorization": "Bearer " + "A" * 64}),
            (PATH, {**auth, "Origin": "https://example.com"}),
        ):
            with (
                pytest.raises(WebSocketDisconnect),
                client.websocket_connect(path, headers=headers),
            ):
                pytest.fail("Unexpected upgrade")
        redis.eval.assert_not_awaited()
        monkeypatch.setattr(relay, "get_settings", lambda: SimpleNamespace(voice_enabled=False))
        with pytest.raises(WebSocketDisconnect), client.websocket_connect(PATH, headers=auth):
            pytest.fail("Disabled voice relay accepted")
        monkeypatch.setattr(relay, "get_settings", lambda: SimpleNamespace(voice_enabled=True))
        redis.eval.return_value = None
        with pytest.raises(WebSocketDisconnect), client.websocket_connect(PATH, headers=auth):
            pytest.fail("Unknown token accepted")
        redis.eval.return_value = "t1"
        with client.websocket_connect(PATH, headers=auth) as ws:
            packet = b"\x04" + bytes(31)
            ws.send_bytes(packet)
            data, peer = edge.recvfrom(2049)
            assert data == packet
            reply = b"\x02" + bytes(91)
            edge.sendto(reply, peer)
            assert ws.receive_bytes() == reply
            ws.send_text("not binary")
            assert ws.receive()["code"] == 1008


@pytest.mark.parametrize("packet", [b"", bytes(32), b"\x01" + bytes(31), b"\x04" + bytes(2048)])
def test_reject_invalid_datagrams(packet):
    assert not relay._valid(packet)
