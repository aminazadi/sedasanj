from __future__ import annotations

import asyncio
import hmac
import json
import time
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qs
from uuid import UUID, uuid4

import socketio
from sqlalchemy import select
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import Receive, Scope, Send

from app.db import control_session_scope, session_scope
from app.deps import _assert_tenant_active, _enforce_scope, client_ip, current_api_key
from app.models import ApiKey, ModuleInstallation, Tenant
from app.security import API_KEY_PREFIX, hash_api_key
from app.services.api_scopes import ip_allowed
from app.services.assistant_socket import sio
from app.services.ratelimit import redis_connection

NS = "/pbx"
INTERVAL = 20
_tasks: dict[str, asyncio.Task[None]] = {}
_pending: dict[str, tuple[str, asyncio.Event]] = {}


@dataclass(frozen=True)
class Identity:
    tenant: UUID
    key: UUID
    digest: str
    ip: str | None


class SocketApp(socketio.ASGIApp):  # type: ignore[misc]
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in {"http", "websocket"} and scope["path"].startswith("/socket.io"):
            query = parse_qs(scope["query_string"].decode("latin1"))
            sid = query.get("sid", [None])[0]
            original = sio.environ.get(sid, {}).get("asgi.scope", {})
            identity = original.get("pbx_identity")
            if identity or (not sid and scope["type"] == "http" and scope["method"] == "GET"):
                if scope["type"] != "http":
                    await send({"type": "websocket.close", "code": 1008})
                    return
                request = Request(scope)
                auth = request.headers.getlist("authorization")
                keys = request.headers.getlist("x-api-key")
                # Namespace is unknown until CONNECT. Leave assistant transports untouched.
                if (
                    identity
                    or keys
                    or any(value[7:].strip().startswith(API_KEY_PREFIX) for value in auth)
                ):
                    try:
                        if len(auth) + len(keys) != 1 or (
                            auth and not auth[0].lower().startswith("bearer ")
                        ):
                            raise ValueError
                        secret = (keys[0] if keys else auth[0][7:]).strip()
                        if not secret.startswith(API_KEY_PREFIX):
                            raise ValueError
                        digest = hash_api_key(secret)
                        ip = client_ip(request)
                        if identity:
                            if ip != identity.ip or not hmac.compare_digest(
                                identity.digest, digest
                            ):
                                raise ValueError
                        else:
                            principal = await current_api_key(request, x_api_key=secret)
                            if principal.key_kind != "integration" or not principal.tenant_id:
                                raise ValueError
                            await _enforce_scope(request, principal, "module:sync")
                            identity = Identity(principal.tenant_id, principal.id, digest, ip)
                    except Exception:
                        await Response(status_code=403)(scope, receive, send)
                        return
                    # Engine.IO retains the opening ASGI scope for the transport lifetime.
                    scope = dict(scope, pbx_identity=identity)
                    scope["headers"] = [
                        (k, v)
                        for k, v in scope["headers"]
                        if k.lower() not in {b"authorization", b"x-api-key"}
                    ]
        await super().__call__(scope, receive, send)


def presence_key(tenant: UUID, host: UUID) -> str:
    return f"pbx:bridge:{tenant}:{host}"


async def authorized(identity: Identity, host: UUID) -> bool:
    async with control_session_scope() as control:
        await _assert_tenant_active(identity.tenant, control)
        key = await control.scalar(
            select(ApiKey)
            .join(ModuleInstallation, ModuleInstallation.api_key_id == ApiKey.id)
            .where(
                ApiKey.id == identity.key,
                ApiKey.tenant_id == identity.tenant,
                ApiKey.key_hash == identity.digest,
                ApiKey.kind == "integration",
                ApiKey.revoked_at.is_(None),
                ModuleInstallation.tenant_id == identity.tenant,
                ModuleInstallation.host_uuid == str(host),
            )
        )
        if (
            not key
            or "module:sync" not in key.scopes
            or (key.expires_at and key.expires_at <= datetime.now(UTC))
            or not ip_allowed(list(key.allowed_cidrs), identity.ip)
        ):
            return False
    async with session_scope(identity.tenant) as session:
        return bool(
            await session.scalar(
                select(Tenant.id).where(Tenant.id == identity.tenant, Tenant.pbx_host_uuid == host)
            )
        )


_confirmed: dict[str, str] = {}
_last_event: dict[str, float] = {}

# A replaced connection must not renew, publish over or delete its successor's lease.
_RENEW = """
if ARGV[3] == 'first' then
    redis.call('DEL', KEYS[2])
elseif redis.call('GET', KEYS[1]) ~= ARGV[1] then
    return 0
end
redis.call('SET', KEYS[1], ARGV[1], 'PX', ARGV[2])
return 1
"""
_PUBLISH = """
if redis.call('GET', KEYS[1]) == ARGV[1] and
   redis.call('SET', KEYS[3], '1', 'NX', 'EX', 1) then
    redis.call('SET', KEYS[2], ARGV[2], 'EX', 45)
end
return 1
"""
_RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    redis.call('DEL', KEYS[1], KEYS[2])
end
return 1
"""


async def _lease(script: str, key: str, sid: str, *args: str | int) -> bool:
    redis = redis_connection()
    if redis is None:
        return False
    keys = [key, key + ":states"]
    if script == _PUBLISH:
        keys.append(key + ":rate")
    result = await redis.execute_command(  # type: ignore[no-untyped-call]
        "EVAL", script, len(keys), *keys, sid, *args
    )
    return bool(result)


def parse_states(data: Any) -> dict[str, int] | None:
    if not isinstance(data, dict) or data.keys() != {"states"}:
        return None
    rows = data["states"]
    if not isinstance(rows, list) or len(rows) > 1000:
        return None
    states: dict[str, int] = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"extension", "status"}:
            return None
        ext, status = row["extension"], row["status"]
        if (
            not isinstance(ext, str)
            or not 1 <= len(ext) <= 8
            or not ext.isascii()
            or not ext.isdigit()
            or ext in states
            or type(status) is not int
            or not -2 <= status <= 31
        ):
            return None
        states[ext] = status
    return states


async def presence(sid: str, data: Any = None, *extra: Any) -> None:
    key = _confirmed.get(sid)
    now = time.monotonic()
    if not key or extra or now - _last_event.get(sid, -1) < 1:
        return
    _last_event[sid] = now
    states = parse_states(data)
    if states is None:
        return
    try:
        await _lease(_PUBLISH, key, sid, json.dumps(states))
    except Exception:
        return  # Next full snapshot retries without buffering stale states.


async def probe(sid: str, identity: Identity, host: UUID) -> None:
    try:
        while True:
            token, reply = str(uuid4()), asyncio.Event()
            _pending[sid] = token, reply
            payload = {"id": token}
            await sio.emit("bridge:probe", payload, to=sid, namespace=NS, ignore_queue=True)
            await asyncio.wait_for(reply.wait(), INTERVAL)
            if not await authorized(identity, host):
                break
            if redis_connection() is None:
                break
            key = presence_key(identity.tenant, host)
            if not await _lease(
                _RENEW,
                key,
                sid,
                int(2000 * INTERVAL),
                "renew" if sid in _confirmed else "first",
            ):
                break
            _confirmed[sid] = key
            await sio.emit("bridge:ok", payload, to=sid, namespace=NS, ignore_queue=True)
            await asyncio.sleep(INTERVAL)
    except Exception:
        pass
    await sio.disconnect(sid, namespace=NS, ignore_queue=True)


async def connect(sid: str, environ: dict[str, Any], auth: Any = None) -> bool:
    identity = environ["asgi.scope"].get("pbx_identity")
    if (
        not identity
        or not isinstance(auth, dict)
        or auth.keys() != {"version", "host_uuid"}
        or type(auth["version"]) is not int
        or auth["version"] != 1
        or not isinstance(auth["host_uuid"], str)
    ):
        return False
    try:
        host = UUID(auth["host_uuid"])
        if str(host) != auth["host_uuid"] or not await authorized(identity, host):
            return False
    except Exception:
        return False
    _tasks[sid] = asyncio.create_task(probe(sid, identity, host))
    return True


async def heartbeat(sid: str, data: Any = None, *extra: Any) -> None:
    pending = _pending.get(sid)
    if pending and not extra and data == {"id": pending[0]}:
        _pending.pop(sid)
        pending[1].set()


async def disconnect(sid: str, reason: Any = None) -> None:
    _pending.pop(sid, None)
    task = _tasks.pop(sid, None)
    if task and task is not asyncio.current_task():
        task.cancel()
    _last_event.pop(sid, None)
    key = _confirmed.pop(sid, None)
    if key:
        with suppress(Exception):  # Both keys expire independently.
            await _lease(_RELEASE, key, sid)


sio.on("bridge:presence", presence, namespace=NS)
sio.on("connect", connect, namespace=NS)
sio.on("bridge:heartbeat", heartbeat, namespace=NS)
sio.on("disconnect", disconnect, namespace=NS)
