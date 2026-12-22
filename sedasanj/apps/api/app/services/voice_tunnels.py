import base64
import secrets
from ipaddress import IPv4Address
from typing import TypedDict

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from redis.asyncio import Redis

from app.errors import ApiError

TTL = 90
BASE = int(IPv4Address("10.203.0.0"))


class Lease(TypedDict):
    username: str
    public_key: str
    address: str
    expires_at: int


def valid_key(value: str) -> bool:
    if len(value) != 44:
        return False
    try:
        raw = base64.b64decode(value, validate=True)
        if len(raw) != 32 or base64.b64encode(raw).decode() != value:
            return False
        # Reject alternate encodings of the same coordinate and low-order peers.
        if int.from_bytes(raw, "little") >= 2**255 - 19:
            return False
        X25519PrivateKey.generate().exchange(X25519PublicKey.from_public_bytes(raw))
    except ValueError:
        return False
    return True


# All three reservations must agree. Never replace a live key, even for the same trunk.
_RESERVE = """
if not redis.call('GET', KEYS[1]) then return 'offline' end
local trunk, public, address, ttl, digest = unpack(ARGV)
local current = redis.call('GET', KEYS[2])
if current then
    if string.sub(current, 1, 45) ~= public .. ':' then return 'conflict' end
    address = string.sub(current, 46)
end
local ip = 'voice:wg:ip:' .. address
local owner = redis.call('GET', ip)
local holder = redis.call('GET', KEYS[3])
if (owner and owner ~= trunk) or (holder and holder ~= trunk) then return 'conflict' end
redis.call('SET', ip, trunk, 'EX', ttl)
redis.call('SET', KEYS[3], trunk, 'EX', ttl)
redis.call('SET', KEYS[2], public .. ':' .. address, 'EX', ttl)
local relay = 'voice:wg:relay:' .. trunk
local previous = redis.call('GET', relay)
if previous then redis.call('DEL', 'voice:wg:token:' .. previous) end
if not current then redis.call('DEL', 'voice:wg:session:' .. trunk) end
if digest ~= '' then
    redis.call('SET', 'voice:wg:token:' .. digest, trunk, 'EX', ttl)
    redis.call('SET', relay, digest, 'EX', ttl)
    redis.call('SET', relay .. ':presence', KEYS[1], 'EX', ttl)
end
return address
"""

_READ = """
local value = redis.call('GET', KEYS[1])
if not value then return end
local public, address = string.sub(value, 1, 44), string.sub(value, 46)
local ip, key = 'voice:wg:ip:' .. address, 'voice:wg:key:' .. public
if redis.call('GET', ip) ~= ARGV[1] or redis.call('GET', key) ~= ARGV[1] then return end
local ttl = math.min(redis.call('PTTL', KEYS[1]), redis.call('PTTL', ip), redis.call('PTTL', key))
if ttl < 1000 or ttl > tonumber(ARGV[2]) * 1000 then return end
local now = redis.call('TIME')
return {public, address, now[1] + math.floor((now[2] / 1000 + ttl) / 1000)}
"""


def check_address(address: str) -> None:
    if not 2 <= int(IPv4Address(address)) - BASE <= 65534:
        raise ValueError("Check voice tunnel subnet")


async def reserve(
    redis: Redis, presence: str, trunk: str, public: str, relay_digest: str = ""
) -> str:
    candidate = str(IPv4Address(BASE + secrets.randbelow(65533) + 2))
    result = await redis.eval(  # type: ignore[misc]  # redis-py shares sync and async overloads.
        _RESERVE,
        3,
        presence,
        f"voice:wg:trunk:{trunk}",
        f"voice:wg:key:{public}",
        trunk,
        public,
        candidate,
        str(TTL),
        relay_digest,
    )
    if result == "conflict":
        raise ApiError("SS-VOICE-0006", "کلید تونل را بررسی و پس از ۹۰ ثانیه دوباره تلاش کنید.")
    if not isinstance(result, str) or result == "offline":
        raise ValueError("Check module presence")
    check_address(result)
    return result


async def active(redis: Redis, trunk: str, server: str) -> Lease | None:
    result = await redis.eval(  # type: ignore[misc]
        _READ, 1, f"voice:wg:trunk:{trunk}", trunk, str(TTL)
    )
    if not result:
        return None
    public, address, expiry = result
    check_address(address)
    if public == server or not valid_key(public):
        return None
    return Lease(username=trunk, public_key=public, address=address, expires_at=expiry)
