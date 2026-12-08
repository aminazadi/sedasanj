from __future__ import annotations

import asyncio
import time
from collections.abc import Sequence

import httpx
from redis.exceptions import RedisError

from app.services import ratelimit
from app.services.demo_settings import DemoSettings

SEND_URL = "https://sms.3300.ir/api/wsSend.ashx"
_next_send = 0.0


class NeginSmsError(Exception):
    def __init__(self, detail: str, *, retryable: bool = False, unknown: bool = False) -> None:
        super().__init__(f"negin_sms: {detail}")
        self.retryable = retryable
        self.unknown = unknown


async def _reserve_slot(username: str) -> None:
    global _next_send
    redis = ratelimit.redis_connection()
    deadline = time.monotonic() + 5.5
    while True:
        now = time.monotonic()
        if redis is None:
            if now >= _next_send:
                _next_send = now + 5
                return
        elif await redis.set(f"sms:negin:send:{username}", "1", nx=True, ex=5):
            return
        if now >= deadline:
            raise NeginSmsError("send interval exceeded", retryable=True)
        await asyncio.sleep(0.25)


async def send(
    mobile: str,
    settings: DemoSettings,
    *,
    message: str = "",
    template_index: int | None = None,
    values: Sequence[str] = (),
) -> None:
    if not settings.negin_username or not settings.negin_password:
        raise NeginSmsError("web service credentials missing")
    body: dict[str, str | int] = {
        "username": settings.negin_username,
        "password": settings.negin_password,
        "mobile": mobile,
    }
    if template_index is None:
        if not settings.negin_line or not message.strip():
            raise NeginSmsError("sender line or message missing")
        body.update(type=0, line=settings.negin_line, message=message)
    else:
        if template_index < 0 or any("|" in value for value in values):
            raise NeginSmsError("invalid template index or values")
        body.update(type=2, template=template_index, message="|".join(values))

    try:
        await _reserve_slot(settings.negin_username)
    except RedisError as exc:
        raise NeginSmsError("send interval unavailable", retryable=True) from exc
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
            response = await client.post(SEND_URL, json=body)
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as exc:
        raise NeginSmsError("connection unavailable", retryable=True) from exc
    except httpx.HTTPError as exc:
        raise NeginSmsError("send outcome unknown", unknown=True) from exc
    if response.status_code in {409, 429}:
        raise NeginSmsError(f"HTTP {response.status_code}", retryable=True)
    if not response.is_success:
        raise NeginSmsError(f"HTTP {response.status_code}", unknown=response.status_code >= 500)
    result = None
    try:
        result = response.json()
        status = int(str(result["status"]))
        if status != -1:
            raise NeginSmsError(f"provider status {status}", retryable=status == 4)
        message_id = int(str(result["data"]["message_id"]))
    except (ValueError, KeyError, TypeError) as exc:
        if isinstance(result, dict) and result.get("relogin") == "1":
            raise NeginSmsError("web service credentials rejected") from exc
        raise NeginSmsError("invalid provider response", unknown=True) from exc
    if message_id <= 1000:
        raise NeginSmsError(f"provider message code {message_id}", retryable=message_id == 4)
