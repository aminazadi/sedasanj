"""Deployment-wide copy that onboarding messages use.

`/start` answers a stranger before any tenant is known, so the text it sends cannot come from a
tenant's settings. The only tenant-independent text an operator may change is the tutorial link
shown next to the pairing instruction — a single value in `platform_settings`, the same table the
platform switches and proxy routes use.

An unset link is a real state, not an error: the tutorial line is simply absent from the message.
Storing an empty string is how "cleared" is represented, so a row that exists with no value is the
same answer as no row at all.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import PlatformSetting

TUTORIAL_URL_KEY = "messenger.start.tutorial_url"
MAX_URL_LENGTH = 500


async def tutorial_url(control: AsyncSession) -> str | None:
    """The tutorial link to append to onboarding messages, or None when it is not set."""
    row = await control.get(PlatformSetting, TUTORIAL_URL_KEY)
    if row is None:
        return None
    value = (row.value or "").strip()
    return value or None


def normalize_tutorial_url(raw: str | None) -> str | None:
    """Validate an operator-supplied link before it is ever shown to a chat.

    The message is plain text, so nothing here is rendered as HTML; the check is about intent —
    an absolute http(s) address with a host, no whitespace, and a length a messenger will carry.
    Refusing `javascript:`, relative paths and bare hostnames keeps a typo from becoming a
    confusing instruction in every new chat.
    """
    value = (raw or "").strip()
    if not value:
        return None
    if len(value) > MAX_URL_LENGTH:
        raise ApiError(
            "invalid_request",
            "لینک آموزش بیش از حد طولانی است؛ نشانی کوتاه‌تری وارد کنید.",
        )
    if any(character.isspace() for character in value):
        raise ApiError(
            "invalid_request",
            "لینک آموزش نباید فاصله داشته باشد؛ نشانی کامل را یک‌جا وارد کنید.",
        )
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ApiError(
            "invalid_request",
            "لینک آموزش باید نشانی کامل با http:// یا https:// باشد؛ مثلاً https://example.com/help",
        )
    return value


async def set_tutorial_url(control: AsyncSession, raw: str | None) -> str | None:
    """Store (or clear) the link. Returns what is now in effect, so the caller can echo it."""
    value = normalize_tutorial_url(raw)
    row = await control.get(PlatformSetting, TUTORIAL_URL_KEY)
    if row is None:
        control.add(PlatformSetting(key=TUTORIAL_URL_KEY, value=value or ""))
    else:
        row.value = value or ""
    await control.flush()
    return value
