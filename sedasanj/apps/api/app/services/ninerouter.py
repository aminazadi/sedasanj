"""9Router-specific entry points on top of the shared gateway client.

The inference and control-plane logic lives in :mod:`app.services.ai_gateways`; this module
keeps the 9Router name and its settings binding so existing callers do not change.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from app.services.ai_gateways import (
    BIFROST,
    MINIMUM_SAFE_VERSION,
    MODEL_PATHS,
    NINE_ROUTER,
    BifrostClient,
    GatewayClient,
    NineRouterClient,
    _transcription_text,
    direct_client,
    is_direct,
    redact_detail,
    response_json,
)
from app.services.provider_errors import ProviderError

__all__ = [
    "BIFROST",
    "MINIMUM_SAFE_VERSION",
    "NINE_ROUTER",
    "MODEL_PATHS",
    "BifrostClient",
    "GatewayClient",
    "NineRouterClient",
    "_transcription_text",
    "direct_client",
    "is_direct",
    "redact_detail",
    "response_json",
    "retry_json_chat",
]


async def retry_json_chat(
    client: GatewayClient,
    *,
    model: str,
    messages: list[dict[str, str]],
    max_tokens: int,
    response_format: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ask for a JSON object, optionally constrained by a strict ``json_schema``.

    A provider or model that does not support the schema must never break the flow: when the
    schema request is rejected, the call is repeated once with plain ``json_object`` mode.
    """
    json_object: dict[str, Any] = {"type": "json_object"}
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "max_tokens": max_tokens,
        "response_format": response_format or json_object,
    }
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            payload = await client.chat(body)
        except ProviderError:
            if body["response_format"] is json_object:
                raise
            body["response_format"] = json_object
            payload = await client.chat(body)
        content = payload["choices"][0].get("message", {}).get("content")
        try:
            parsed = json.loads(str(content))
            if isinstance(parsed, dict):
                return parsed
        except (TypeError, ValueError) as exc:
            last_error = exc
        if attempt == 0:
            body["messages"] = [
                *messages,
                {"role": "assistant", "content": str(content or "")},
                {
                    "role": "user",
                    "content": (
                        "خروجی قبلی JSON معتبر نبود. فقط یک شیء JSON معتبر مطابق قرارداد برگردان."
                    ),
                },
            ]
            await asyncio.sleep(0)
    raise ProviderError(
        "llm_provider_response",
        f"{client.flavor.label} پس از یک تلاش اصلاح، JSON معتبر برنگرداند.",
    ) from last_error
