"""Platform registry: which adapter serves which platform, and the one host each uses.

Hosts are constants here and nowhere else. No tenant can supply a base URL, so the SSRF question
does not arise rather than being validated around. Adding a platform is one entry in `PLATFORMS`.

Eitaa is absent by decision: it has no official bot API with inbound messages, only a paid
send-only relay, so it can never host the assistant chat. Its value stays in the database CHECK and
the API `Literal` so re-enabling it later costs an adapter class and one line here, not a migration.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote

from app.config import get_settings
from app.services.messenger.base import Capabilities, MessengerBot
from app.services.messenger.rubika import RubikaBot
from app.services.messenger.telegram import TELEGRAM_TEXT_LIMIT, TelegramBot

Platform = Literal["telegram", "bale", "rubika", "soroush"]

# The order is the order the panel renders them in.
PLATFORM_ORDER: tuple[Platform, ...] = ("telegram", "bale", "rubika", "soroush")


@dataclass(frozen=True)
class PlatformSpec:
    code: Platform
    label: str
    base_url: str
    # Telegram-shaped platforms share one adapter class; only the base URL differs.
    telegram_shaped: bool
    capabilities: Capabilities
    # Whether the platform documents a `secret_token` for the webhook. Only Telegram does; the
    # other three carry the secret in the registered URL's query string instead.
    documented_webhook_secret: bool
    # Platform-specific onboarding, shown to the tenant next to the token field.
    token_help: str


_TELEGRAM_SHAPED = Capabilities(
    max_text_chars=TELEGRAM_TEXT_LIMIT,
    supports_markdown=False,
    supports_document=True,
    max_file_bytes=50 * 1024 * 1024,
    # Telegram documents `editMessageText`; Bale and Soroush are Telegram-compatible and are
    # assumed to support it (⚠ not confirmed). The progress reporter falls back to plain sends
    # the first time a platform rejects an edit.
    supports_edit=True,
)

PLATFORMS: dict[Platform, PlatformSpec] = {
    "telegram": PlatformSpec(
        code="telegram",
        label="تلگرام",
        base_url="https://api.telegram.org",
        telegram_shaped=True,
        capabilities=_TELEGRAM_SHAPED,
        documented_webhook_secret=True,
        token_help="توکن را از @BotFather بگیرید. اتصال از ایران معمولاً به پروکسی نیاز دارد.",
    ),
    "bale": PlatformSpec(
        code="bale",
        label="بله",
        # Bale answers on 443 and 88; 443 is the one the deployment must stay on.
        base_url="https://tapi.bale.ai",
        telegram_shaped=True,
        capabilities=_TELEGRAM_SHAPED,
        documented_webhook_secret=False,
        token_help="توکن را از @BotFather در بله بگیرید. فقط قالب Markdown پشتیبانی می‌شود.",
    ),
    "rubika": PlatformSpec(
        code="rubika",
        label="روبیکا",
        base_url="https://botapi.rubika.ir/v3",
        telegram_shaped=False,
        capabilities=Capabilities(
            max_text_chars=4000,  # ⚠ undocumented; confirmed in the lab
            supports_markdown=False,
            supports_document=True,
            max_file_bytes=50 * 1024 * 1024,
            # ⚠ Rubika's `editMessageText` is not lab-confirmed; the reporter falls back to sends.
            supports_edit=True,
        ),
        documented_webhook_secret=False,
        token_help="توکن ربات را از بخش ربات‌های روبیکا بگیرید. آپلود فایل سه‌مرحله‌ای است.",
    ),
    "soroush": PlatformSpec(
        code="soroush",
        label="سروش",
        base_url="https://api.splus.ir",
        telegram_shaped=True,
        capabilities=_TELEGRAM_SHAPED,
        documented_webhook_secret=False,
        token_help="توکن را از بخش ربات‌ساز سروش (splus.ir/botfather) بگیرید.",
    ),
}


def get_platform(platform: str) -> PlatformSpec | None:
    spec: PlatformSpec | None = PLATFORMS.get(platform)  # type: ignore[call-overload]
    return spec


def is_enabled(platform: str) -> bool:
    """Whether this deployment can serve `platform` at all.

    Only Rubika is conditional, and only because its wire facts are unverified: the setting is read
    here rather than in the four call sites, so "is it turned on" has one answer everywhere.
    """
    if platform == "rubika":
        return get_settings().messenger_rubika_enabled
    return get_platform(platform) is not None


def enabled_platforms() -> tuple[Platform, ...]:
    """`PLATFORM_ORDER`, minus anything this deployment has switched off."""
    return tuple(code for code in PLATFORM_ORDER if is_enabled(code))


def build_bot(platform: str, token: str) -> MessengerBot | None:
    """Adapter for `(platform, token)`, or None when the platform is not enabled here."""
    spec = get_platform(platform)
    if spec is None or not is_enabled(platform):
        return None
    if spec.telegram_shaped:
        return TelegramBot(spec.code, token, spec.base_url, capabilities=spec.capabilities)
    return RubikaBot(token)


def capabilities_for(platform: str) -> Capabilities | None:
    """The platform's limits, or None when it is off here — the same answer `build_bot` gives.

    A caller that got capabilities for a disabled platform would go on to stage a delivery or a
    reply whose adapter does not exist, so the two functions must refuse together.
    """
    spec = get_platform(platform)
    return spec.capabilities if spec and is_enabled(platform) else None


# Platforms that cannot send a secret header carry it in the query string instead; the ingress
# compares it in constant time with the stored value.
WEBHOOK_SECRET_QUERY_KEY = "s"


def webhook_path(platform: str, bot_key: str) -> str:
    """Path the platform is told to call. `bot_key` is the platform's own bot id, so it has no
    extension and survives the web-server's dot-path rule."""
    return f"/v1/messenger/webhook/{platform}/{bot_key}"


def webhook_url(public_base_url: str, platform: str, bot_key: str, secret: str | None) -> str:
    """The URL handed to the platform, carrying the secret only where no header exists.

    Telegram documents `secret_token`, so its secret stays in the request body and the URL stays
    clean. Bale, Rubika and Soroush document no such field; for them the secret must ride in the
    query string, which `ingress.presented_secret` reads. The caller keeps the secret-free path for
    display and audit, never this URL.
    """
    url = f"{public_base_url.rstrip('/')}{webhook_path(platform, bot_key)}"
    spec = get_platform(platform)
    if secret and spec is not None and not spec.documented_webhook_secret:
        return f"{url}?{WEBHOOK_SECRET_QUERY_KEY}={quote(secret, safe='')}"
    return url


class UnsupportedPlatform(Exception):
    def __init__(self, platform: str) -> None:
        super().__init__(platform)
        self.platform = platform
