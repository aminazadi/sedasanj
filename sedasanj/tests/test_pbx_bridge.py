import asyncio
import json
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import httpx
import pytest
import socketio

from app.deps import Principal
from app.services import pbx_bridge as bridge


def test_presence_validation():
    row = {"extension": "001", "status": -2}
    rows = [dict(row, extension=str(i), status=31) for i in range(1000)]
    assert len(bridge.parse_states({"states": rows})) == 1000
    assert bridge.parse_states({"states": [row]}) == {"001": -2}
    assert bridge.parse_states({"states": []}) == {}
    assert bridge.parse_states({"states": rows + [row]}) is None
    assert bridge.parse_states({"states": [row, row]}) is None
    assert bridge.parse_states({"states": [], "caller": "x"}) is None
    for value in [True, 1.0, "8", -3, 32, None]:
        assert bridge.parse_states({"states": [dict(row, status=value)]}) is None
    for value in ["", "۱", "123456789", "1\n", "*", 1]:
        assert bridge.parse_states({"states": [dict(row, extension=value)]}) is None
    assert bridge.parse_states({"states": [dict(row, caller="x")]}) is None


async def test_presence_requires_confirmation_and_throttles(monkeypatch):
    redis = AsyncMock()
    monkeypatch.setattr(bridge, "redis_connection", lambda: redis)
    payload = {"states": []}
    await bridge.presence("sid", payload)
    redis.execute_command.assert_not_awaited()
    monkeypatch.setattr(bridge, "_confirmed", {"sid": "key"})
    monkeypatch.setattr(bridge, "_last_event", {})
    await asyncio.gather(*(bridge.presence("sid", payload) for _ in range(5)))
    redis.execute_command.assert_awaited_once()


async def test_probe_never_confirms_without_redis(monkeypatch):
    emitted, disconnected = [], AsyncMock()

    async def emit(event, data=None, **kwargs):
        emitted.append(event)
        if event == "bridge:probe":
            bridge._pending["sid"][1].set()

    async def disconnect(sid, **kwargs):
        await disconnected(sid, **kwargs)
        bridge._pending.pop(sid, None)

    fake_sio = type(
        "Sio",
        (),
        {"emit": staticmethod(emit), "disconnect": staticmethod(disconnect)},
    )
    monkeypatch.setattr(bridge, "sio", fake_sio)
    monkeypatch.setattr(bridge, "authorized", AsyncMock(return_value=True))
    monkeypatch.setattr(bridge, "redis_connection", lambda: None)
    monkeypatch.setattr(bridge, "INTERVAL", 0.05)
    identity = bridge.Identity(uuid4(), uuid4(), "digest", None)
    await asyncio.wait_for(bridge.probe("sid", identity, uuid4()), timeout=1)
    assert emitted == ["bridge:probe"]
    disconnected.assert_awaited_once_with("sid", namespace=bridge.NS, ignore_queue=True)
    assert not bridge._pending and not bridge._confirmed


@pytest.mark.parametrize("key_header", [False, True])
async def test_polling_bridge(monkeypatch, key_header):
    sio = socketio.AsyncServer(async_mode="asgi", monitor_clients=False)
    sio.handlers["/pbx"] = bridge.sio.handlers["/pbx"]
    monkeypatch.setattr(bridge, "sio", sio)
    principal = Principal(
        kind="api_key",
        id=uuid4(),
        tenant_id=uuid4(),
        role="agent",
        key_kind="integration",
        scopes=frozenset({"module:sync"}),
    )
    host = uuid4()
    monkeypatch.setattr(bridge, "current_api_key", AsyncMock(return_value=principal))
    monkeypatch.setattr(bridge, "_enforce_scope", AsyncMock())
    authorized = AsyncMock(side_effect=[True, True, False])
    monkeypatch.setattr(bridge, "authorized", authorized)
    redis = AsyncMock()
    monkeypatch.setattr(bridge, "redis_connection", lambda: redis)
    assert bridge.INTERVAL == 20
    monkeypatch.setattr(bridge, "INTERVAL", 0.3)
    transport = httpx.ASGITransport(app=bridge.SocketApp(sio))
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
        url = "/socket.io/?transport=polling&EIO=4"
        other = {"authorization": f"Bearer {uuid4()}"}
        response = await client.get(url, headers=other)
        other_sid = json.loads(response.text[1:])["sid"]
        assert sio.environ[other_sid]["HTTP_AUTHORIZATION"] == other["authorization"]
        bridge.current_api_key.assert_not_awaited()
        secret = f"{bridge.API_KEY_PREFIX}{uuid4()}"
        headers = {"x-api-key": secret} if key_header else {"authorization": f"Bearer {secret}"}
        both = {"x-api-key": secret, "authorization": f"Bearer {secret}"}
        assert (await client.get(url, headers=both)).status_code == 403
        response = await client.get(url, headers=headers)
        sid = json.loads(response.text[1:])["sid"]
        assert bridge.current_api_key.await_args.kwargs == {"x_api_key": secret}
        assert "HTTP_X_API_KEY" not in sio.environ[sid]
        assert b"x-api-key" not in dict(sio.environ[sid]["asgi.scope"]["headers"])
        assert (await client.post(f"{url}&sid={sid}", headers=both)).status_code == 403
        assert "HTTP_AUTHORIZATION" not in sio.environ[sid]
        assert b"authorization" not in dict(sio.environ[sid]["asgi.scope"]["headers"])
        assert sio.environ[other_sid]["HTTP_AUTHORIZATION"] == other["authorization"]
        await client.post(f"{url}&sid={other_sid}", content="1", headers=other)
        url += f"&sid={sid}"
        assert (await client.get(url)).status_code == 403
        assert (
            await client.post(url, headers={"authorization": "Bearer wrong"})
        ).status_code == 403

        async def send(packet):
            assert (await client.post(url, content=packet, headers=headers)).status_code == 200

        async def receive():
            async with asyncio.timeout(2):
                return (await client.get(url, headers=headers)).text.split("\x1e")

        await send("40/pbx," + json.dumps({"host_uuid": str(host), "version": 1}))
        packets = await receive()
        assert packets[0].startswith("40/pbx,")
        if len(packets) == 1:
            packets.extend(await receive())
        event, data = json.loads(packets[1].removeprefix("42/pbx,"))
        assert event == "bridge:probe" and str(UUID(data["id"])) == data["id"]
        await send('42/pbx,["bridge:heartbeat",{"id":"bad"}]')
        await send("42/pbx," + json.dumps(["bridge:heartbeat", data]))
        ack = await receive()
        assert json.loads(ack[0].removeprefix("42/pbx,")) == ["bridge:ok", data]
        connection = json.loads(packets[0].removeprefix("40/pbx,"))["sid"]
        key = bridge.presence_key(principal.tenant_id, host)
        redis.execute_command.assert_awaited_once_with(
            "EVAL", bridge._RENEW, 2, key, key + ":states", connection, 600, "first"
        )
        await send('42/pbx,["bridge:presence",{"states":[{"extension":"101","status":8}]}]')
        next_probe = await receive()
        _, next_data = json.loads(next_probe[0].removeprefix("42/pbx,"))
        assert data != next_data
        await send("42/pbx," + json.dumps(["bridge:heartbeat", next_data]))
        assert (await receive())[0] == "41/pbx,"
        assert not bridge._tasks and not bridge._pending
        assert not bridge._confirmed and not bridge._last_event
        assert redis.execute_command.await_args_list[1].args == (
            "EVAL",
            bridge._PUBLISH,
            3,
            key,
            key + ":states",
            key + ":rate",
            connection,
            '{"101": 8}',
        )
        redis.execute_command.assert_awaited_with(
            "EVAL", bridge._RELEASE, 2, key, key + ":states", connection
        )
        await send("1")


@pytest.mark.parametrize("version", [True, 1.0, "1", 2])
async def test_strict_connect(version):
    env = {"asgi.scope": {"pbx_identity": object()}}
    auth = {"version": version, "host_uuid": str(uuid4())}
    assert not await bridge.connect("sid", env, auth)
    assert not await bridge.connect("sid", env, dict(auth, version=1, extra=True))
    assert not await bridge.connect("sid", {"asgi.scope": {}}, dict(auth, version=1))


async def test_authorization_recheck(monkeypatch):
    from app.models import ApiKey

    identity = bridge.Identity(uuid4(), uuid4(), "digest", "127.0.0.1")
    host = uuid4()
    control, tenant = AsyncMock(), AsyncMock()

    @asynccontextmanager
    async def session(tenant_id=None):
        if tenant_id:
            assert tenant_id == identity.tenant
        yield tenant if tenant_id else control

    monkeypatch.setattr(bridge, "control_session_scope", session)
    monkeypatch.setattr(bridge, "session_scope", session)
    monkeypatch.setattr(bridge, "_assert_tenant_active", AsyncMock())
    control.scalar.return_value = None
    assert not await bridge.authorized(identity, host)
    statement = control.scalar.await_args.args[0]
    params = statement.compile().params.values()
    assert list(params).count(identity.tenant) == 2
    assert str(host) in params and identity.key in params and identity.digest in params
    assert "api_keys.revoked_at IS NULL" in str(statement)
    key = ApiKey(scopes=["module:sync"], allowed_cidrs=[])
    control.scalar.return_value = key
    tenant.scalar.return_value = None
    assert not await bridge.authorized(identity, host)
    tenant.scalar.return_value = identity.tenant
    assert await bridge.authorized(identity, host)
    key.scopes = []
    assert not await bridge.authorized(identity, host)
