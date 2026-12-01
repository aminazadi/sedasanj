"""Forward a meeting's audio to the self-hosted aiservice diarizer.

Both routers use this module: the stand-alone Jalase-Negar app (personal
meetings) and the meetings module (organization meetings). aiservice returns a
durable task; the platform only queues it and exposes the task for polling, so
neither route holds a request open for a long recording.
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

from app.config import get_settings, normalize_api_key
from app.errors import ApiError
from app.services.meeting_audio import diarization_upload_name

DIARIZATION_FAILED = "meeting_diarization_failed"


def credentials() -> tuple[str, str]:
    """Base URL and bearer key of the self-hosted diarization service."""
    settings = get_settings()
    base = (settings.voicesanj_base_url or "").rstrip("/")
    key = normalize_api_key(settings.voicesanj_api_key)
    if not base or not key:
        raise ApiError(
            DIARIZATION_FAILED,
            "سرویس تشخیص گوینده روی سرور تنظیم نشده است؛ با پشتیبانی تماس بگیرید.",
            retryable=False,
        )
    return base, key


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


async def post_audio(
    *,
    meeting_id: UUID,
    path: Path,
    filename: str,
    num_speakers: int | None,
    status_prefix: str,
) -> dict[str, object]:
    """Upload one WAV to aiservice and return the accepted task payload."""
    base, key = credentials()
    url = f"{base}{get_settings().aiservice_diarization_path}"
    headers = {"Authorization": f"Bearer {key}", "User-Agent": "sedasanj-platform"}
    data: dict[str, str] = {}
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
            f"تشخیص گوینده روی سرور انجام نشد (HTTP {response.status_code}).",
        )
    try:
        payload = response.json()
    except ValueError:
        payload = {"status": "accepted"}
    if not isinstance(payload, dict):
        payload = {"status": "accepted"}
    task_id = payload.get("task_id")
    if isinstance(task_id, str) and task_id:
        payload["status_url"] = status_url(status_prefix, task_id)
    payload.setdefault("meeting_id", str(meeting_id))
    return cast(dict[str, object], payload)


async def task_payload(
    *,
    meeting_id: UUID,
    task_id: str,
    status_prefix: str,
) -> dict[str, object]:
    """Poll a task and attach its segments once aiservice finishes."""
    base, key = credentials()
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
        if result_status == 200 and isinstance(result.get("segments"), list):
            payload["segments"] = result["segments"]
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
