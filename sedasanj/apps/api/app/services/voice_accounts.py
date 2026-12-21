import re
import secrets
from uuid import UUID

from pydantic import SecretStr
from redis.asyncio import Redis
from sqlalchemy import select

from app import db
from app.config import get_settings
from app.models import PbxExtension, Tenant, User
from app.services import pbx_bridge, ratelimit, voice_gateway


def account_key(tenant: UUID, host: UUID, user: UUID) -> str:
    return f"voice:account:{tenant}:{host}:{user}"


def account(
    key: SecretStr, tenant: UUID, host: UUID, user: UUID, generation: str
) -> tuple[str, SecretStr]:
    secret = voice_gateway.password(key, f"{tenant}:{host}:{user}", generation)
    return voice_gateway.browser_name(tenant, host, user, secret), secret


async def active_account(
    tenant: UUID, host: UUID, user: UUID, extension: str
) -> tuple[str, SecretStr] | None:
    settings = get_settings()
    key = settings.voice_gateway_secret
    if not key or not settings.voice_turn_secret or key == settings.voice_turn_secret:
        return None
    if not re.fullmatch(r"[0-9a-f]{64}", settings.voice_turn_secret.get_secret_value()):
        return None
    try:
        redis = ratelimit.redis_connection()
        if redis is None:
            return None
        name = account_key(tenant, host, user)
        online, generation, ready = await redis.mget(
            pbx_bridge.presence_key(tenant, host), name, name + ":ready"
        )
        if online and generation and ready:
            username, secret = account(key, tenant, host, user, generation)
            if ready == f"{extension}:{username}":
                return username, secret
    except Exception:
        return None
    return None


async def inventory(redis: Redis, key: SecretStr) -> tuple[str, str, dict[str, dict[str, str]]]:
    peers, routes = [], []
    targets: dict[str, dict[str, str]] = {}
    for tenant in await db.operational_tenant_ids():
        async with db.session_scope(tenant) as session:
            host = await session.scalar(select(Tenant.pbx_host_uuid).where(Tenant.id == tenant))
            if not host or not await redis.get(pbx_bridge.presence_key(tenant, host)):
                continue
            rows = await session.execute(
                select(PbxExtension.extension, User.id)
                .join(User, User.id == PbxExtension.user_id)
                .where(
                    PbxExtension.tenant_id == tenant,
                    User.tenant_id == tenant,
                    User.role == "operator",
                    PbxExtension.active.is_(True),
                    PbxExtension.voice_user_id == User.id,
                )
                .order_by(PbxExtension.extension)
            )
        trunk = voice_gateway.trunk_name(tenant, host)
        operators = {}
        for extension, user in rows:
            if (
                not re.fullmatch(r"[1-9][0-9]{1,7}", extension)
                or extension in voice_gateway.EMERGENCY
            ):
                continue
            name = account_key(tenant, host, user)
            generation = await redis.get(name)
            if not generation:
                generation = secrets.token_hex(16)
                await redis.set(name, generation, ex=60)
            else:
                await redis.expire(name, 60)
            username, secret = account(key, tenant, host, user, generation)
            operators[extension] = (user, secret)
            targets.setdefault(trunk, {})[name + ":ready"] = f"{extension}:{username}"
        if operators:
            fragment, dialplan = voice_gateway.render_gateway(
                tenant, host, voice_gateway.password(key, trunk, "trunk"), operators
            )
            peers.append(fragment)
            routes.append(dialplan)
    return "\n".join(peers), "\n".join(routes), targets
