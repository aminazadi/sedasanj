"""Shared client for the OpenAI-compatible AI gateways the platform can talk to.

9Router and Bifrost speak the same inference contract (`/v1/chat/completions`,
`/v1/embeddings`, `/v1/audio/transcriptions`), so the inference code paths are shared.
What differs is the control plane: the health endpoint, the shape of the model
catalogue, the model-id format and the tags written to the usage ledger. Those
differences live in :class:`GatewayFlavor` so adding a gateway is a specification, not
a second client.
"""

from __future__ import annotations

import asyncio
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.config import Settings, normalize_api_key
from app.services.ai_usage import record_usage
from app.services.provider_chat import chat_message, post_streamed_chat
from app.services.provider_errors import ProviderError, classify_http, inspect_payload

SECRET_PATTERN = re.compile(r"(?i)(bearer\s+|9r_|sk-)[A-Za-z0-9._-]+")
MODEL_PATHS = {
    "chat": "/v1/models",
    "stt": "/v1/models/stt",
    "embedding": "/v1/models/embedding",
}
MINIMUM_SAFE_VERSION = (0, 5, 2)
MODEL_KINDS = tuple(MODEL_PATHS)

_KIND_MARKERS: dict[str, tuple[str, ...]] = {
    "stt": ("whisper", "transcri", "speech-to-text", "speech_to_text", " asr", "stt"),
    "embedding": ("embed", "bge-", "bge_", "e5-", "gte-"),
    "chat": ("chat", "completion", " llm", "gpt", "claude", "llama", "gemini", "qwen"),
}


@dataclass(frozen=True)
class GatewayFlavor:
    """Control-plane quirks of one gateway."""

    name: str
    label: str
    origin: str
    provider: str
    health_path: str
    configuration_code: str
    version_gate: bool = False
    per_kind_catalog: bool = True
    requires_provider_prefix: bool = False

    def check_model(self, model: str) -> None:
        """Reject identifiers the gateway cannot route before spending a request."""
        if self.requires_provider_prefix and "/" not in model:
            raise ProviderError(
                f"{self.name}_model_format",
                f"شناسهٔ مدل {self.label} باید به شکل provider/model باشد "
                "(نمونه: openai/gpt-4o-mini).",
                retryable=False,
            )


NINE_ROUTER = GatewayFlavor(
    name="nine_router",
    label="9Router",
    origin="9router",
    provider="ninerouter_direct",
    health_path="/api/health",
    configuration_code="ninerouter_configuration",
    version_gate=True,
    per_kind_catalog=True,
)
BIFROST = GatewayFlavor(
    name="bifrost",
    label="Bifrost",
    origin="bifrost",
    provider="bifrost_direct",
    health_path="/health",
    configuration_code="bifrost_configuration",
    version_gate=False,
    per_kind_catalog=False,
    requires_provider_prefix=True,
)
OPENAI = GatewayFlavor(
    name="openai",
    label="OpenAI",
    origin="openai",
    provider="openai_direct",
    health_path="/v1/models",
    configuration_code="openai_configuration",
    version_gate=False,
    per_kind_catalog=False,
    requires_provider_prefix=False,
)
DEEPSEEK = GatewayFlavor(
    name="deepseek",
    label="DeepSeek",
    origin="deepseek",
    provider="deepseek_direct",
    health_path="/v1/models",
    configuration_code="deepseek_configuration",
    version_gate=False,
    per_kind_catalog=False,
    requires_provider_prefix=False,
)
FLAVORS = {item.name: item for item in (NINE_ROUTER, BIFROST, OPENAI, DEEPSEEK)}
DIRECT_PROVIDERS = frozenset(
    {NINE_ROUTER.provider, BIFROST.provider, OPENAI.provider, DEEPSEEK.provider}
)


def is_direct(provider: str | None) -> bool:
    """True when the capability runs on a gateway instead of the platform AISERVICE."""
    return provider in DIRECT_PROVIDERS


def flavor(name: str) -> GatewayFlavor:
    try:
        return FLAVORS[name]
    except KeyError as exc:  # pragma: no cover - guarded by the settings literal
        raise ValueError(f"unknown gateway: {name}") from exc


def redact_detail(value: object) -> str:
    return SECRET_PATTERN.sub(lambda match: f"{match.group(1)}[redacted]", str(value))[:500]


def response_json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError("provider_response", "پاسخ سرویس JSON معتبر نیست.") from exc


def _json_or_text(response: httpx.Response) -> Any:
    """Read a JSON body, falling back to the raw text when the body is not JSON."""
    try:
        return response.json()
    except ValueError:
        return response.text.strip()


def model_kind(row: dict[str, Any]) -> str | None:
    """Guess the capability of a catalogue row, or ``None`` when it carries no hint."""
    declared = " ".join(
        str(row.get(key) or "")
        for key in (
            "kind",
            "type",
            "mode",
            "architecture",
            "capabilities",
            "modalities",
            "description",
        )
    ).lower()
    for kind in ("embedding", "stt"):
        if any(marker in declared for marker in _KIND_MARKERS[kind]):
            return kind
    if any(marker in declared for marker in _KIND_MARKERS["chat"]):
        return "chat"
    identifier = str(row.get("id") or "").lower()
    for kind in ("embedding", "stt"):
        if any(marker in identifier for marker in _KIND_MARKERS[kind]):
            return kind
    return None


class GatewayClient:
    """Talk to one OpenAI-compatible gateway with the flavour's control-plane rules."""

    def __init__(
        self,
        *,
        gateway: GatewayFlavor,
        base_url: str,
        api_key: str,
        connect_timeout: float,
        read_timeout: float,
    ) -> None:
        self._flavor = gateway
        self._base = base_url.rstrip("/")
        key = normalize_api_key(api_key)
        self._secret = key
        if not self._base or not key:
            raise ProviderError(
                gateway.configuration_code,
                f"آدرس یا کلید اتصال مستقیم {gateway.label} تنظیم نشده است.",
                retryable=False,
            )
        self._headers = {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": f"sedasanj/{gateway.name.replace('_', '-')}-direct",
        }
        self._timeout = httpx.Timeout(
            connect=connect_timeout,
            read=read_timeout,
            write=max(read_timeout, 120.0),
            pool=connect_timeout,
        )
        self._client = httpx.AsyncClient(
            headers=self._headers,
            timeout=self._timeout,
            follow_redirects=False,
            http2=False,
        )

    @property
    def flavor(self) -> GatewayFlavor:
        return self._flavor

    @property
    def base_url(self) -> str:
        return self._base

    async def close(self) -> None:
        await self._client.aclose()

    def check_model(self, model: str) -> None:
        self._flavor.check_model(model)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        expected: set[int] | None = None,
        kind: str = "llm",
        **kwargs: Any,
    ) -> httpx.Response:
        label = self._flavor.label
        expected = expected or {200}
        last_error: ProviderError | None = None
        for attempt in range(3):
            try:
                if method == "POST" and path == "/v1/chat/completions":
                    response = await post_streamed_chat(
                        self._client, f"{self._base}{path}", kwargs["json"]
                    )
                else:
                    response = await self._client.request(method, f"{self._base}{path}", **kwargs)
            except httpx.TimeoutException as exc:
                last_error = ProviderError(
                    f"{kind}_provider_timeout",
                    f"ارتباط مستقیم با {label} timeout شد.",
                    retryable=True,
                )
                if attempt == 2:
                    raise last_error from exc
            except httpx.HTTPError as exc:
                last_error = ProviderError(
                    f"{kind}_provider_unavailable",
                    f"ارتباط مستقیم با {label} برقرار نشد.",
                    retryable=True,
                )
                if attempt == 2:
                    raise last_error from exc
            else:
                if response.status_code in expected:
                    return response
                safe_detail = response.text.replace(self._secret, "[redacted]")
                classified = classify_http(response.status_code, safe_detail, kind=kind)
                last_error = classified or ProviderError(
                    f"{kind}_provider_response",
                    f"{label} پاسخ HTTP {response.status_code} داد: {redact_detail(safe_detail)}",
                    retryable=response.status_code == 429 or response.status_code >= 500,
                )
                if not last_error.retryable or attempt == 2:
                    raise last_error
            await asyncio.sleep(0.25 * (2**attempt))
        if last_error is not None:
            raise last_error
        raise ProviderError(f"{kind}_provider_response", f"{label} پاسخ معتبری برنگرداند.")

    async def health(self) -> dict[str, Any]:
        """Return the health payload; the version gate only applies where it is defined."""
        label = self._flavor.label
        expected = {200} if self._flavor.version_gate else {200, 503}
        response = await self._request("GET", self._flavor.health_path, expected=expected)
        if response.status_code == 503:
            raise ProviderError(
                "gateway_unreachable",
                f"{label} آماده نیست (HTTP 503). وضعیت استور و وابستگی‌های آن را بررسی کنید.",
                retryable=False,
            )
        payload = response_json(response)
        if not isinstance(payload, dict):
            raise ProviderError(
                f"{self._flavor.provider}_response", f"پاسخ سلامت {label} نامعتبر است."
            )
        if self._flavor.version_gate:
            version = str(payload.get("version") or "").strip().lstrip("v")
            match = re.match(r"^(\d+)\.(\d+)\.(\d+)", version)
            if match and tuple(int(part) for part in match.groups()) < MINIMUM_SAFE_VERSION:
                raise ProviderError(
                    "ninerouter_unsafe_version",
                    "نسخه 9Router باید حداقل 0.5.2 باشد.",
                    retryable=False,
                )
        return payload

    async def list_models(self, kind: str) -> list[dict[str, Any]]:
        if kind not in MODEL_PATHS:
            raise ValueError("kind must be chat, stt, or embedding")
        if self._flavor.per_kind_catalog:
            response = await self._request("GET", MODEL_PATHS[kind])
        else:
            response = await self._request("GET", "/v1/models")
        payload = response_json(response)
        rows = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise ProviderError(
                f"{self._flavor.provider}_response",
                f"فهرست مدل‌های {self._flavor.label} نامعتبر است.",
            )
        catalog = [
            row for row in rows if isinstance(row, dict) and str(row.get("id") or "").strip()
        ]
        if self._flavor.per_kind_catalog:
            return catalog
        return _filter_kind(catalog, kind)

    async def embedding(self, *, model: str, content: str) -> list[float]:
        self.check_model(model)
        response = await self._request(
            "POST",
            "/v1/embeddings",
            kind="llm",
            json={"model": model, "input": content, "encoding_format": "float"},
        )
        payload = response_json(response)
        inspect_payload(payload, kind="llm")
        data = payload.get("data") if isinstance(payload, dict) else None
        vector = (
            data[0].get("embedding")
            if isinstance(data, list) and data and isinstance(data[0], dict)
            else None
        )
        if (
            not isinstance(vector, list)
            or not vector
            or len(vector) > 4096
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                for value in vector
            )
        ):
            raise ProviderError(
                "embedding_provider_response", f"{self._flavor.label} بردار معتبری برنگرداند."
            )
        await record_usage(
            payload.get("usage"),
            provider=self._flavor.provider,
            model=str(payload.get("model") or model),
            origin=self._flavor.origin,
            feature="embedding",
            output_optional=True,
        )
        return [float(value) for value in vector]

    async def chat(self, body: dict[str, Any]) -> dict[str, Any]:
        model = body.get("model")
        if isinstance(model, str):
            self.check_model(model)
        response = await self._request("POST", "/v1/chat/completions", kind="llm", json=body)
        payload = response_json(response)
        if not isinstance(payload, dict):
            raise ProviderError(f"{self._flavor.provider}_response", "پاسخ سرویس JSON معتبر نیست.")
        chat_message(payload)
        await record_usage(
            payload.get("usage"),
            provider=self._flavor.provider,
            model=str(payload.get("model") or body.get("model")),
            origin=self._flavor.origin,
        )
        return payload

    async def transcribe(
        self,
        path: Path,
        *,
        model: str,
        language: str = "fa",
        prompt: str | None = None,
    ) -> dict[str, Any]:
        self.check_model(model)
        normalized = model.lower().rsplit("/", 1)[-1]
        response_format = (
            "json"
            if normalized.startswith("gpt-4o-") and "transcribe" in normalized
            else "verbose_json"
        )
        audio = path.read_bytes()

        async def request(format_name: str) -> httpx.Response:
            form = {"model": model, "language": language, "response_format": format_name}
            if prompt:
                form["prompt"] = prompt
            return await self._request(
                "POST",
                "/v1/audio/transcriptions",
                kind="asr",
                files={"file": (path.name, audio, "audio/wav")},
                data=form,
            )

        response = await request(response_format)
        parsed = _json_or_text(response)
        inspect_payload(parsed, kind="asr")
        text = _transcription_text(parsed)
        payload: dict[str, Any] = parsed if isinstance(parsed, dict) else {"text": text}
        if not text and response_format != "text":
            fallback = await request("text")
            fallback_payload = _json_or_text(fallback)
            inspect_payload(fallback_payload, kind="asr")
            text = _transcription_text(fallback_payload)
            if text:
                payload = {"text": text}
        if not text:
            raise ProviderError(
                "asr_provider_empty",
                f"{self._flavor.label} متن قابل استفاده‌ای برنگرداند.",
                retryable=False,
            )
        payload["text"] = text
        payload.setdefault("model", model)
        duration = payload.get("duration")
        await record_usage(
            payload.get("usage"),
            provider=self._flavor.provider,
            model=str(payload["model"]),
            origin=self._flavor.origin,
            feature="asr",
            audio_seconds=float(duration) if isinstance(duration, int | float) else None,
        )
        return payload

    async def diarize(
        self,
        path: Path,
        *,
        model: str,
        num_speakers: int | None = None,
    ) -> dict[str, Any]:
        """Submit one WAV to the gateway's diarization contract and return its task.

        Both gateways forward the request to an OpenAI-compatible provider, so the shape is
        ``POST /v1/audio/diarize`` with ``model`` and an optional ``num_speakers`` hint. The
        answer is normalized to the same ``{task_id|status, status_url|result_url, segments}``
        contract that ``aiservice`` uses, so the platform proxy stays provider-agnostic.
        """
        self.check_model(model)
        form: dict[str, str] = {"model": model}
        if num_speakers is not None:
            form["num_speakers"] = str(num_speakers)
        response = await self._request(
            "POST",
            "/v1/audio/diarize",
            kind="diarize",
            files={"file": (path.name, path.read_bytes(), "audio/wav")},
            data=form,
        )
        payload = _json_or_text(response)
        inspect_payload(payload, kind="diarize")
        if not isinstance(payload, dict):
            raise ProviderError(
                f"{self._flavor.provider}_response",
                f"پاسخ تشخیص گویندهٔ {self._flavor.label} نامعتبر است.",
            )
        return payload


class NineRouterClient(GatewayClient):
    """Direct connection to 9Router, configured from the platform settings."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            gateway=NINE_ROUTER,
            base_url=settings.ninerouter_base_url,
            api_key=settings.ninerouter_api_key or "",
            connect_timeout=settings.ninerouter_connect_timeout_seconds,
            read_timeout=settings.ninerouter_read_timeout_seconds,
        )


class BifrostClient(GatewayClient):
    """Direct connection to a Bifrost gateway configured in the Settings panel."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            gateway=BIFROST,
            base_url=settings.bifrost_base_url,
            api_key=settings.bifrost_api_key or "",
            connect_timeout=settings.bifrost_connect_timeout_seconds,
            read_timeout=settings.bifrost_read_timeout_seconds,
        )


class OpenAIClient(GatewayClient):
    """Direct connection to an OpenAI-compatible gateway configured in the Settings panel."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            gateway=OPENAI,
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key or "",
            connect_timeout=settings.openai_connect_timeout_seconds,
            read_timeout=settings.openai_read_timeout_seconds,
        )


class DeepSeekClient(GatewayClient):
    """Direct connection to a DeepSeek gateway configured in the Settings panel."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            gateway=DEEPSEEK,
            base_url=settings.deepseek_base_url,
            api_key=settings.deepseek_api_key or "",
            connect_timeout=settings.deepseek_connect_timeout_seconds,
            read_timeout=settings.deepseek_read_timeout_seconds,
        )


def direct_client(settings: Settings) -> GatewayClient:
    """Build the client for whichever gateway the resolved capability selected."""
    if settings.active_ai_provider == BIFROST.provider:
        return BifrostClient(settings)
    if settings.active_ai_provider == OPENAI.provider:
        return OpenAIClient(settings)
    if settings.active_ai_provider == DEEPSEEK.provider:
        return DeepSeekClient(settings)
    return NineRouterClient(settings)


def _filter_kind(rows: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    """Pick the rows that can serve ``kind`` from a capability-agnostic catalogue.

    A gateway that exposes no capability metadata would otherwise produce an empty
    picker and lock the operator out, so an empty result falls back to the full list.
    """
    matched = [row for row in rows if model_kind(row) == kind]
    if kind == "chat":
        matched = [row for row in rows if model_kind(row) in (None, "chat")]
    return matched or rows


def _transcription_text(payload: Any) -> str:
    if isinstance(payload, str):
        return payload.strip()
    if not isinstance(payload, dict):
        return ""
    for key in ("text", "transcript", "transcription"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    for key in ("data", "result", "output"):
        nested = _transcription_text(payload.get(key))
        if nested:
            return nested
    return ""
