"""Forward a meeting's audio to whichever speaker diarizer the operator configured.

Both routers use this module: the stand-alone Jalase-Negar app (personal
meetings) and the meetings module (organization meetings), for both the call
pipeline's mono diarization and the app's "analyze speakers" button.

The provider is an admin setting (``diarization_provider``), read per request so
a change applies without a restart:

* ``aiservice`` — the local durable queue at ``POST /v1/audio/diarize`` (free,
  the default).
* ``ninerouter_direct`` / ``bifrost_direct`` — the same contract on the chosen
  gateway, with the model picked in *Models → speaker diarization*.

aiservice returns a durable task; a gateway may answer with a finished result or
with its own task id. Both are normalized here so neither router knows the
difference.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast
from urllib.parse import quote
from uuid import UUID

import httpx
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, normalize_api_key
from app.db import session_scope
from app.errors import ApiError
from app.services import ai_gateways
from app.services.meeting_audio import diarization_upload_name
from app.services.platform import resolve_provider_settings
from app.services.provider_errors import ProviderError

DIARIZATION_FAILED = "meeting_diarization_failed"


def _settings_base(settings: Settings) -> tuple[str, str]:
    base = (settings.voicesanj_base_url or "").rstrip("/")
    key = normalize_api_key(settings.voicesanj_api_key)
    if not base or not key:
        raise ApiError(
            DIARIZATION_FAILED,
            "سرویس تشخیص گوینده روی سرور تنظیم نشده است؛ "
            "نشانی و کلید سرویس تحلیل را در تنظیمات مدیر بررسی کنید.",
            retryable=False,
        )
    return base, key


def _provider(runtime: Settings) -> str:
    return runtime.diarization_provider or "aiservice"


def _gateway_client(runtime: Settings) -> ai_gateways.GatewayClient:
    if not ai_gateways.is_direct(_provider(runtime)):
        raise ApiError(DIARIZATION_FAILED, "مسیر تشخیص گوینده روی گیت‌وی تنظیم نشده است.")
    return ai_gateways.direct_client(runtime)


def _gateway_label(provider: str) -> str:
    if provider == ai_gateways.BIFROST.provider:
        return ai_gateways.BIFROST.label
    if provider == ai_gateways.OPENAI.provider:
        return ai_gateways.OPENAI.label
    if provider == ai_gateways.DEEPSEEK.provider:
        return ai_gateways.DEEPSEEK.label
    return ai_gateways.NINE_ROUTER.label


def _api_error(exc: ProviderError, provider: str) -> ApiError:
    """A provider's typed failure as the one code the app and the help page already know.

    Without this, a ``ProviderError`` escapes the route unchanged and the panel shows a
    generic 500 instead of the Persian next step. The gateway's own label is kept in front
    of the detail so the operator knows which of the two rows to fix.
    """
    return ApiError(
        DIARIZATION_FAILED,
        f"تشخیص گوینده روی {_gateway_label(provider)} انجام نشد: {exc.detail}",
        retryable=exc.retryable,
    )


def _gateway_model(runtime: Settings, provider: str) -> str:
    """The model chosen for this gateway, so the proxy never routes a gateway to a local id."""
    if provider == ai_gateways.BIFROST.provider:
        prefix = "bifrost"
    elif provider == ai_gateways.OPENAI.provider:
        prefix = "openai"
    elif provider == ai_gateways.DEEPSEEK.provider:
        prefix = "deepseek"
    else:
        prefix = "ninerouter"
    # Only the gateway's own field counts: falling back to the AISERVICE id would send a
    # local bundle name to a remote gateway, which fails with an opaque provider error.
    model = str(getattr(runtime, f"{prefix}_diarization_model", "") or "").strip()
    if not model:
        raise ApiError(
            DIARIZATION_FAILED,
            "برای تشخیص گوینده روی گیت‌وی، ابتدا مدل تشخیص گویندگان را در تنظیمات مدل انتخاب کنید.",
            retryable=False,
        )
    return model


def _gateway_base(runtime: Settings, provider: str) -> str:
    if provider == ai_gateways.BIFROST.provider:
        return (runtime.bifrost_base_url or "").rstrip("/")
    if provider == ai_gateways.OPENAI.provider:
        return (runtime.openai_base_url or "").rstrip("/")
    if provider == ai_gateways.DEEPSEEK.provider:
        return (runtime.deepseek_base_url or "").rstrip("/")
    return (runtime.ninerouter_base_url or "").rstrip("/")


def _gateway_key(runtime: Settings, provider: str) -> str:
    if provider == ai_gateways.BIFROST.provider:
        return normalize_api_key(runtime.bifrost_api_key or "")
    if provider == ai_gateways.OPENAI.provider:
        return normalize_api_key(runtime.openai_api_key or "")
    if provider == ai_gateways.DEEPSEEK.provider:
        return normalize_api_key(runtime.deepseek_api_key or "")
    return normalize_api_key(runtime.ninerouter_api_key or "")


def status_url(status_prefix: str, task_id: str) -> str:
    """Platform polling path for a task created under [status_prefix]."""
    return f"{status_prefix}/{task_id}"


async def _json(url: str, key: str) -> tuple[int, dict[str, object]]:
    """GET a JSON object from aiservice, keeping its status for the caller."""
    headers = {"Authorization": f"Bearer {key}", "User-Agent": "sedasanj-platform"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, read=60.0)) as client:
            response = await client.get(url, headers=headers)
    except httpx.HTTPError as exc:
        raise ApiError(
            DIARIZATION_FAILED,
            "ارتباط با سرویس تشخیص گوینده برقرار نشد؛ کمی بعد دوباره تلاش کنید.",
        ) from exc
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    body = cast(dict[str, object], payload) if isinstance(payload, dict) else {}
    return response.status_code, body


def _accepted_payload(
    payload: dict[str, object],
    *,
    meeting_id: UUID,
    status_prefix: str,
    synchronous: bool,
) -> dict[str, object]:
    """Attach the platform's polling URL, or mark an already-finished answer as done."""
    task_id = payload.get("task_id") or payload.get("id")
    if not synchronous and isinstance(task_id, str) and task_id:
        payload["task_id"] = task_id
        payload["status_url"] = status_url(status_prefix, task_id)
    payload.setdefault("meeting_id", str(meeting_id))
    return payload


async def post_audio(
    *,
    meeting_id: UUID,
    path: Path,
    filename: str,
    num_speakers: int | None,
    status_prefix: str,
    runtime: Settings,
) -> dict[str, object]:
    """Upload one WAV to the configured diarizer and return the accepted task payload."""
    provider = _provider(runtime)
    if ai_gateways.is_direct(provider):
        return await _post_gateway(
            meeting_id=meeting_id,
            path=path,
            num_speakers=num_speakers,
            status_prefix=status_prefix,
            runtime=runtime,
        )
    return await _post_aiservice(
        meeting_id=meeting_id,
        path=path,
        filename=filename,
        num_speakers=num_speakers,
        status_prefix=status_prefix,
        runtime=runtime,
    )


async def _post_aiservice(
    *,
    meeting_id: UUID,
    path: Path,
    filename: str,
    num_speakers: int | None,
    status_prefix: str,
    runtime: Settings,
) -> dict[str, object]:
    base, key = _settings_base(runtime)
    url = f"{base}{runtime.aiservice_diarization_path}"
    headers = {"Authorization": f"Bearer {key}", "User-Agent": "sedasanj-platform"}
    data: dict[str, str] = {"model": (runtime.diarization_model or "").strip()}
    if not data["model"]:
        del data["model"]
    if num_speakers is not None:
        data["num_speakers"] = str(num_speakers)
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, read=300.0)) as client:
            with path.open("rb") as handle:
                files = {"file": (filename, handle, "audio/wav")}
                response = await client.post(url, headers=headers, files=files, data=data)
    except httpx.HTTPError as exc:
        raise ApiError(
            DIARIZATION_FAILED,
            "ارتباط با سرویس تشخیص گوینده برقرار نشد؛ کمی بعد دوباره تلاش کنید.",
        ) from exc
    if response.status_code not in (200, 201, 202):
        raise ApiError(
            DIARIZATION_FAILED,
            f"تشخیص گوینده روی سرور انجام نشد (HTTP {response.status_code}). "
            "وضعیت سرویس تحلیل را بررسی کنید و دوباره تلاش کنید.",
        )
    try:
        decoded: object = response.json()
    except ValueError:
        decoded = {"status": "accepted"}
    payload: dict[str, object] = (
        cast(dict[str, object], decoded) if isinstance(decoded, dict) else {}
    )
    if not payload:
        payload["status"] = "accepted"
    return _accepted_payload(
        payload, meeting_id=meeting_id, status_prefix=status_prefix, synchronous=False
    )


async def _post_gateway(
    *,
    meeting_id: UUID,
    path: Path,
    num_speakers: int | None,
    status_prefix: str,
    runtime: Settings,
) -> dict[str, object]:
    client = _gateway_client(runtime)
    provider = _provider(runtime)
    try:
        model = _gateway_model(runtime, provider)
        try:
            payload = await client.diarize(path, model=model, num_speakers=num_speakers)
        except ProviderError as exc:
            raise _api_error(exc, provider) from exc
    finally:
        await client.close()
    finished = isinstance(payload.get("segments"), list)
    return _accepted_payload(
        cast(dict[str, object], payload),
        meeting_id=meeting_id,
        status_prefix=status_prefix,
        synchronous=finished,
    )


async def task_payload(
    *,
    meeting_id: UUID,
    task_id: str,
    status_prefix: str,
    runtime: Settings,
) -> dict[str, object]:
    """Poll a task and attach its segments once the diarizer finishes."""
    provider = _provider(runtime)
    if ai_gateways.is_direct(provider):
        return await _gateway_task_payload(
            meeting_id=meeting_id,
            task_id=task_id,
            status_prefix=status_prefix,
            runtime=runtime,
            provider=provider,
        )
    base, key = _settings_base(runtime)
    safe_task_id = quote(task_id, safe="")
    status_code, payload = await _json(f"{base}/v1/tasks/{safe_task_id}", key)
    if status_code == 404:
        raise ApiError(
            DIARIZATION_FAILED,
            "وظیفهٔ تشخیص گوینده پیدا نشد؛ جلسه را دوباره به سرور بفرستید.",
            retryable=False,
        )
    if status_code != 200:
        raise ApiError(
            DIARIZATION_FAILED,
            f"وضعیت تشخیص گوینده خوانده نشد (HTTP {status_code}).",
        )
    if payload.get("filename") not in (None, diarization_upload_name(meeting_id)):
        raise ApiError(
            DIARIZATION_FAILED,
            "این وظیفهٔ تشخیص گوینده به این جلسه تعلق ندارد.",
            retryable=False,
        )
    if payload.get("status") in {"succeeded", "partially_succeeded"}:
        result_status, result = await _json(f"{base}/v1/tasks/{safe_task_id}/result", key)
        if result_status != 200 or not isinstance(result.get("segments"), list):
            raise ApiError(
                DIARIZATION_FAILED,
                "نتیجهٔ تشخیص گوینده دریافت نشد؛ کمی بعد دوباره تلاش کنید.",
                retryable=True,
            )
        payload["segments"] = result["segments"]
    payload["status_url"] = status_url(status_prefix, task_id)
    return payload


async def _gateway_task_payload(
    *,
    meeting_id: UUID,
    task_id: str,
    status_prefix: str,
    runtime: Settings,
    provider: str,
) -> dict[str, object]:
    base = _gateway_base(runtime, provider)
    key = _gateway_key(runtime, provider)
    if not base or not key:
        raise ApiError(
            DIARIZATION_FAILED,
            "آدرس یا کلید اتصال گیت‌وی تشخیص گوینده تنظیم نشده است؛ "
            "آن را در تنظیمات مدیر بررسی کنید.",
            retryable=False,
        )
    safe_task_id = quote(task_id, safe="")
    status_code, payload = await _json(f"{base}/v1/tasks/{safe_task_id}", key)
    if status_code == 404:
        raise ApiError(
            DIARIZATION_FAILED,
            "وظیفهٔ تشخیص گوینده پیدا نشد؛ جلسه را دوباره به سرور بفرستید.",
            retryable=False,
        )
    if status_code != 200:
        raise ApiError(
            DIARIZATION_FAILED,
            f"وضعیت تشخیص گوینده خوانده نشد (HTTP {status_code}).",
        )
    if payload.get("status") in {"succeeded", "partially_succeeded"} and not isinstance(
        payload.get("segments"), list
    ):
        result_status, result = await _json(f"{base}/v1/tasks/{safe_task_id}/result", key)
        if result_status != 200 or not isinstance(result.get("segments"), list):
            raise ApiError(
                DIARIZATION_FAILED,
                "نتیجهٔ تشخیص گوینده دریافت نشد؛ کمی بعد دوباره تلاش کنید.",
                retryable=True,
            )
        payload["segments"] = result["segments"]
    payload.setdefault("meeting_id", str(meeting_id))
    payload["status_url"] = status_url(status_prefix, task_id)
    return payload


@asynccontextmanager
async def spooled_upload(upload: UploadFile, *, prefix: str) -> AsyncIterator[Path]:
    """Copy an incoming upload to a temp file without holding it in memory."""
    descriptor, name = tempfile.mkstemp(prefix=prefix, suffix=".wav")
    path = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            while block := await upload.read(1024 * 1024):
                handle.write(block)
        yield path
    finally:
        path.unlink(missing_ok=True)
        await upload.close()


async def resolve_runtime(session: AsyncSession | None = None) -> Settings:
    """Settings with the admin's diarization provider, model and gateway keys resolved.

    A tenant-scoped session cannot see the control-plane settings table, so the routers
    call this without one and the function opens its own staff session.
    """
    try:
        if session is not None:
            return await resolve_provider_settings(session, capability="diarization")
        async with session_scope(None, staff=True) as control:
            return await resolve_provider_settings(control, capability="diarization")
    except ProviderError as exc:
        # A gateway chosen with no model is a configuration answer, not a crash: the route
        # must return the Persian next step the panel already shows.
        raise ApiError(DIARIZATION_FAILED, exc.detail, retryable=exc.retryable) from exc


__all__ = [
    "DIARIZATION_FAILED",
    "post_audio",
    "resolve_runtime",
    "spooled_upload",
    "status_url",
    "task_payload",
]
