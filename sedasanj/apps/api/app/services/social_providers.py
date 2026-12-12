"""Provider credentials and protocol adapters for social authentication."""

import base64
import hashlib
import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import unquote, urlencode

import httpx
import jwt
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import PlatformSetting
from app.services import messenger_proxy
from app.services.platform_secrets import decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)

Provider = Literal["google", "github", "telegram", "bale", "bazaar"]
Surface = Literal["customer", "signup", "quick_demo", "jalase", "staff"]
PROVIDERS: tuple[Provider, ...] = ("google", "github", "telegram", "bale", "bazaar")
SURFACES: tuple[Surface, ...] = ("customer", "signup", "quick_demo", "jalase", "staff")


@dataclass(frozen=True)
class OAuthProvider:
    authorization: str
    token: str
    scope: str
    jwks: str = ""
    issuer: str = ""
    redirect_param: str = "redirect_uri"
    pkce: bool = True
    response_type: str = "code"
    token_redirect: bool = True
    userinfo: str = ""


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
    # Bazaar documents only the authorization-code flow: no PKCE, scope, nonce or id_token.
    "bazaar": OAuthProvider(
        "https://cafebazaar.ir/user/oauth",
        "https://account.cafebazaar.ir/api/v0/tokens",
        "",
        redirect_param="redirect_url",
        pkce=False,
        response_type="",
        token_redirect=False,
        userinfo="https://account.cafebazaar.ir/api/v0/userinfo",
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


def configured(config: dict[str, Any]) -> bool:
    """A provider is usable only when both its id and secret were saved."""
    return bool(config.get("client_id")) and bool(config.get("secret"))


def failure() -> ApiError:
    return ApiError(
        "social_auth_unavailable",
        "ورود با این سرویس انجام نشد. دوباره تلاش کنید یا روش دیگری را انتخاب کنید.",
    )


def unavailable() -> ApiError:
    return ApiError(
        "social_auth_unavailable",
        "این روش ورود در حال حاضر در دسترس نیست. "
        "روش دیگری را انتخاب کنید یا با پشتیبانی تماس بگیرید.",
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
    params = {"client_id": client_id, spec.redirect_param: callback_url(provider)}
    if spec.response_type:
        params["response_type"] = spec.response_type
    if spec.scope:
        params["scope"] = spec.scope
    params["state"] = state
    if spec.pkce:
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        params["code_challenge"] = challenge.decode().rstrip("=")
        params["code_challenge_method"] = "S256"
    if spec.issuer:
        params["nonce"] = nonce
    return f"{spec.authorization}?{urlencode(params)}"


async def identify(
    provider: str, config: dict[str, Any], *, code: str, verifier: str, nonce: str
) -> Identity:
    spec = OAUTH[provider]
    client_id: str = config["client_id"]
    client_secret = secret(config["secret"])
    # Bazaar's sample code unquotes the code once more before the exchange.
    if provider == "bazaar":
        code = unquote(code)
    data = {
        "code": code,
        "grant_type": "authorization_code",
        "client_id": client_id,
    }
    if spec.pkce:
        data["code_verifier"] = verifier
    if spec.token_redirect:
        data["redirect_uri"] = callback_url(provider)
    headers = {"Accept": "application/json"}
    if provider == "telegram":
        credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        headers["Authorization"] = f"Basic {credentials}"
    else:
        data["client_secret"] = client_secret
    try:
        # Telegram's OAuth host is filtered on Iranian deployments; social sign-in has its own
        # proxy route, independent of the messenger bot egress.
        client = (
            await messenger_proxy.client_for(
                "telegram", namespace="social", read_seconds=10.0, connect_seconds=8.0
            )
            if provider == "telegram"
            else httpx.AsyncClient(timeout=10)
        )
        async with client:
            response = await client.post(spec.token, data=data, headers=headers)
            response.raise_for_status()
            tokens = response.json()
            if spec.userinfo:
                token_type = tokens.get("token_type") or "Bearer"
                info = await client.get(
                    spec.userinfo,
                    headers={"Authorization": f"{token_type} {tokens['access_token']}"},
                )
                info.raise_for_status()
                account = info.json()["account_id"]
                if type(account) not in {int, str} or not str(account):
                    raise ValueError("invalid Bazaar account")
                return Identity(str(account))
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
            claims = await _oidc_claims(client, provider, spec, token, client_id)
            # Telegram's manual OIDC flow documents S256 and may omit the nonce claim.
            if (provider == "google" or "nonce" in claims) and claims.get("nonce") != nonce:
                raise ValueError("invalid nonce")
            if claims.get("azp", client_id) != client_id:
                raise ValueError("invalid authorized party")
            email = claims.get("email") if claims.get("email_verified") is True else None
            return Identity(str(claims["sub"]), email)
    except (
        httpx.HTTPError,
        jwt.PyJWTError,
        KeyError,
        ValueError,
        TypeError,
        StopIteration,
    ) as error:
        logger.warning(
            "social identity failed provider=%s error=%s", provider, type(error).__name__
        )
        raise failure() from None


GOOGLE_TOKENINFO = "https://oauth2.googleapis.com/tokeninfo"


async def _oidc_claims(
    client: httpx.AsyncClient,
    provider: str,
    spec: OAuthProvider,
    token: str,
    client_id: str,
) -> dict[str, Any]:
    """Verify an id_token against the provider's published signing keys."""
    header = jwt.get_unverified_header(token)
    try:
        jwks = await client.get(spec.jwks)
        jwks.raise_for_status()
        key = next(item for item in jwks.json()["keys"] if item.get("kid") == header["kid"])
    except (httpx.HTTPError, KeyError, StopIteration):
        # Google serves oauth2.googleapis.com in every network but geo-blocks the
        # www.googleapis.com certificate host in some of them. tokeninfo lives on the
        # reachable host and still verifies the signature before returning the claims.
        if provider != "google":
            raise
        logger.warning("social jwks unavailable provider=%s; using tokeninfo", provider)
        return await _google_tokeninfo(client, token, client_id)
    issuer = [spec.issuer, "accounts.google.com"] if provider == "google" else spec.issuer
    return jwt.decode(
        token,
        jwt.PyJWK.from_dict(key, algorithm="RS256").key,
        algorithms=["RS256"],
        audience=client_id,
        issuer=issuer,
        options={"require": ["sub", "exp", "iat", "iss", "aud"]},
    )


async def _google_tokeninfo(
    client: httpx.AsyncClient, token: str, client_id: str
) -> dict[str, Any]:
    response = await client.get(GOOGLE_TOKENINFO, params={"id_token": token})
    response.raise_for_status()
    claims: dict[str, Any] = response.json()
    moment = int(time.time())
    if claims.get("aud") != client_id or claims.get("azp", client_id) != client_id:
        raise ValueError("invalid audience")
    if claims.get("iss") not in {"https://accounts.google.com", "accounts.google.com"}:
        raise ValueError("invalid issuer")
    if int(claims.get("exp", 0)) <= moment or int(claims.get("iat", 0)) > moment + 300:
        raise ValueError("invalid token lifetime")
    # tokeninfo verified the signature over the whole payload, so the nonce can be
    # read from the token itself even if tokeninfo does not echo it back.
    payload = jwt.decode(token, options={"verify_signature": False})
    if "nonce" in payload:
        claims["nonce"] = payload["nonce"]
    if claims.get("email_verified") in ("true", "True"):
        claims["email_verified"] = True
    return claims
