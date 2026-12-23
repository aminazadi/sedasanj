import asyncio
import hashlib
import re
import secrets
import socket
from contextlib import suppress

from fastapi import WebSocket, WebSocketDisconnect
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import get_settings
from app.errors import ApiError
from app.services import ratelimit, voice_tunnels

_EDGE = ("voice-edge", 51820)
_MAX_PACKET = 2048
_slots = asyncio.Semaphore(128)


def new_token() -> str:
    return secrets.token_hex(32)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


# Rotation invalidates old handshakes, not a connected stream on the same live lease.
_CHECK = """
local digest, trunk, owner = unpack(ARGV)
local prefix = 'voice:wg:'
if trunk == '' then trunk = redis.call('GET', prefix .. 'token:' .. digest) end
if not trunk then return end
local relay = prefix .. 'relay:' .. trunk
local current = redis.call('GET', relay)
if not current or (digest ~= '' and current ~= digest) then return end
local ttl = redis.call('PTTL', relay)
if ttl < 1000 or ttl > tonumber(ARGV[4]) * 1000 then return end
if redis.call('GET', prefix .. 'token:' .. current) ~= trunk then return end
local presence = redis.call('GET', relay .. ':presence')
if not presence or not redis.call('GET', presence) then return end
if not redis.call('GET', 'voice:trunk:' .. trunk) then return end
local lease = redis.call('GET', prefix .. 'trunk:' .. trunk)
if not lease then return end
if redis.call('GET', prefix .. 'key:' .. string.sub(lease, 1, 44)) ~= trunk then return end
if redis.call('GET', prefix .. 'ip:' .. string.sub(lease, 46)) ~= trunk then return end
local session = prefix .. 'session:' .. trunk
if digest ~= '' then
    if not redis.call('SET', session, owner, 'NX', 'EX', 7) then return end
elseif redis.call('GET', session) == owner then
    redis.call('EXPIRE', session, 7)
else
    return
end
return trunk
"""
_RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then redis.call('DEL', KEYS[1]) end
"""


async def _check(redis: Redis, token_hash: str, trunk: str, owner: str) -> str | None:
    async with asyncio.timeout(2):
        result = await redis.eval(  # type: ignore[misc]
            _CHECK, 0, token_hash, trunk, owner, str(voice_tunnels.TTL)
        )
    return result if isinstance(result, str) else None


async def _watch(redis: Redis, trunk: str, owner: str) -> int:
    while True:
        await asyncio.sleep(2)
        if await _check(redis, "", trunk, owner) != trunk:
            return 1008


def _valid(packet: bytes) -> bool:
    kind = int.from_bytes(packet[:4], "little")
    if kind == 4:
        return 32 <= len(packet) <= _MAX_PACKET
    return len(packet) == {1: 148, 2: 92, 3: 64}.get(kind)


async def _pump(ws: WebSocket, udp: socket.socket, *, inbound: bool) -> int:
    loop = asyncio.get_running_loop()
    start = loop.time()
    packets = 0
    while True:
        if inbound:
            message = await asyncio.wait_for(ws.receive(), 65)
            if message["type"] == "websocket.disconnect":
                return 1000
            packet = message.get("bytes")
        else:
            packet = await loop.sock_recv(udp, _MAX_PACKET + 1)
        if not isinstance(packet, bytes) or not _valid(packet):
            return 1008
        now = loop.time()
        if now - start >= 1:
            start, packets = now, 0
        packets += 1
        if packets > 1024:
            return 1008
        async with asyncio.timeout(5):
            if inbound:
                await loop.sock_sendall(udp, packet)
            else:
                await ws.send_bytes(packet)


async def _bridge(ws: WebSocket, redis: Redis, trunk: str, owner: str) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.setblocking(False)
        async with asyncio.timeout(3):
            await asyncio.get_running_loop().sock_connect(udp, _EDGE)
            await ws.accept()
        tasks = [
            asyncio.create_task(_watch(redis, trunk, owner)),
            asyncio.create_task(_pump(ws, udp, inbound=True)),
            asyncio.create_task(_pump(ws, udp, inbound=False)),
        ]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            return next(iter(done)).result()
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)


async def _connect(ws: WebSocket) -> int:
    headers = ws.headers.getlist("authorization")
    if ws.scope["query_string"] or len(headers) != 1 or "origin" in ws.headers:
        return 1008
    if not get_settings().voice_enabled:
        return 1008
    match = re.fullmatch(r"Bearer ([0-9a-f]{64})", headers[0])
    redis = ratelimit.redis_connection()
    if not match or redis is None or _slots.locked():
        return 1008
    async with _slots:
        async with asyncio.timeout(2):
            await ratelimit.enforce(f"voice-relay:{ws.client.host if ws.client else '-'}", 60)
        owner = secrets.token_hex(16)
        trunk = await _check(redis, digest(match[1]), "", owner)
        if not trunk:
            return 1008
        try:
            return await _bridge(ws, redis, trunk, owner)
        finally:
            async with asyncio.timeout(2):
                await redis.eval(  # type: ignore[misc]
                    _RELEASE, 1, f"voice:wg:session:{trunk}", owner
                )


async def serve(ws: WebSocket) -> None:
    try:
        code = await _connect(ws)
    except ApiError:
        code = 1008
    except (RedisError, OSError, WebSocketDisconnect):
        code = 1011
    with suppress(RuntimeError, OSError, WebSocketDisconnect):
        await asyncio.wait_for(ws.close(code=code), 2)
