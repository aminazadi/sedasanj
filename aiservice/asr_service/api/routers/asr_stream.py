"""Opt-in internal WebSocket control for already uploaded ASR input."""

import asyncio
import hashlib
import json
import os
from contextlib import closing, suppress
from datetime import UTC, datetime, timedelta
from tempfile import TemporaryFile
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import (
    APIRouter,
    Header,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from starlette.concurrency import run_in_threadpool

from asr_service.api.dependencies import authorize, require_access
from asr_service.api.routers.tasks import owned_upload
from asr_service.domain.catalog import CATALOG, TINYASR_EN_FA_ID
from asr_service.infrastructure.storage import MODEL_DIR, connect, now, row
from asr_service.services import object_storage
from asr_service.services import task_queue as queue
from asr_service.services.channelized_asr import MAX_AUDIO_BYTES
from asr_service.services.inference import supports_silero
from asr_service.services.ingress import UploadCapacityError, ensure_spool_capacity, upload_slot

from .tasks import UPLOAD_TTL_HOURS

router = APIRouter()
PROTOCOL = "sedasanj.asr.v1"
MAX_REQUEST = 4096
MAX_RESULT = 256 * 1024
slots = asyncio.Semaphore(16)
LEGACY_PIPELINE = "local-silero-lab-v1"
PIPELINE = "local-silero-lab-v2"

Id = Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_id: Id


class Submit(Message):
    type: Literal["submit"]
    upload_id: Id
    idempotency_key: Id
    model: Annotated[str, Field(min_length=1, max_length=128)]
    mode: Literal["mono_call", "channelized_call"] = "mono_call"
    asset_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None


class Job(Message):
    type: Literal["subscribe", "cancel", "get_result"]
    job_id: Id


request_schema = TypeAdapter(Annotated[Submit | Job, Field(discriminator="type")])


class StreamError(Exception):
    def __init__(self, code: str, retryable: bool = False):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


def _principal(header):
    principal = authorize(header)
    # Explicit deployment allowlist. One distinct credential per tenant; never a shared key.
    allowed = os.getenv("ASR_STREAM_KEY_IDS", "").split(",")
    if principal.is_admin or principal.key_id is None or str(principal.key_id) not in allowed:
        raise HTTPException(403)
    require_access(principal, "transcription")
    return principal


def _staged(upload, owner, size, digest):
    if upload is None:
        return False
    if (
        upload["api_key_id"] != owner
        or upload["sha256"] != digest
        or upload["actual_bytes"] != size
        or not upload["object_key"].startswith(f"asr-stream-uploads/{owner}/")
    ):
        raise HTTPException(409, "asr_stream_conflict")
    if upload["status"] == "expired" or (
        upload["status"] == "completed" and upload["expires_at"] <= now()
    ):
        raise HTTPException(410, "asr_stream_upload_unavailable")
    return True


def _store_audio(upload_id, owner, size, digest, source):
    key = f"asr-stream-uploads/{owner}/{upload_id}/{uuid4().hex}.wav"
    stamp = now()
    expires = (datetime.now(UTC) + timedelta(hours=UPLOAD_TTL_HOURS)).isoformat()
    try:
        object_storage.put_audio(key, source, size)
        with closing(connect()) as db, db:
            inserted = db.execute(
                """INSERT INTO uploads(upload_id,api_key_id,status,created_at,updated_at,expires_at,
                   filename,expected_bytes,actual_bytes,sha256,object_key,backend_upload_id)
                   VALUES(?,?,'completed',?,?,?,'audio.wav',?,?,?,?,'')
                   ON CONFLICT(upload_id) DO NOTHING""",
                (upload_id, owner, stamp, stamp, expires, size, size, digest, key),
            ).rowcount
    except Exception:
        # Never expose SDK errors (can carry credentials or private storage details).
        raise HTTPException(503, "asr_stream_unavailable") from None
    if not inserted:
        # The private staging prefix also requires a bucket lifecycle rule.
        with suppress(Exception):
            object_storage.delete(key)
        _staged(row("SELECT * FROM uploads WHERE upload_id=?", (upload_id,)), owner, size, digest)


@router.put("/internal/v1/asr/uploads/{upload_id}", include_in_schema=False, status_code=204)
async def stage_audio(
    upload_id: Id,
    request: Request,
    content_length: Annotated[int, Header(gt=0, le=MAX_AUDIO_BYTES)],
    x_audio_sha256: Annotated[str, Header(pattern=r"^[0-9a-f]{64}$")],
):
    if os.getenv("ASR_STREAM_ENABLED") != "1" or request.url.scheme != "https":
        raise HTTPException(404)
    principal = await run_in_threadpool(_principal, request.headers.get("authorization"))
    if request.headers.get("content-type") != "audio/wav":
        raise HTTPException(415, "asr_stream_invalid_audio")
    upload = await run_in_threadpool(row, "SELECT * FROM uploads WHERE upload_id=?", (upload_id,))
    if _staged(upload, principal.key_id, content_length, x_audio_sha256):
        return Response(status_code=204)
    try:
        async with upload_slot():
            await run_in_threadpool(ensure_spool_capacity, queue.TASK_DIR, content_length)
            with TemporaryFile(dir=queue.TASK_DIR) as source:
                digest = hashlib.sha256()
                size = 0
                async with asyncio.timeout(20):
                    async for chunk in request.stream():
                        size += len(chunk)
                        if size > content_length:
                            raise HTTPException(413, "asr_stream_invalid_audio")
                        digest.update(chunk)
                        source.write(chunk)
                if size != content_length or digest.hexdigest() != x_audio_sha256:
                    raise HTTPException(400, "asr_stream_invalid_audio")
                source.seek(0)
                await run_in_threadpool(
                    _store_audio, upload_id, principal.key_id, size, x_audio_sha256, source
                )
    except (UploadCapacityError, TimeoutError, OSError):
        raise HTTPException(503, "asr_stream_unavailable") from None
    return Response(status_code=204)


def _submit(message: Submit, principal):
    model = message.model
    require_access(principal, "transcription", [model])
    key = f"socket-v1-{message.idempotency_key}"
    existing = queue.get_by_key(key, principal.key_id)
    if existing:
        options = json.loads(existing.get("input_json") or "{}")
        digest = queue.fingerprint("asr", [model], options, "verbose_json", message.upload_id)
        if (
            not _stream_pipeline(existing)
            or existing["request_fingerprint"] != digest
            or options.get("stream_mode", "mono_call") != message.mode
            or (message.asset_sha256 and message.asset_sha256 != options.get("sha256"))
        ):
            raise StreamError("asr_stream_conflict")
        return existing
    upload = owned_upload(message.upload_id, principal)
    if not upload.get("sha256") or (
        message.asset_sha256 and message.asset_sha256 != upload["sha256"]
    ):
        raise StreamError("asr_stream_upload_unavailable")
    if (
        upload.get("audio_encoding") != "identity"
        or not 0 < (upload["actual_bytes"] or 0) <= MAX_AUDIO_BYTES
    ):
        raise StreamError("asr_stream_invalid_audio")
    options = {
        "stream_pipeline": PIPELINE,
        "stream_mode": message.mode,
        "segmenter": "silero_vad",
        "sha256": upload["sha256"],
    }
    digest = queue.fingerprint("asr", [model], options, "verbose_json", message.upload_id)
    spec = CATALOG.get(model)
    if not (
        spec
        and spec.kind == "asr"
        and supports_silero(model)
        and (MODEL_DIR / model / ".complete").is_file()
        and (model == TINYASR_EN_FA_ID or (MODEL_DIR / "silero-vad" / ".complete").is_file())
    ):
        raise StreamError("asr_stream_model_unavailable")
    if upload["status"] != "completed" or not upload["actual_bytes"]:
        raise StreamError("asr_stream_upload_unavailable")
    task, _ = queue.enqueue(
        "asr",
        model,
        input_path=f"s3://{upload['object_key']}",
        input_data=options,
        response_format="verbose_json",
        idempotency_key=key,
        filename="audio.wav",
        audio_bytes=upload.get("uncompressed_audio_bytes") or upload["actual_bytes"],
        request_fingerprint=digest,
        api_key_id=principal.key_id,
        private_upload_id=message.upload_id,
        upload_owner=principal.key_id,
    )
    if not task:
        raise StreamError("asr_stream_busy", True)
    if task["api_key_id"] != principal.key_id or _stream_pipeline(task) != PIPELINE:
        raise StreamError("asr_stream_conflict")
    return task


def _stream_pipeline(task):
    version = json.loads(task.get("input_json") or "{}").get("stream_pipeline")
    if task["kind"] == "asr" and version in (LEGACY_PIPELINE, PIPELINE):
        return version
    return None


def dispatch(message: Submit | Job, header):
    principal = _principal(header)
    if isinstance(message, Submit):
        task = _submit(message, principal)
        kind = "accepted"
    else:
        task = queue.get_task(message.job_id)
        if not task or task["api_key_id"] != principal.key_id or not _stream_pipeline(task):
            raise StreamError("asr_stream_job_not_found")
        require_access(principal, "transcription", [task["model_id"]])
        if message.type == "cancel":
            task = queue.request_cancel(message.job_id)
            if not task:
                raise StreamError("asr_stream_job_not_found")
        kind = "terminal" if task["status"] in queue.TERMINAL else "progress"
        if message.type == "get_result":
            if task["status"] != "succeeded":
                raise StreamError("asr_stream_result_unavailable")
            if not task["result_json"] or len(task["result_json"]) > MAX_RESULT:
                raise StreamError("asr_stream_result_too_large")
            kind = "result"
    response = {
        "type": kind,
        "request_id": message.request_id,
        "job_id": task["task_id"],
        "status": task["status"],
        "attempt": task["attempts"],
        "pipeline_version": _stream_pipeline(task),
        "cancel_requested": bool(task["cancel_requested"]),
    }
    if task["status"] == "failed":
        # Never forward decoder exception text over the control channel.
        code = (task.get("error") or "").partition(": ")[2]
        response["code"] = (
            code
            if code in {"asr_stream_invalid_audio", "asr_no_speech"}
            else "asr_stream_processing_failed"
        )
    if kind == "result":
        response["result"] = json.loads(task["result_json"])
    frame = json.dumps(response, ensure_ascii=False, separators=(",", ":"))
    if len(frame.encode()) > MAX_RESULT:
        raise StreamError("asr_stream_result_too_large")
    return frame


def _error(exc):
    if isinstance(exc, StreamError):
        return exc.code, exc.retryable
    if isinstance(exc, queue.IdempotencyConflict):
        return "asr_stream_conflict", False
    if isinstance(exc, queue.PrivateUploadUnavailable):
        return "asr_stream_upload_unavailable", False
    if isinstance(exc, OverflowError) or isinstance(exc, HTTPException) and exc.status_code == 429:
        return "asr_stream_busy", True
    if isinstance(exc, HTTPException):
        return (
            "asr_stream_upload_unavailable" if exc.status_code == 404 else "asr_stream_forbidden"
        ), False
    return "asr_stream_invalid_request", False


@router.websocket("/internal/v1/asr/stream")
async def stream(socket: WebSocket):
    if (
        os.getenv("ASR_STREAM_ENABLED") != "1"
        or socket.url.scheme != "wss"
        or PROTOCOL not in socket.scope["subprotocols"]
        or slots.locked()
    ):
        await socket.close(code=1008)
        return
    header = socket.headers.get("authorization")
    async with slots:
        try:
            await run_in_threadpool(_principal, header)
        except HTTPException:
            await socket.close(code=1008)
            return
        try:
            await socket.accept(subprotocol=PROTOCOL)
            await asyncio.wait_for(
                socket.send_json(
                    {
                        "type": "hello",
                        "protocol": PROTOCOL,
                        "max_request_bytes": MAX_REQUEST,
                        "max_result_bytes": MAX_RESULT,
                        "snapshots": True,
                    }
                ),
                10,
            )
            while True:
                frame = await asyncio.wait_for(socket.receive(), 60)
                if frame["type"] == "websocket.disconnect":
                    break
                text = frame.get("text")
                if text is None or len(text.encode()) > MAX_REQUEST:
                    await socket.close(code=1009)
                    return
                request_id = None
                try:
                    message = request_schema.validate_json(text)
                    request_id = message.request_id
                    reply = await run_in_threadpool(dispatch, message, header)
                    await asyncio.wait_for(socket.send_text(reply), 10)
                except (
                    ValidationError,
                    HTTPException,
                    StreamError,
                    OverflowError,
                    queue.IdempotencyConflict,
                    queue.PrivateUploadUnavailable,
                ) as exc:
                    code, retryable = _error(exc)
                    await asyncio.wait_for(
                        socket.send_json(
                            {
                                "type": "error",
                                "request_id": request_id,
                                "code": code,
                                "retryable": retryable,
                            }
                        ),
                        10,
                    )
        except WebSocketDisconnect:
            return
        except TimeoutError:
            await socket.close(code=1008)
