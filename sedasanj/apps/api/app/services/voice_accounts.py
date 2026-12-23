import asyncio
import logging
import re
import secrets
from dataclasses import dataclass
from uuid import UUID

from pydantic import SecretStr
from redis.asyncio import Redis
from sqlalchemy import func, or_, select

from app import db
from app.config import get_settings
from app.models import ApiKey, ModuleInstallation, PbxExtension, Tenant, User
from app.services import pbx_bridge, ratelimit, voice_gateway, voice_tunnels


def eligible_extension(ext: str) -> bool:
    return bool(re.fullmatch(r"[1-9][0-9]{1,7}", ext)) and ext not in voice_gateway.EMERGENCY


def account_key(tenant: UUID, host: UUID, user: UUID) -> str:
    return f"voice:account:{tenant}:{host}:{user}"


def account(
    key: SecretStr, tenant: UUID, host: UUID, user: UUID, generation: str
) -> tuple[str, SecretStr]:
    secret = voice_gateway.password(key, f"{tenant}:{host}:{user}", generation)
    return voice_gateway.browser_name(tenant, host, user, secret), secret


@dataclass(frozen=True, slots=True)
class AccountState:
    credentials: tuple[str, SecretStr] | None = None
    reason: str | None = None
    bridge_online: bool = False
    gateway_routes_ready: bool = False
    trunk_registered: bool = False

    @property
    def ready(self) -> bool:
        return self.credentials is not None


async def active_account(
    tenant: UUID, host: UUID, user: UUID, extension: str
) -> tuple[str, SecretStr] | None:
    state = await account_status(tenant, host, user, extension)
    return state.credentials


async def account_status(tenant: UUID, host: UUID, user: UUID, extension: str) -> AccountState:
    settings = get_settings()
    if not settings.voice_enabled:
        return AccountState(reason="disabled")
    key, turn = settings.voice_gateway_secret, settings.voice_turn_secret
    if (
        not key
        or not turn
        or key == turn
        or not re.fullmatch(r"[0-9a-f]{64}", key.get_secret_value())
        or not re.fullmatch(r"[0-9a-f]{64}", turn.get_secret_value())
    ):
        return AccountState(reason="gateway_config")
    try:
        redis = ratelimit.redis_connection()
        if redis is None:
            return AccountState(reason="status_unavailable")
        name = account_key(tenant, host, user)
        online, generation, ready = await redis.mget(
            pbx_bridge.presence_key(tenant, host), name, name + ":ready"
        )
        if not online:
            return AccountState(reason="bridge_offline")
        if not generation or not ready:
            return AccountState(reason="sync_pending", bridge_online=True)
        if ready == "routes_pending":
            return AccountState(reason=ready, bridge_online=True)
        if ready == "trunk_unregistered":
            return AccountState(reason=ready, bridge_online=True, gateway_routes_ready=True)
        username, secret = account(key, tenant, host, user, generation)
        if ready == f"{extension}:{username}":
            return AccountState(
                credentials=(username, secret),
                bridge_online=True,
                gateway_routes_ready=True,
                trunk_registered=True,
            )
        # A stale binding for another extension or generation proves nothing about
        # the current routes or trunk, so keep both flags false.
        return AccountState(reason="sync_pending", bridge_online=True)
    except Exception:
        return AccountState(reason="status_unavailable")


async def _installations() -> list[tuple[UUID, UUID, UUID]]:
    async with db.control_session_scope() as control:
        rows = await control.execute(
            select(ModuleInstallation.tenant_id, ModuleInstallation.host_uuid, ApiKey.id)
            .join(ApiKey, ApiKey.id == ModuleInstallation.api_key_id)
            .join(Tenant, Tenant.id == ModuleInstallation.tenant_id)
            .where(
                Tenant.status == "active",
                ModuleInstallation.product == "freepbx-recuploader",
                ApiKey.tenant_id == Tenant.id,
                ApiKey.kind == "integration",
                ApiKey.revoked_at.is_(None),
                or_(ApiKey.expires_at.is_(None), ApiKey.expires_at > func.now()),
            )
            .order_by(ModuleInstallation.id)
        )
        return [
            (t, UUID(h), k)
            for t, h, k in rows
            if re.fullmatch(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", h)
        ]


async def inventory(
    redis: Redis, key: SecretStr, server: str = ""
) -> tuple[str, str, dict[str, dict[str, str]], list[voice_tunnels.Lease]]:
    if server and not voice_tunnels.valid_key(server):
        raise ValueError("Check voice gateway public key")
    installations = await _installations()
    if not installations:
        return "", "", {}, []
    leases = await redis.mget([pbx_bridge.presence_key(t, h) for t, h, _ in installations])
    limit = asyncio.Semaphore(8)

    async def render(
        tenant: UUID, host: UUID, module_key: UUID
    ) -> tuple[str, str, str, dict[str, str], voice_tunnels.Lease | None] | None:
        trunk = voice_gateway.trunk_name(tenant, host, module_key)
        lease = await voice_tunnels.active(redis, trunk, server) if server else None
        if server and not lease:
            return None
        async with limit, asyncio.timeout(5), db.session_scope(tenant) as session:
            if (
                await session.scalar(select(Tenant.pbx_host_uuid).where(Tenant.id == tenant))
                != host
            ):
                return None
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
        valid = [
            (ext, user, account_key(tenant, host, user))
            for ext, user in rows
            if eligible_extension(ext)
        ]
        if not valid:
            return None
        generations = await redis.mget([name for _, _, name in valid])
        operators = {}
        bindings = {}
        async with redis.pipeline() as pipe:
            for (extension, user, name), value in zip(valid, generations, strict=True):
                generation = value or secrets.token_hex(16)
                pipe.set(name, generation, ex=60)
                username, secret = account(key, tenant, host, user, generation)
                operators[extension] = (user, secret)
                # Published only after voice-sync has verified the loaded routes and trunk.
                bindings[name + ":ready"] = f"{extension}:{username}"
            await pipe.execute()
        fragment, dialplan = voice_gateway.render_gateway(
            tenant,
            host,
            voice_gateway.password(key, trunk, "trunk"),
            operators,
            module_key=module_key,
            tunnel_address=lease["address"] if lease else None,
        )
        return fragment, dialplan, trunk, bindings, lease

    results = await asyncio.gather(
        *(render(*item) for item, live in zip(installations, leases, strict=True) if live),
        return_exceptions=True,
    )
    peers, routes = [], []
    targets: dict[str, dict[str, str]] = {}
    tunnels: list[voice_tunnels.Lease] = []
    for result in results:
        if isinstance(result, BaseException):
            logging.error("SS-VOICE-0003: check tenant database and voice account configuration")
        elif result:
            fragment, dialplan, trunk, bindings, lease = result
            if lease:
                tunnels.append(lease)
            peers.append(fragment)
            routes.append(dialplan)
            targets[trunk] = bindings
    return "\n".join(peers), "\n".join(routes), targets, tunnels
