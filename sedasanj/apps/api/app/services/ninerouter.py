"""9Router-specific entry points on top of the shared gateway client.

The inference and control-plane logic lives in :mod:`app.services.ai_gateways`; this module
keeps the 9Router name and its settings binding so existing callers do not change.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from app.metrics import llm_truncated_total
from app.services.ai_gateways import (
    BIFROST,
    DEEPSEEK,
    MINIMUM_SAFE_VERSION,
    MODEL_PATHS,
    NINE_ROUTER,
    OPENAI,
    BifrostClient,
    DeepSeekClient,
    GatewayClient,
    NineRouterClient,
    OpenAIClient,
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
    "OPENAI",
    "DEEPSEEK",
    "MODEL_PATHS",
    "BifrostClient",
    "GatewayClient",
    "NineRouterClient",
    "OpenAIClient",
    "DeepSeekClient",
    "_transcription_text",
    "direct_client",
    "is_direct",
    "redact_detail",
    "response_json",
    "retry_json_chat",
]


# A `finish_reason=length` answer is a budget problem, not a wrong request: ask once more
# with twice the room, and stop at this ceiling. The shared gateways are part of the
# correction path, so this rule has to live here too — without it one cut JSON answer failed
# the whole model and, with a single configured model, ended as «همه مدل‌های تصحیح متن ناموفق».
TRUNCATION_RETRY_CAP = 8192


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
    An answer cut at the output cap is retried wider before it counts as a failure.
    """
    json_object: dict[str, Any] = {"type": "json_object"}
    budget = max_tokens
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "max_tokens": budget,
        "response_format": response_format or json_object,
    }
    last_error: Exception | None = None
    repaired = False
    schema_fallback_used = False
    while True:
        try:
            payload = await client.chat(body)
        except ProviderError as exc:
            if exc.stop_reason in {"length", "content_filter"}:
                if budget >= TRUNCATION_RETRY_CAP:
                    llm_truncated_total.labels(cap="exhausted").inc()
                    raise
                # A cut answer is a budget problem: widen repeatedly until the cap
                # before giving up. One doubling was not enough for a long transcript
                # whose JSON body needs several thousand output tokens.
                budget = min(budget * 2, TRUNCATION_RETRY_CAP)
                body["max_tokens"] = budget
                llm_truncated_total.labels(cap="low").inc()
                continue
            if schema_fallback_used or body["response_format"] is json_object:
                raise
            # A provider or model that rejects the strict schema still gets one plain
            # json_object attempt: the contract lives in the prompt as well.
            schema_fallback_used = True
            body["response_format"] = json_object
            continue
        content = payload["choices"][0].get("message", {}).get("content")
        try:
            parsed = json.loads(str(content))
            if isinstance(parsed, dict):
                return parsed
        except (TypeError, ValueError) as exc:
            last_error = exc
        if repaired:
            break
        repaired = True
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
