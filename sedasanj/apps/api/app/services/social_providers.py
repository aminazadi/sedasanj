"""Provider credentials and protocol adapters for social authentication."""

import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlencode

import httpx
import jwt
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import PlatformSetting
from app.services.platform_secrets import decrypt_secret, encrypt_secret

Provider = Literal["google", "github", "telegram", "bale"]
Surface = Literal["customer", "signup", "quick_demo", "jalase", "staff"]
PROVIDERS: tuple[Provider, ...] = ("google", "github", "telegram", "bale")
SURFACES: tuple[Surface, ...] = ("customer", "signup", "quick_demo", "jalase", "staff")


@dataclass(frozen=True)
class OAuthProvider:
    authorization: str
    token: str
    scope: str
    jwks: str = ""
    issuer: str = ""


OAUTH = {
    "google": OAuthProvider(
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://oauth2.googleapis.com/token",
        "openid email",
        "https://www.googleapis.com/oauth2/v3/certs",
        "https://accounts.google.com",
    ),
    "github": OAuthProvider(
        "https://github.com/login/oauth/authorize",
        "https://github.com/login/oauth/access_token",
        "user:email",
    ),
    "telegram": OAuthProvider(
        "https://oauth.telegram.org/auth",
        "https://oauth.telegram.org/token",
        "openid",
        "https://oauth.telegram.org/.well-known/jwks.json",
        "https://oauth.telegram.org",
    ),
}


@dataclass(frozen=True)
class Identity:
    subject: str
    email: str | None = None


async def setting(session: AsyncSession, key: str) -> dict[str, Any]:
    row = await session.get(PlatformSetting, "social." + key)
    return json.loads(row.value) if row else {}


async def save_setting(session: AsyncSession, key: str, value: dict[str, Any]) -> None:
    stmt = insert(PlatformSetting).values(key="social." + key, value=json.dumps(value))
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[PlatformSetting.key], set_={"value": stmt.excluded.value}
        )
    )


def failure() -> ApiError:
    return ApiError(
        "social_auth_unavailable",
        "ورود با این سرویس انجام نشد. دوباره تلاش کنید یا روش دیگری را انتخاب کنید.",
    )


def secret(value: str) -> str:
    try:
        return decrypt_secret(value)
    except (RuntimeError, ValueError):
        raise failure() from None


def protected(value: str) -> str:
    try:
        return encrypt_secret(value)
    except (RuntimeError, ValueError):
        raise failure() from None


def callback_url(provider: str) -> str:
    return f"{get_settings().public_base_url.rstrip('/')}/v1/social-auth/callback/{provider}"


def authorization_url(
    provider: str, client_id: str, *, state: str, verifier: str, nonce: str
) -> str:
    spec = OAUTH[provider]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
    params = {
        "client_id": client_id,
        "redirect_uri": callback_url(provider),
        "response_type": "code",
        "scope": spec.scope,
        "state": state,
        "code_challenge": challenge.decode().rstrip("="),
        "code_challenge_method": "S256",
    }
    if spec.issuer:
        params["nonce"] = nonce
    return f"{spec.authorization}?{urlencode(params)}"


async def identify(
    provider: str, config: dict[str, Any], *, code: str, verifier: str, nonce: str
) -> Identity:
    spec = OAUTH[provider]
    client_id: str = config["client_id"]
    client_secret = secret(config["secret"])
    data = {
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": callback_url(provider),
        "grant_type": "authorization_code",
        "client_id": client_id,
    }
    headers = {"Accept": "application/json"}
    if provider == "telegram":
        credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        headers["Authorization"] = f"Basic {credentials}"
    else:
        data["client_secret"] = client_secret
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(spec.token, data=data, headers=headers)
            response.raise_for_status()
            tokens = response.json()
            if provider == "github":
                headers = {
                    "Authorization": f"Bearer {tokens['access_token']}",
                    "Accept": "application/vnd.github+json",
                }
                account = await client.get("https://api.github.com/user", headers=headers)
                account.raise_for_status()
                subject = account.json()["id"]
                if type(subject) is not int or subject <= 0:
                    raise ValueError("invalid GitHub subject")
                emails = await client.get("https://api.github.com/user/emails", headers=headers)
                emails.raise_for_status()
                email = next(
                    (
                        item["email"]
                        for item in emails.json()
                        if item["primary"] is True and item["verified"] is True
                    ),
                    None,
                )
                return Identity(str(subject), email)
            token = tokens["id_token"]
            header = jwt.get_unverified_header(token)
            jwks = await client.get(spec.jwks)
            jwks.raise_for_status()
            key = next(item for item in jwks.json()["keys"] if item.get("kid") == header["kid"])
            issuer = [spec.issuer, "accounts.google.com"] if provider == "google" else spec.issuer
            claims = jwt.decode(
                token,
                jwt.PyJWK.from_dict(key, algorithm="RS256").key,
                algorithms=["RS256"],
                audience=client_id,
                issuer=issuer,
                options={"require": ["sub", "exp", "iat", "iss", "aud"]},
            )
            # Telegram's manual OIDC flow documents S256 and may omit the nonce claim.
            if (provider == "google" or "nonce" in claims) and claims.get("nonce") != nonce:
                raise ValueError("invalid nonce")
            if claims.get("azp", client_id) != client_id:
                raise ValueError("invalid authorized party")
            email = claims.get("email") if claims.get("email_verified") is True else None
            return Identity(claims["sub"], email)
    except (httpx.HTTPError, jwt.PyJWTError, KeyError, ValueError, TypeError, StopIteration):
        raise failure() from None
