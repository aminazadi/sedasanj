import hashlib
import json
from uuid import UUID

from fastapi import APIRouter, Response, WebSocket
from pydantic import BaseModel, ConfigDict, PrivateAttr, SecretStr, StrictBool
from sqlalchemy import select

from app.config import get_settings
from app.db import control_session_scope
from app.deps import ApiKeySession, ModuleKeyDep, OrgAdminDep, TenantSession, UserDep
from app.errors import ApiError
from app.models import ModuleInstallation, PbxExtension, Tenant, User
from app.services import (
    audit,
    extensions,
    pbx_bridge,
    ratelimit,
    voice_accounts,
    voice_gateway,
    voice_relay,
    voice_tunnels,
    voice_turn,
)

router = APIRouter(prefix="/v1", tags=["voice"])


@router.websocket("/ingest/module/voice/relay")
async def module_relay(websocket: WebSocket) -> None:
    await voice_relay.serve(websocket)


@router.get("/ingest/module/voice/{host}")
async def module_trunk(
    host: UUID, principal: ModuleKeyDep, session: ApiKeySession, response: Response
) -> dict[str, str]:
    return await _module_credentials(host, principal, session, response, None)


class TunnelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    public_key: str


@router.post("/ingest/module/voice/{host}/tunnel")
async def module_tunnel(
    host: UUID,
    body: TunnelRequest,
    principal: ModuleKeyDep,
    session: ApiKeySession,
    response: Response,
) -> dict[str, str | int]:
    credentials = await _module_credentials(host, principal, session, response, body)
    return {**credentials, "expires_in": voice_tunnels.TTL}


async def _module_credentials(
    host: UUID,
    principal: ModuleKeyDep,
    session: ApiKeySession,
    response: Response,
    tunnel: TunnelRequest | None,
) -> dict[str, str]:
    settings = get_settings()
    unavailable = ApiError("SS-VOICE-0003", "اتصال زنده ماژول و درگاه تماس را بررسی کنید.")
    if not settings.voice_enabled:
        raise unavailable
    tenant = principal.tenant_id
    denied = ApiError("SS-VOICE-0002", "کلید ماژول و اتصال سانترال به سازمان را بررسی کنید.")
    if not tenant or principal.key_kind != "integration":
        raise denied
    async with control_session_scope() as control:
        if not await control.scalar(
            select(ModuleInstallation.id).where(
                ModuleInstallation.tenant_id == tenant,
                ModuleInstallation.host_uuid == str(host),
                ModuleInstallation.api_key_id == principal.id,
                ModuleInstallation.product == "freepbx-recuploader",
            )
        ):
            raise denied
    if not await session.scalar(
        select(PbxExtension.id)
        .join(Tenant, Tenant.id == PbxExtension.tenant_id)
        .join(User, User.id == PbxExtension.user_id)
        .where(
            Tenant.id == tenant,
            Tenant.pbx_host_uuid == host,
            Tenant.status == "active",
            User.tenant_id == tenant,
            User.role == "operator",
            PbxExtension.voice_user_id == User.id,
            PbxExtension.active.is_(True),
        )
        .limit(1)
    ):
        raise denied
    trunk = voice_gateway.trunk_name(tenant, host, principal.id)
    key = settings.voice_gateway_secret
    try:
        redis = ratelimit.redis_connection()
        if not redis or not key or key == settings.voice_turn_secret:
            raise unavailable
        server = settings.voice_wg_public_key
        if bool(server) != (tunnel is not None):
            raise denied
        secret = voice_gateway.password(key, trunk, "trunk")
        presence = pbx_bridge.presence_key(tenant, host)
        connection = {}
        if tunnel is not None:
            if not voice_tunnels.valid_key(server):
                raise unavailable
            if tunnel.public_key == server or not voice_tunnels.valid_key(tunnel.public_key):
                raise ApiError("SS-VOICE-0002", "کلید عمومی تونل ماژول را بررسی کنید.")
            token = voice_relay.new_token()
            connection = {
                "address": await voice_tunnels.reserve(
                    redis, presence, trunk, tunnel.public_key, voice_relay.digest(token)
                ),
                "relay_token": token,
                "gateway": "10.203.0.1",
                "endpoint": "voice.sedasanj.ir:51820",
                "public_key": server,
            }
        else:
            live, provisioned = await redis.mget(presence, f"voice:trunk:{trunk}")
            if not live or not provisioned:
                raise unavailable
    except ApiError:
        raise
    except Exception:
        raise unavailable from None
    response.headers["Cache-Control"] = "no-store"
    return {
        **connection,
        "domain": "voice.sedasanj.ir",
        "username": trunk,
        "password": secret.get_secret_value(),
    }


class VoiceStatus(BaseModel):
    enabled: bool = False
    extension: str | None = None
    ready: bool = False
    reason: str | None = None
    bridge_online: bool = False
    gateway_routes_ready: bool = False
    trunk_registered: bool = False
    registration_revision: str | None = None
    _account: tuple[str, SecretStr] | None = PrivateAttr(default=None)


class VoiceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool
    user_id: UUID | None = None


class BridgeStatus(BaseModel):
    online: bool
    host_uuid: UUID | None


@router.get("/voice/bridge")
async def bridge_status(
    principal: OrgAdminDep, session: TenantSession, response: Response
) -> BridgeStatus:
    response.headers["Cache-Control"] = "no-store"
    assert principal.tenant_id is not None
    host = await session.scalar(
        select(Tenant.pbx_host_uuid).where(Tenant.id == principal.tenant_id)
    )
    if not host:
        return BridgeStatus(online=False, host_uuid=None)
    try:
        redis = ratelimit.redis_connection()
        key = pbx_bridge.presence_key(principal.tenant_id, host)
        online = bool(redis and await redis.get(key))
    except Exception as exc:
        raise ApiError("SS-VOICE-0004", "وضعیت اتصال در دسترس نیست؛ دوباره تلاش کنید.") from exc
    return BridgeStatus(online=online, host_uuid=host)


@router.get("/voice/presence")
async def voice_presence(
    principal: OrgAdminDep, session: TenantSession, response: Response
) -> dict[str, dict[str, int]]:
    response.headers["Cache-Control"] = "no-store"
    tenant = principal.tenant_id
    assert tenant is not None
    host = await session.scalar(select(Tenant.pbx_host_uuid).where(Tenant.id == tenant))
    if not host:
        return {"states": {}}
    key = pbx_bridge.presence_key(tenant, host)
    try:
        redis = ratelimit.redis_connection()
        if redis is None:
            return {"states": {}}
        online, raw = await redis.mget(key, key + ":states")
        if not online or not raw:
            return {"states": {}}
        states = json.loads(raw)
        if not isinstance(states, dict):
            return {"states": {}}
    except Exception as exc:
        raise ApiError("SS-VOICE-0005", "وضعیت داخلی‌ها در دسترس نیست؛ دوباره تلاش کنید.") from exc
    extensions = await session.scalars(
        select(PbxExtension.extension)
        .join(Tenant, Tenant.id == PbxExtension.tenant_id)
        .join(User, User.id == PbxExtension.user_id)
        .where(
            Tenant.pbx_host_uuid == host,
            PbxExtension.tenant_id == tenant,
            PbxExtension.active.is_(True),
            PbxExtension.voice_user_id == User.id,
            User.tenant_id == tenant,
            User.role == "operator",
        )
    )
    return {"states": {ext: states[ext] for ext in extensions if type(states.get(ext)) is int}}


@router.get("/voice/operators")
async def voice_operators(
    principal: OrgAdminDep, session: TenantSession, response: Response
) -> list[UUID]:
    response.headers["Cache-Control"] = "no-store"
    return list(
        await session.scalars(
            select(User.id)
            .join(PbxExtension, PbxExtension.user_id == User.id)
            .join(Tenant, Tenant.id == PbxExtension.tenant_id)
            .where(
                User.tenant_id == principal.tenant_id,
                User.role == "operator",
                PbxExtension.tenant_id == principal.tenant_id,
                Tenant.pbx_host_uuid.is_not(None),
                PbxExtension.active.is_(True),
                PbxExtension.voice_user_id == User.id,
            )
            .order_by(User.id)
        )
    )


@router.get("/voice/status")
async def voice_status(
    principal: UserDep, session: TenantSession, response: Response
) -> VoiceStatus:
    response.headers["Cache-Control"] = "no-store"
    if principal.role != "operator":
        return VoiceStatus()
    extension = await session.scalar(
        select(PbxExtension.extension)
        .join(Tenant, Tenant.id == PbxExtension.tenant_id)
        .where(
            PbxExtension.tenant_id == principal.tenant_id,
            Tenant.pbx_host_uuid.is_not(None),
            PbxExtension.active.is_(True),
            PbxExtension.user_id == principal.id,
            PbxExtension.voice_user_id == principal.id,
        )
    )
    if not extension:
        return VoiceStatus()
    result = VoiceStatus(enabled=True, extension=extension)
    if not get_settings().voice_enabled:
        result.reason = "disabled"
        return result
    tenant = principal.tenant_id
    host = await session.scalar(
        select(Tenant.pbx_host_uuid).where(Tenant.id == tenant, Tenant.status == "active")
    )
    if tenant and isinstance(host, UUID):
        state = await voice_accounts.account_status(tenant, host, principal.id, extension)
        result._account = state.credentials
        if state.credentials:
            # Browser identity rotates with its grant. Never expose the SIP login in status.
            login = state.credentials[0]
            result.registration_revision = hashlib.sha256(login.encode()).hexdigest()[:24]
        result.ready = state.ready
        result.reason = state.reason
        result.bridge_online = state.bridge_online
        result.gateway_routes_ready = state.gateway_routes_ready
        result.trunk_registered = state.trunk_registered
    return result


@router.post("/voice/credentials", responses={403: {}, 503: {}})
async def voice_credentials(
    principal: UserDep, session: TenantSession, response: Response
) -> dict[str, object]:
    status = await voice_status(principal, session, response)
    if not status.enabled or not status.extension:
        raise ApiError("SS-VOICE-0002", "از مدیر سازمان بخواهید تماس را برای داخلی شما فعال کند.")
    account = status._account
    if not account:
        raise ApiError("SS-VOICE-0003", "درگاه تماس آماده نیست؛ با پشتیبانی تماس بگیرید.")
    response.headers["Cache-Control"] = "no-store"
    return {
        "domain": "voice.sedasanj.ir",
        "extension": status.extension,
        "username": account[0],
        "password": account[1].get_secret_value(),
        "emergency": sorted(voice_gateway.EMERGENCY),
        "relay_only": bool(get_settings().voice_wg_public_key),
    }


@router.post("/voice/ice", responses={403: {}, 503: {}})
async def voice_ice(
    principal: UserDep, session: TenantSession, response: Response
) -> list[dict[str, str | list[str]]]:
    status = await voice_status(principal, session, response)
    if not status.enabled or not principal.tenant_id:
        raise ApiError("SS-VOICE-0002", "از مدیر سازمان بخواهید تماس را برای داخلی شما فعال کند.")
    if not status.ready:
        raise ApiError("SS-VOICE-0003", "درگاه تماس آماده نیست؛ با پشتیبانی تماس بگیرید.")
    response.headers["Cache-Control"] = "no-store"
    return voice_turn.ice_servers(principal.tenant_id, principal.id)


@router.patch("/extensions/{extension_id}/voice")
async def update_voice(
    extension_id: UUID, payload: VoiceUpdate, principal: OrgAdminDep, session: TenantSession
) -> VoiceStatus:
    assert principal.tenant_id is not None
    await extensions.lock_inventory(session, principal.tenant_id)
    row = await session.scalar(
        select(PbxExtension).where(
            PbxExtension.tenant_id == principal.tenant_id, PbxExtension.id == extension_id
        )
    )
    if row is None:
        raise ApiError("not_found", "داخلی پیدا نشد؛ فهرست داخلی‌ها را تازه کنید.")
    if payload.enabled and not voice_accounts.eligible_extension(row.extension):
        raise ApiError(
            "SS-VOICE-0001", "داخلی ۲ تا ۸ رقمی، بدون صفر ابتدایی و غیراضطراری انتخاب کنید."
        )
    if payload.enabled and not (
        row.active
        and row.user_id
        and row.user_id == payload.user_id
        and await session.scalar(
            select(User.id)
            .join(Tenant, Tenant.id == User.tenant_id)
            .where(
                User.id == row.user_id,
                User.tenant_id == principal.tenant_id,
                User.role == "operator",
                Tenant.pbx_host_uuid.is_not(None),
            )
        )
    ):
        raise ApiError(
            "SS-VOICE-0001", "اتصال سانترال و تخصیص داخلی فعال به اپراتور را بررسی کنید."
        )
    row.voice_user_id = row.user_id if payload.enabled else None
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="pbx.voice_access",
        payload={"extension_id": str(row.id), "enabled": payload.enabled},
    )
    return VoiceStatus(
        enabled=payload.enabled, extension=row.extension if payload.enabled else None
    )
