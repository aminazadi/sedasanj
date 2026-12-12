"""Outbound SOCKS5 proxy for messenger platforms, kept in the control database.

Iranian deployments reach `api.telegram.org` and the other messenger hosts only through a proxy,
while the Iranian-operated platforms (Bale, Rubika, Soroush) sometimes need the opposite — a direct
route, or their own hop.  So the proxy is **per route**, not one global setting: a single global
proxy would break whichever side it is the wrong way round for.

`socks5://` resolves DNS at the proxy, `socks5h://` resolves at our own server.  The former is what
a censored egress actually needs, so it is the default.  `httpx` gains SOCKS support through
`socksio`, which is a declared dependency of this project (`httpx[socks]`).

Only a super-admin writes these values, and the resulting dial target is a network address, not an
HTTP request target — the messenger adapters still pin their own host constants, so this widens the
egress path but not the SSRF surface of what a tenant can make us fetch.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from urllib.parse import quote

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import control_session_scope
from app.errors import ApiError
from app.models import PlatformSetting
from app.services.platform_secrets import decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)

PREFIX = "messenger.proxy."

# One proxy namespace per egress purpose. Messenger bots and the social-login callbacks leave the
# server for different reasons and are operated independently, so they must not share a route:
# changing the Telegram bot hop must never silently re-route sign-in.
NAMESPACES: dict[str, str] = {
    "messenger": PREFIX,
    "social": "social.proxy.",
}

# Route keys. `telegram` carries Telegram only; the Iranian-operated platforms share `iran` so one
# hop covers all three, which is how these deployments are actually wired.
ROUTES: dict[str, str] = {
    "telegram": "تلگرام",
    "iran": "بله، روبیکا و سروش",
}
# Only platforms that actually ship. Eitaa stays in the database CHECK and the API `Literal` so it
# can be re-enabled without a migration, but it must not appear here: this map is what the admin
# page renders, and advertising a route for a platform with no adapter would be a lie.
PLATFORM_ROUTE: dict[str, str] = {
    "telegram": "telegram",
    "bale": "iran",
    "rubika": "iran",
    "soroush": "iran",
}
DEFAULT_SCHEME = "socks5"

_HOST = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
_BAD_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


@dataclass(frozen=True)
class ProxyState:
    route: str
    enabled: bool
    scheme: str = DEFAULT_SCHEME
    host: str = ""
    port: int | None = None
    username: str = ""
    password: str = field(default="", repr=False)

    @property
    def configured(self) -> bool:
        return bool(self.host and self.port)

    @property
    def usable(self) -> bool:
        return self.enabled and self.configured

    @property
    def url(self) -> str:
        """The proxy URL handed to httpx. Never log this: it may carry a password."""
        if not self.configured:
            return ""
        if self.username:
            credentials = quote(self.username, safe="")
            if self.password:
                credentials += ":" + quote(self.password, safe="")
            return f"{self.scheme}://{credentials}@{self.host}:{self.port}"
        return f"{self.scheme}://{self.host}:{self.port}"

    def hint(self) -> str:
        """A log-safe description: no credentials at all."""
        if not self.configured:
            return ""
        return f"{self.scheme}://{self.host}:{self.port}"


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


async def _rows(session: AsyncSession, prefix: str = PREFIX) -> dict[str, str]:
    result = await session.execute(
        select(PlatformSetting).where(PlatformSetting.key.like(f"{prefix}%"))
    )
    return {row.key: row.value for row in result.scalars()}


def _state(route: str, rows: dict[str, str], prefix: str = PREFIX) -> ProxyState:
    namespace = f"{prefix}{route}."
    raw_password = rows.get(namespace + "password", "")
    try:
        password = decrypt_secret(raw_password) if raw_password else ""
    except RuntimeError:
        # A wrong PLATFORM_SECRETS_KEY must not take out every messenger route at once; the route
        # simply fails its connection and the admin re-enters the password.
        logger.error(
            "messenger proxy password cannot be decrypted",
            extra={"extra_fields": {"code": "messenger_proxy_invalid", "route": route}},
        )
        password = ""
    port_text = (rows.get(namespace + "port") or "").strip()
    port = int(port_text) if port_text.isdigit() else None
    return ProxyState(
        route=route,
        enabled=_truthy(rows.get(namespace + "enabled")),
        scheme=(rows.get(namespace + "scheme") or DEFAULT_SCHEME).strip() or DEFAULT_SCHEME,
        host=(rows.get(namespace + "host") or "").strip(),
        port=port,
        username=(rows.get(namespace + "username") or "").strip(),
        password=password,
    )


async def load_with(session: AsyncSession, namespace: str = "messenger") -> dict[str, ProxyState]:
    prefix = NAMESPACES[namespace]
    rows = await _rows(session, prefix)
    return {route: _state(route, rows, prefix) for route in ROUTES}


async def load_all(namespace: str = "messenger") -> dict[str, ProxyState]:
    """Proxy state from the control database, usable from any request or worker."""
    async with control_session_scope() as control:
        return await load_with(control, namespace)


async def state_for_platform(platform: str, namespace: str = "messenger") -> ProxyState | None:
    """The usable proxy for one platform, or None to dial directly.

    A worker calls this per send, so a disabled or broken route degrades to a direct connection
    instead of hard-failing every message.
    """
    route = PLATFORM_ROUTE.get(platform)
    if route is None:
        return None
    state = (await load_all(namespace))[route]
    return state if state.usable else None


def _validate(scheme: str, host: str, port: int | None) -> None:
    if scheme not in {"socks5", "socks5h", "http", "https"}:
        raise ApiError("messenger_proxy_invalid", "نوع پروکسی باید socks5 یا socks5h یا http باشد.")
    if host.lower() in _BAD_HOSTS or not _HOST.match(host):
        raise ApiError(
            "messenger_proxy_invalid",
            "آدرس پروکسی معتبر نیست؛ نشانی سرور پروکسی را بدون http:// وارد کنید.",
        )
    if port is None or not (1 <= port <= 65535):
        raise ApiError("messenger_proxy_invalid", "شماره پورت پروکسی باید بین ۱ تا ۶۵۵۳۵ باشد.")


async def save(
    session: AsyncSession,
    route: str,
    *,
    enabled: bool | None,
    scheme: str | None,
    host: str | None,
    port: int | None,
    username: str | None,
    password: str | None,
    namespace: str = "messenger",
) -> ProxyState:
    if route not in ROUTES:
        raise ApiError("not_found", "مسیر پروکسی پیدا نشد.")
    prefix = NAMESPACES[namespace]

    async def put(name: str, value: str) -> None:
        key = f"{prefix}{route}.{name}"
        row = await session.get(PlatformSetting, key)
        if row is None:
            session.add(PlatformSetting(key=key, value=value))
        else:
            row.value = value

    current = (await load_with(session, namespace))[route]
    next_scheme = (scheme or current.scheme or DEFAULT_SCHEME).strip()
    next_host = (host if host is not None else current.host).strip()
    next_port = port if port is not None else current.port
    next_username = (username if username is not None else current.username).strip()
    next_enabled = enabled if enabled is not None else current.enabled
    if next_enabled or next_host:
        _validate(next_scheme, next_host, next_port)

    await put("scheme", next_scheme)
    await put("host", next_host)
    await put("port", str(next_port) if next_port is not None else "")
    await put("username", next_username)
    if password is not None:
        # An empty field clears the password; a non-empty one is sealed at rest.
        await put("password", encrypt_secret(password))
    await put("enabled", "true" if next_enabled else "false")
    await session.flush()
    return (await load_with(session, namespace))[route]


def client_options(state: ProxyState | None) -> dict[str, object]:
    """httpx kwargs carrying the proxy, or an empty dict for a direct connection."""
    if state is None or not state.usable:
        return {}
    return {"proxy": state.url}


# One known, side-effect-free endpoint per platform, used only by `probe()`.  A GET on a token-less
# info method is the cheapest way to prove the *route* works without sending anything.
PROBE_URLS: dict[str, str] = {
    "telegram": "https://api.telegram.org",
    "bale": "https://tapi.bale.ai",
    "rubika": "https://botapi.rubika.ir",
    "soroush": "https://api.splus.ir",
}

# Social sign-in talks to the OAuth hosts, not the bot API, so its probe must dial those: a proxy
# can reach api.telegram.org and still fail oauth.telegram.org.
PROBE_URLS_BY_NAMESPACE: dict[str, dict[str, str]] = {
    "messenger": PROBE_URLS,
    "social": {
        "telegram": "https://oauth.telegram.org",
        "bale": "https://tapi.bale.ai",
    },
}


class ProxyProbeResult:
    """Outcome of one reachability probe. `ok` means the host answered *through the route*."""

    __slots__ = ("detail", "latency_ms", "ok")

    def __init__(self, ok: bool, latency_ms: int, detail: str) -> None:
        self.ok = ok
        self.latency_ms = latency_ms
        self.detail = detail


async def probe(route: str, platform: str, namespace: str = "messenger") -> ProxyProbeResult:
    """Dial the platform host through this route and report what happened.

    Three outcomes are deliberately distinguished, because they need different fixes from the
    operator:

    - the host answered (any HTTP status, even 404): the route is **good**, the proxy works;
    - the TCP/TLS handshake failed or the proxy refused: `messenger_proxy_unreachable`, fix the
      proxy address, credentials or the server itself;
    - a timeout: the route is reachable but slow or filtered — usually the wrong proxy for this
      platform, or the host needs a different egress.

    Never returns the proxy URL or credentials in `detail`.
    """
    target = PROBE_URLS_BY_NAMESPACE[namespace].get(platform)
    if target is None:
        raise ApiError("not_found", "این پیام‌رسان پشتیبانی نمی‌شود.")
    state = (await load_all(namespace))[route]
    if not state.usable:
        raise ApiError(
            "messenger_proxy_invalid",
            "ابتدا آدرس و پورت پروکسی را ذخیره و فعال کنید، بعد اتصال را آزمایش کنید.",
        )
    started = time.monotonic()
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0, connect=8.0),
            follow_redirects=False,
            **client_options(state),  # type: ignore[arg-type]
        ) as client:
            await client.get(target)
    except httpx.TimeoutException:
        elapsed = int((time.monotonic() - started) * 1000)
        return ProxyProbeResult(
            False, elapsed, "پاسخی از طریق پروکسی نرسید؛ پروکسی یا مسیر خروجی را بررسی کنید."
        )
    except httpx.HTTPError as exc:
        elapsed = int((time.monotonic() - started) * 1000)
        logger.warning(
            "messenger proxy probe failed",
            extra={
                "extra_fields": {
                    "code": "messenger_proxy_unreachable",
                    "route": route,
                    "platform": platform,
                    "proxy": state.hint(),
                    "error": type(exc).__name__,
                }
            },
        )
        return ProxyProbeResult(
            False,
            elapsed,
            "اتصال به پروکسی برقرار نشد؛ آدرس، پورت، نام کاربری و رمز را بررسی کنید.",
        )
    elapsed = int((time.monotonic() - started) * 1000)
    return ProxyProbeResult(True, elapsed, "اتصال از طریق پروکسی برقرار است.")


async def client_for(
    platform: str,
    *,
    namespace: str = "messenger",
    read_seconds: float = 30.0,
    connect_seconds: float = 5.0,
) -> httpx.AsyncClient:
    """An AsyncClient dialled through the platform's proxy, if one is configured and usable.

    Redirects stay off on every messenger call: a bot token sits in the request path, and following
    one would forward it to another origin.
    """
    state = await state_for_platform(platform, namespace)
    return httpx.AsyncClient(
        timeout=httpx.Timeout(read_seconds, connect=connect_seconds),
        follow_redirects=False,
        **client_options(state),  # type: ignore[arg-type]
    )
