"""Shared social sign-in state, account ownership, and one-time challenges."""

import hmac
import logging
import secrets
import string
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from typing import Any
from uuid import UUID, uuid4

import httpx
from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import SocialAuthFlow, SocialAuthLink
from app.security import hash_refresh_token
from app.services import messenger_proxy
from app.services import social_providers as providers

logger = logging.getLogger(__name__)


def realm(surface: str) -> str:
    return {"staff": "staff", "jalase": "jalase_negar"}.get(surface, "sedasanj")


def expired() -> ApiError:
    return ApiError("social_auth_expired", "درخواست ورود منقضی شده است. دوباره شروع کنید.")


def conflict() -> ApiError:
    return ApiError(
        "social_auth_conflict",
        "این حساب به حساب دیگری متصل است. اتصال را در پروفایل بررسی کنید.",
    )


def now() -> datetime:
    return datetime.now(UTC)


def state_token() -> str:
    # Bazaar documents state as English letters and digits, and the launch page
    # accepts exactly 43 characters, so every provider uses this alphabet.
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(43))


async def load(
    session: AsyncSession, flow_id: UUID, proof: str, *, lock: bool = True
) -> SocialAuthFlow:
    flow = await session.get(SocialAuthFlow, flow_id, with_for_update=lock)
    if (
        flow is None
        or flow.expires_at <= now()
        or not hmac.compare_digest(flow.proof, hash_refresh_token(proof))
    ):
        raise expired()
    await configuration(session, flow)
    return flow


async def configuration(session: AsyncSession, flow: SocialAuthFlow) -> dict[str, Any]:
    config = await providers.setting(session, flow.provider)
    if flow.surface not in config.get("surfaces", []) or config.get("revision") != flow.data.get(
        "revision"
    ):
        raise expired()
    return config


async def start(
    session: AsyncSession,
    provider: str,
    surface: str,
    plan: str,
    *,
    return_to: str | None = None,
    automatic: bool = True,
) -> tuple[SocialAuthFlow, str, str, str | None]:
    config = await providers.setting(session, provider)
    if not providers.configured(config):
        raise providers.unavailable()
    if surface not in config.get("surfaces", []):
        raise providers.failure()
    # Limit the cleanup batch so steady-state sign-in never waits on the whole history.
    await session.execute(
        delete(SocialAuthFlow).where(
            SocialAuthFlow.id.in_(
                select(SocialAuthFlow.id)
                .where(SocialAuthFlow.expires_at <= now())
                .limit(50)
                .with_for_update(skip_locked=True)
            )
        )
    )
    proof = secrets.token_urlsafe(32)
    flow = SocialAuthFlow(
        id=uuid4(),
        provider=provider,
        surface=surface,
        proof=hash_refresh_token(proof),
        state=state_token(),
        expires_at=now() + timedelta(minutes=20),
        data={
            "verifier": secrets.token_urlsafe(48),
            "nonce": secrets.token_urlsafe(32),
            "revision": config["revision"],
            "plan": plan,
            **({"return_to": return_to} if return_to else {}),
        },
    )
    session.add(flow)
    if provider == "bale":
        return flow, proof, f"https://ble.ir/{config['client_id']}", None
    url = f"{get_settings().public_base_url.rstrip('/')}/v1/social-auth/launch/{flow.state}"
    launch_secret = (
        secrets.token_urlsafe(32) if automatic else f"{secrets.randbelow(100_000_000):08d}"
    )
    flow.data = {**flow.data, "launch_hash": code_hash(flow, launch_secret), "automatic": automatic}
    return flow, proof, url, launch_secret


def subject(flow: SocialAuthFlow, config: dict[str, Any], value: str) -> str:
    if flow.provider in {"telegram", "bale"}:
        return f"{config['client_id']}:{value}"
    return value


async def link_for(session: AsyncSession, flow: SocialAuthFlow) -> SocialAuthLink | None:
    result = await session.scalars(
        select(SocialAuthLink).where(
            SocialAuthLink.provider == flow.provider,
            SocialAuthLink.realm == realm(flow.surface),
            SocialAuthLink.subject == flow.data.get("subject"),
        )
    )

    return result.one_or_none()


async def connect(session: AsyncSession, flow: SocialAuthFlow, owner: UUID) -> None:
    value = flow.data.get("subject")
    if not value:
        raise expired()
    scope = realm(flow.surface)
    stmt = (
        insert(SocialAuthLink)
        .values(
            id=uuid4(),
            provider=flow.provider,
            realm=scope,
            subject=value,
            staff_id=owner if scope == "staff" else None,
            user_id=owner if scope != "staff" else None,
        )
        .on_conflict_do_nothing()
        .returning(SocialAuthLink.id)
    )
    if await session.scalar(stmt) is None:
        existing = await link_for(session, flow)
        if existing is None or (existing.staff_id or existing.user_id) != owner:
            raise conflict()


def issue_email_challenge(flow: SocialAuthFlow, email: str) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    flow.data = {
        **flow.data,
        "email_target": email,
        "email_hash": code_hash(flow, code),
        "email_exp": int((now() + timedelta(minutes=8)).timestamp()),
        "email_attempts": 0,
    }
    return code


def code_hash(flow: SocialAuthFlow, code: str) -> str:
    return hmac.digest(
        get_settings().jwt_secret.encode(), f"{flow.id}:{code}".encode(), "sha256"
    ).hex()


def check_code(flow: SocialAuthFlow, prefix: str, code: str) -> bool:
    data = flow.data
    attempts = data.get(f"{prefix}_attempts", 0)
    if attempts >= 5 or data.get(f"{prefix}_exp", 0) <= now().timestamp():
        return False
    if not hmac.compare_digest(data.get(f"{prefix}_hash", ""), code_hash(flow, code)):
        flow.data = {**data, f"{prefix}_attempts": attempts + 1}
        return False
    return True


def email_message(sender: str, recipient: str, code: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = "کد تأیید ایمیل صدا‌سنج"
    message.set_content(f"کد تأیید شما {code} است و تا ۸ دقیقه اعتبار دارد.")
    return message


async def poll_bale(session: AsyncSession, config: dict[str, Any]) -> None:
    # A dedicated bot and serialized cursor prevent one worker from losing another flow's update.
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtext('social-bale-updates'))"))
    cursor = await providers.setting(session, "bale_cursor")
    offset = cursor.get("offset", 0) if cursor.get("bot") == config["client_id"] else 0
    base = "https://tapi.bale.ai/bot" + providers.secret(config["secret"])
    try:
        # Bale traffic follows the social sign-in egress route, not the messenger bot route.
        client = await messenger_proxy.client_for(
            "bale", namespace="social", read_seconds=5.0, connect_seconds=5.0
        )
        async with client:
            response = await client.post(f"{base}/getUpdates", json={"offset": offset, "limit": 50})
            response.raise_for_status()
            updates = response.json()
            if updates.get("ok") is not True:
                raise ValueError("update request failed")
            for update in updates["result"]:
                offset = max(offset, update["update_id"] + 1)
                await handle_bale_message(session, client, base, config, update.get("message", {}))
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as error:
        logger.warning("social bale poll failed error=%s", type(error).__name__)
        raise providers.failure() from None
    if offset != cursor.get("offset"):
        await providers.save_setting(
            session,
            "bale_cursor",
            {
                "offset": offset,
                "bot": config["client_id"],
            },
        )


async def handle_bale_message(
    session: AsyncSession,
    client: httpx.AsyncClient,
    base: str,
    config: dict[str, Any],
    message: dict[str, Any],
) -> None:
    chat = message.get("chat", {})
    sender = message.get("from", {})
    parts = message.get("text", "").split()
    if chat.get("type") != "private" or sender.get("is_bot") or len(parts) != 2:
        return
    if parts[0] != "/login" or type(sender.get("id")) is not int:
        return
    flow = await session.scalar(
        select(SocialAuthFlow)
        .where(
            SocialAuthFlow.state == parts[1],
            SocialAuthFlow.provider == "bale",
            SocialAuthFlow.expires_at > now(),
        )
        .with_for_update()
    )
    if not flow or flow.data.get("bale_hash") or flow.data.get("revision") != config["revision"]:
        return
    code = f"{secrets.randbelow(1_000_000):06d}"
    response = await client.post(
        f"{base}/sendMessage",
        json={
            "chat_id": chat["id"],
            "text": f"کد ورود صدا‌سنج: {code}\nکد را فقط در فرمی وارد کنید که خودتان باز کرده‌اید.",
        },
    )
    response.raise_for_status()
    if response.json().get("ok") is not True:
        raise ValueError("code delivery failed")
    flow.data = {
        **flow.data,
        "bale_hash": code_hash(flow, code),
        "bale_subject": subject(flow, config, str(sender["id"])),
        "bale_exp": int((now() + timedelta(minutes=5)).timestamp()),
    }
