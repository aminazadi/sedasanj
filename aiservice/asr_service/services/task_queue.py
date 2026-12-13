"""Durable sequential multi-model task orchestration."""

import hashlib
import json
import logging
import os
import random
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
from contextlib import closing, nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path

from asr_service.domain.catalog import CATALOG
from asr_service.infrastructure.failures import record_failure
from asr_service.infrastructure.ninerouter import (
    NineRouterClient,
    NineRouterEmptyTranscriptionError,
    NineRouterError,
    is_configured_model,
    resolve_settings,
)
from asr_service.infrastructure.storage import (
    DATA_DIR,
    MODEL_DIR,
    connect,
    execute,
    now,
    row,
    rows,
)

from asr_service.domain.catalog import TINYASR_EN_FA_ID

from . import object_storage
from . import gpu_runtime
from .audio_compression import decompress_gzip
from .channelized_asr import InvalidStreamAudio, transcribe_channels
from .inference import (
    AsrModelUnavailableError, NoSpeechDetectedError, silero_cpu_only, supports_silero, transcribe,
)
from .ingress import ensure_spool_capacity
from .resources import (
    DECISION_MAX_CONCURRENT,
    LLM_MAX_CONCURRENT,
    TASK_WORKERS,
    InferenceCapacityError,
    admission_allowed,
    inference_slot,
)
from .tinyasr import InvalidTinyAsrAudio
from .token_usage import SOURCE_UNAVAILABLE, normalize_usage
from .text_processing import chat_completion, process_messages, process_response
from .text_processing import process as process_text

logger = logging.getLogger(__name__)

TASK_DIR = DATA_DIR / "tasks"
WORKERS = TASK_WORKERS
# Tasks waiting or running. Large on purpose: work beyond live capacity is queued, not refused;
# disk and audio-byte limits below are the real brakes.
QUEUE_LIMIT = max(WORKERS, int(os.getenv("ASR_QUEUE_LIMIT", "1000")))
# Optional fairness: queued+running tasks one API key may hold (0 = unlimited).
QUEUE_PER_KEY_LIMIT = max(0, int(os.getenv("ASR_QUEUE_PER_KEY_LIMIT", "0")))
REMOTE_WORKERS = max(1, int(os.getenv("ASR_REMOTE_WORKERS", "2")))
DECISION_QUEUE_LIMIT = max(1, int(os.getenv("ASR_DECISION_QUEUE_LIMIT", "256")))
QUEUE_MAX_AUDIO_BYTES = max(
    1, int(os.getenv("ASR_QUEUE_MAX_AUDIO_MB", "8192"))
) * 1024 * 1024
QUEUE_MAX_MODEL_RUNS = max(
    QUEUE_LIMIT, int(os.getenv("ASR_QUEUE_MAX_MODEL_RUNS", str(QUEUE_LIMIT * 2)))
)
MAX_ATTEMPTS = max(1, int(os.getenv("ASR_TASK_MAX_ATTEMPTS", "2")))
MAX_MODELS = max(1, int(os.getenv("ASR_MAX_MODELS_PER_TASK", "5")))
STALE_SECONDS = max(60, int(os.getenv("ASR_TASK_STALE_SECONDS", "120")))
RESULT_TTL_HOURS = max(1, int(os.getenv("ASR_TASK_RESULT_TTL_HOURS", "168")))
CHAT_TASK_TIMEOUT_SECONDS = max(121, int(os.getenv("ASR_CHAT_TASK_TIMEOUT_SECONDS", "900")))
POLL_SECONDS = max(0.1, float(os.getenv("ASR_TASK_POLL_SECONDS", ".5")))
TERMINAL = {"succeeded", "partially_succeeded", "failed", "cancelled"}
RUN_TERMINAL = {"succeeded", "failed", "cancelled", "skipped"}
# A GPU-only task waits in the queue for a compatible GPU this long before it fails.
GPU_UNAVAILABLE_TTL_SECONDS = max(0, int(os.getenv("ASR_GPU_UNAVAILABLE_TTL_SECONDS", "21600")))
# Infrastructure interruptions (restart, expired heartbeat) are not the task's fault: they do not
# consume attempts, but a task that keeps killing its worker is still stopped after this many.
MAX_INTERRUPTIONS = max(1, int(os.getenv("ASR_TASK_MAX_INTERRUPTIONS", "5")))
# Out-of-memory / device-busy failures requeue without consuming attempts for this long.
CAPACITY_REQUEUE_MAX_SECONDS = max(60, int(os.getenv("ASR_CAPACITY_REQUEUE_MAX_SECONDS", "86400")))
CAPACITY_MAX_REQUEUES = max(1, int(os.getenv("ASR_CAPACITY_MAX_REQUEUES", "30")))
GPU_SUPERVISOR_SECONDS = max(1.0, float(os.getenv("ASR_GPU_SUPERVISOR_SECONDS", "15")))
MAINTENANCE_SECONDS = max(1.0, float(os.getenv("ASR_MAINTENANCE_SECONDS", "10")))
GPU_UNAVAILABLE_CODE = "gpu_unavailable"
GPU_UNAVAILABLE_DETAIL = (
    "Enable a compatible GPU and install the model's CUDA artifacts, "
    "or change AISERVICE execution mode to Auto."
)


_work_signal = threading.Condition()
_draining = threading.Event()
# On shutdown, stop claiming and give running tasks this long to finish before workers are stopped.
DRAIN_SECONDS = max(0.0, float(os.getenv("ASR_DRAIN_SECONDS", "25")))


def is_draining():
    return _draining.is_set()


def queue_stats():
    """Queue depth per kind/status and the age of the oldest task still waiting to start."""
    counts = rows(
        "SELECT kind,status,count(*) AS n FROM tasks WHERE status IN ('queued','retrying','running') GROUP BY kind,status"
    )
    oldest = row("SELECT min(created_at) AS at FROM tasks WHERE status IN ('queued','retrying')")
    return {
        "counts": counts,
        "oldest_waiting_seconds": round(_age_seconds(oldest["at"]), 1) if oldest and oldest["at"] else 0.0,
    }


def notify_work():
    """Wake idle workers now instead of letting them sleep out the poll interval."""
    with _work_signal:
        _work_signal.notify_all()


def _has_ready_work():
    """Cheap read-only check so an idle poll never takes the SQLite write lock."""
    stamp = now()
    return bool(
        row(
            """SELECT 1 AS ready FROM tasks t JOIN task_runs r ON r.task_id=t.task_id
               WHERE t.status IN ('queued','retrying') AND t.available_at<=?
               AND r.status IN ('pending','retrying') AND r.available_at<=? LIMIT 1""",
            (stamp, stamp),
        )
    )


def _age_seconds(created_at):
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(created_at)).total_seconds()
    except (TypeError, ValueError):
        return 0


def uses_ninerouter(kind, model_id):
    local = CATALOG.get(model_id)
    if (
        local is not None
        and local.kind == kind
        and (MODEL_DIR / model_id / ".complete").exists()
    ):
        return False
    return is_configured_model(kind, model_id)


def get_task(task_id):
    return row("SELECT * FROM tasks WHERE task_id=?", (task_id,))


def get_runs(task_id):
    return rows("SELECT * FROM task_runs WHERE task_id=? ORDER BY position", (task_id,))


def scoped_idempotency_key(key, api_key_id=None):
    """Namespace caller-provided keys so different customers cannot collide."""
    return (
        f"{api_key_id if api_key_id is not None else 'legacy'}:{key}" if key else None
    )


def get_by_key(key, api_key_id=None):
    if not key:
        return None
    scoped = scoped_idempotency_key(key, api_key_id)
    found = row("SELECT * FROM tasks WHERE idempotency_key=?", (scoped,))
    if found:
        return found
    # Compatibility for tasks created before keys were namespaced.
    return row(
        "SELECT * FROM tasks WHERE idempotency_key=? AND api_key_id IS ?",
        (key, api_key_id),
    )


def queue_depth():
    return row(
        "SELECT count(*) n FROM tasks WHERE status IN ('queued','retrying','running')"
    )["n"]


def cancel_all_active():
    """Persistently cancel every queued or executing asynchronous task.

    Native ASR/LLM calls cannot be safely interrupted from a Python thread.
    This function records cancellation before the administrator-triggered
    process restart, so the replacement worker starts with a clean queue.
    """
    stamp = now()
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        active = [
            dict(item)
            for item in db.execute(
                "SELECT task_id,usage_id,input_path FROM tasks "
                "WHERE status IN ('queued','retrying','running')"
            ).fetchall()
        ]
        chat_usage = [
            item["id"]
            for item in db.execute(
                """SELECT id FROM usage u WHERE filename='chat.completions'
                   AND status IN ('queued','processing')
                   AND NOT EXISTS(SELECT 1 FROM tasks t WHERE t.usage_id=u.id)"""
            ).fetchall()
        ]
        if not active and not chat_usage:
            return []
        ids = [item["task_id"] for item in active]
        if ids:
            marks = ",".join("?" for _ in ids)
            db.execute(
                f"UPDATE tasks SET status='cancelled',cancel_requested=1,finished_at=?,"
                f"updated_at=?,worker_id=NULL,heartbeat_at=NULL,error='Interrupted by administrator' "
                f"WHERE task_id IN ({marks})",
                (stamp, stamp, *ids),
            )
            db.execute(
                f"UPDATE task_runs SET status=CASE WHEN status='processing' THEN 'cancelled' ELSE 'skipped' END,"
                f"finished_at=?,updated_at=?,worker_id=NULL,heartbeat_at=NULL,error='Interrupted by administrator' "
                f"WHERE task_id IN ({marks}) AND status IN ('pending','retrying','processing')",
                (stamp, stamp, *ids),
            )
        usage_ids = [item["usage_id"] for item in active if item.get("usage_id")]
        if usage_ids:
            usage_marks = ",".join("?" for _ in usage_ids)
            db.execute(
                f"UPDATE usage SET status='failed',finished_at=?,error='Interrupted by administrator' "
                f"WHERE id IN ({usage_marks})",
                (stamp, *usage_ids),
            )
        if chat_usage:
            chat_marks = ",".join("?" for _ in chat_usage)
            db.execute(
                f"UPDATE usage SET status='failed',finished_at=?,error='Interrupted by administrator' "
                f"WHERE id IN ({chat_marks})",
                (stamp, *chat_usage),
            )
    for item in active:
        log_task(item["task_id"], "Interrupted by administrator; service is restarting", "warning", "cancelled")
    return active


def request_cancel(task_id):
    """Cancel a queued task now, or flag a running one for cancellation at its next checkpoint."""
    stamp = now()
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        task = db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if not task:
            return None
        task = dict(task)
        if task["status"] == "running":
            db.execute("UPDATE tasks SET cancel_requested=1,updated_at=? WHERE task_id=?", (stamp, task_id))
        elif task["status"] in {"queued", "retrying"}:
            db.execute(
                "UPDATE tasks SET status='cancelled',cancel_requested=1,finished_at=?,updated_at=? WHERE task_id=?",
                (stamp, stamp, task_id),
            )
            db.execute(
                "UPDATE usage SET status='failed',finished_at=?,error='Cancelled' WHERE id=?",
                (stamp, task.get("usage_id")),
            )
            db.execute(
                "UPDATE task_runs SET status='skipped',finished_at=?,updated_at=?,error='Skipped after cancellation' WHERE task_id=? AND status IN ('pending','retrying')",
                (stamp, stamp, task_id),
            )
    if task["status"] in {"queued", "retrying"}:
        record_failure(
            phase="processing",
            reason="task_cancelled",
            detail="Task was cancelled before processing completed",
            task_id=task_id,
            usage_id=task.get("usage_id"),
            client_ip=task.get("client_ip"),
            dedupe_key=f"task:{task_id}:cancelled",
        )
        log_task(task_id, "Task was cancelled before execution", "warning", "cancelled")
        if task["input_path"]:
            _delete_input(task["input_path"])
    return get_task(task_id)


def recover_interrupted_chat_completions():
    """Close synchronous OpenAI usage rows left by a process restart."""
    stamp = now()
    with closing(connect()) as db, db:
        return db.execute(
            """UPDATE usage SET status='failed',finished_at=?,
               error='Service restarted before chat completion finished'
               WHERE filename='chat.completions' AND status IN ('queued','processing')
               AND NOT EXISTS(SELECT 1 FROM tasks t WHERE t.usage_id=usage.id)""",
            (stamp,),
        ).rowcount


def fingerprint(kind, models, input_data, response_format, content_sha256=None):
    payload = {
        "kind": kind,
        "models": models,
        "input": input_data or {},
        "response_format": response_format,
        "content_sha256": content_sha256,
    }
    return hashlib.sha256(
        json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _remote_key(input_path):
    return input_path[5:] if input_path and input_path.startswith("s3://") else None


def _delete_input(input_path):
    """Remove either a durable local spool file or its private S3 object."""
    key = _remote_key(input_path)
    try:
        if key:
            object_storage.delete(key)
            execute(
                "UPDATE uploads SET status='deleted',updated_at=? WHERE object_key=? AND status='scheduled'",
                (now(), key),
            )
        elif input_path:
            Path(input_path).unlink(missing_ok=True)
    except Exception:
        # Cleanup must never invalidate an already-completed task result.
        pass


def _materialize_input(task):
    """Return a local file ready for native inference and whether it is temporary."""
    key = _remote_key(task.get("input_path"))
    if not key:
        return task["input_path"], False
    TASK_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(task.get("filename") or "audio").suffix
    handle = tempfile.NamedTemporaryFile(dir=TASK_DIR, suffix=suffix, delete=False)
    local_path = handle.name
    handle.close()
    try:
        data = json.loads(task.get("input_json") or "{}")
        encoded_path = local_path
        if data.get("audio_encoding") == "gzip":
            encoded_path = f"{local_path}.gz"
            Path(local_path).unlink(missing_ok=True)
        if data.get("stream_pipeline"):
            with object_storage.open_object(key) as source:
                payload = source.read(int(task["audio_bytes"]) + 1)
            size, digest = len(payload), hashlib.sha256(payload).hexdigest()
            Path(encoded_path).write_bytes(payload)
        else:
            size, digest = object_storage.download(key, encoded_path)
        expected_encoded_size = data.get("compressed_audio_bytes") or task.get("audio_bytes")
        if size != expected_encoded_size:
            raise ValueError("Downloaded object size does not match task metadata")
        expected = data.get("sha256")
        if expected and digest != expected:
            raise ValueError("Downloaded object SHA-256 does not match upload declaration")
        if data.get("audio_encoding") == "gzip":
            with open(encoded_path, "rb") as source, open(local_path, "wb") as output:
                result = decompress_gzip(
                    source, output, maximum_bytes=QUEUE_MAX_AUDIO_BYTES,
                    expected_bytes=data.get("uncompressed_audio_bytes"),
                    on_progress=lambda decoded: ensure_spool_capacity(
                        TASK_DIR, max(0, decoded - task.get("audio_bytes", 0))
                    ),
                )
            Path(encoded_path).unlink(missing_ok=True)
            if result["audio_bytes"] != task.get("audio_bytes"):
                raise ValueError("Uncompressed audio size does not match task metadata")
        return local_path, True
    except Exception:
        Path(local_path).unlink(missing_ok=True)
        Path(f"{local_path}.gz").unlink(missing_ok=True)
        raise


def _diarize_result(local_input, args, on_progress=None):
    """Run speaker diarization on a materialized input and shape the task result.

    Segments carry both the millisecond ids the app reads and the second-based
    aliases the older audio routes returned, so one payload serves both.
    """
    from .speech_segmentation import diarization_regions

    regions = diarization_regions(
        local_input,
        num_speakers=args.get("num_speakers") or -1,
        min_seconds=float(args.get("min_seconds", 0.3)),
        padding_seconds=0.0,
        progress=on_progress,
    )
    segments = []
    speaker_ids = []
    for region in regions:
        speaker = int(region.speaker or 0)
        segments.append(
            {
                "start_ms": int(round(region.start * 1000)),
                "end_ms": int(round(region.end * 1000)),
                "speaker_id": speaker,
                "speaker": speaker,
                "start": region.start,
                "end": region.end,
            }
        )
        if speaker not in speaker_ids:
            speaker_ids.append(speaker)
    duration = None
    try:
        import soundfile as sf

        audio, sample_rate = sf.read(local_input, dtype="float32", always_2d=True)
        duration = len(audio) / max(sample_rate, 1)
    except Exception:
        # The segments are the answer; a missing duration only leaves the
        # length of the run unrecorded.
        pass
    return {
        "segments": segments,
        "speakers": [{"id": speaker} for speaker in speaker_ids],
        "num_speakers": len(speaker_ids),
        "duration": duration,
    }


def _event(table, key, value, message, level="info", event_type="message"):
    try:
        stamp = now()
        if table == "task_events":
            task = get_task(value)
            if not task:
                return
            execute(
                "INSERT INTO task_events(task_id,usage_id,created_at,level,event_type,message) VALUES(?,?,?,?,?,?)",
                (
                    value,
                    task["usage_id"],
                    stamp,
                    level,
                    event_type,
                    str(message)[:16000],
                ),
            )
        else:
            execute(
                f"INSERT INTO {table}({key},created_at,level,event_type,message) VALUES(?,?,?,?,?)",
                (value, stamp, level, event_type, str(message)[:16000]),
            )
        # Keep the legacy aggregate log populated during the compatibility window.
        with closing(connect()) as db, db:
            if table == "task_events":
                usage = db.execute(
                    "SELECT u.id,u.execution_log FROM usage u JOIN tasks t ON t.usage_id=u.id WHERE t.task_id=?",
                    (value,),
                ).fetchone()
            else:
                usage = db.execute(
                    "SELECT u.id,u.execution_log FROM usage u JOIN tasks t ON t.usage_id=u.id JOIN task_runs r ON r.task_id=t.task_id WHERE r.id=?",
                    (value,),
                ).fetchone()
            if usage:
                events = json.loads(usage["execution_log"] or "[]")
                events.append({"at": stamp, "message": str(message)[:16000]})
                db.execute(
                    "UPDATE usage SET execution_log=? WHERE id=?",
                    (json.dumps(events, ensure_ascii=False), usage["id"]),
                )
    except Exception:
        pass


def log_task(task_id, message, level="info", event_type="message"):
    task = get_task(task_id)
    if task:
        _event("task_events", "task_id", task_id, message, level, event_type)


def log_run(run_id, message, level="info", event_type="message"):
    _event("task_run_events", "run_id", run_id, message, level, event_type)


def public_task(task, include_result=True):
    if not task:
        return None
    runs = get_runs(task["task_id"])
    models = [x["model_id"] for x in runs] or [task["model_id"]]
    out = {
        k: task.get(k)
        for k in (
            "task_id",
            "kind",
            "status",
            "created_at",
            "started_at",
            "finished_at",
            "updated_at",
            "model_id",
            "filename",
            "response_format",
            "attempts",
            "max_attempts",
            "duration_seconds",
            "processing_seconds",
            "progress",
            "error",
        )
    }
    if runs:
        out["attempts"] = sum(x["attempts"] for x in runs)
        out["max_attempts"] = sum(x["max_attempts"] for x in runs)
    out.update(
        models=models,
        current_model=next(
            (x["model_id"] for x in runs if x["status"] in {"processing", "retrying"}),
            None,
        ),
        completed_models=sum(x["status"] in RUN_TERMINAL for x in runs),
        total_models=len(models),
    )
    has_result = task["status"] in {"succeeded", "partially_succeeded"} or (
        len(runs) > 1 and task["status"] == "failed" and task.get("result_json")
    )
    counted = next((x for x in runs if x["status"] == "succeeded" and x.get("usage_source")), None)
    out["usage"] = (
        {
            "prompt_tokens": counted["prompt_tokens"],
            "completion_tokens": counted["completion_tokens"],
            "total_tokens": counted["total_tokens"],
            "source": counted["usage_source"],
            "origin": counted["usage_origin"],
            "model": counted["model_id"],
        }
        if counted
        else None
    )
    out["status_url"] = f"/v1/tasks/{task['task_id']}"
    out["result_url"] = (f"/v1/tasks/{task['task_id']}/result"
                         if has_result or task["kind"] == "chat_async" else None)
    if task["kind"] == "asr" and task["status"] == "failed" and any(
        run.get("error") == "asr_no_speech" for run in runs
    ):
        out["error_code"] = "asr_no_speech"
    if task["kind"] != "chat_async" and task["status"] == "failed":
        failed_runs = [run for run in runs if run["status"] == "failed"]
        if failed_runs and all(
            (run.get("error") or "").startswith(GPU_UNAVAILABLE_CODE + ":")
            for run in failed_runs
        ):
            out["error_code"] = GPU_UNAVAILABLE_CODE
    if task["kind"] == "chat_async":
        out["status"] = "queued" if task["status"] == "retrying" else task["status"]
        out["error_code"] = ("task_timeout" if task["status"] == "failed" and any(x.get("error") == "task_timeout" for x in runs)
                             else "model_failure" if task["status"] == "failed"
                             else "task_cancelled" if task["status"] == "cancelled" else None)
    if include_result and has_result:
        out["result"] = json.loads(task["result_json"])
    return out


def enqueue(
    kind,
    model_id=None,
    models=None,
    input_path=None,
    input_data=None,
    response_format="json",
    filename=None,
    client_ip=None,
    idempotency_key=None,
    audio_bytes=0,
    request_fingerprint=None,
    api_key_id=None,
    *,
    private_upload_id=None,
    upload_owner=None,
):
    ordered = list(models or ([model_id] if model_id else []))
    if not ordered or len(ordered) > MAX_MODELS or len(set(ordered)) != len(ordered):
        raise ValueError("Invalid ordered model list")
    task_id = uuid.uuid4().hex
    stamp = now()
    stored_idempotency_key = scoped_idempotency_key(idempotency_key, api_key_id)
    try:
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if idempotency_key:
                existing = db.execute(
                    "SELECT * FROM tasks WHERE idempotency_key=?",
                    (stored_idempotency_key,),
                ).fetchone()
                if not existing:
                    existing = db.execute(
                        "SELECT * FROM tasks WHERE idempotency_key=? AND api_key_id IS ?",
                        (idempotency_key, api_key_id),
                    ).fetchone()
                if existing:
                    existing = dict(existing)
                    if (
                        existing.get("request_fingerprint")
                        and request_fingerprint
                        and existing["request_fingerprint"] != request_fingerprint
                    ):
                        raise IdempotencyConflict()
                    return existing, False
            if (
                db.execute(
                    "SELECT count(*) n FROM tasks WHERE status IN ('queued','retrying','running')"
                ).fetchone()["n"]
                >= QUEUE_LIMIT
            ):
                raise OverflowError("Task queue is full")
            if (
                QUEUE_PER_KEY_LIMIT
                and api_key_id is not None
                and db.execute(
                    "SELECT count(*) n FROM tasks WHERE api_key_id=? AND status IN ('queued','retrying','running')",
                    (api_key_id,),
                ).fetchone()["n"]
                >= QUEUE_PER_KEY_LIMIT
            ):
                raise OverflowError("Per-key task queue limit reached")
            if kind == "decision" and db.execute(
                "SELECT count(*) n FROM tasks WHERE kind='decision' AND status IN ('queued','retrying','running')"
            ).fetchone()["n"] >= DECISION_QUEUE_LIMIT:
                raise OverflowError("Decision task queue is full")
            active_audio = db.execute(
                "SELECT coalesce(sum(audio_bytes),0) n FROM tasks "
                "WHERE status IN ('queued','retrying','running') AND kind='asr'"
            ).fetchone()["n"]
            if active_audio + audio_bytes > QUEUE_MAX_AUDIO_BYTES:
                raise OverflowError("Task queue audio capacity is full")
            active_runs = db.execute(
                "SELECT count(*) n FROM task_runs r JOIN tasks t ON t.task_id=r.task_id "
                "WHERE t.status IN ('queued','retrying','running')"
            ).fetchone()["n"]
            if active_runs + len(ordered) > QUEUE_MAX_MODEL_RUNS:
                raise OverflowError("Task queue model-run capacity is full")
            initial_log = json.dumps(
                [
                    {
                        "at": stamp,
                        "message": f"Request accepted and queued with {len(ordered)} model(s): {', '.join(ordered)}",
                    }
                ],
                ensure_ascii=False,
            )
            usage_id = db.execute(
                "INSERT INTO usage(created_at,model_id,filename,status,response_format,client_ip,audio_bytes,execution_log) VALUES(?,?,?,?,?,?,?,?)",
                (
                    stamp,
                    ordered[0],
                    filename,
                    "queued",
                    response_format,
                    client_ip,
                    audio_bytes,
                    initial_log,
                ),
            ).lastrowid
            db.execute(
                """INSERT INTO tasks(task_id,kind,status,created_at,available_at,updated_at,model_id,input_path,input_json,response_format,filename,client_ip,idempotency_key,request_fingerprint,max_attempts,audio_bytes,usage_id,api_key_id) VALUES(?,?,'queued',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    task_id,
                    kind,
                    stamp,
                    stamp,
                    stamp,
                    ordered[0],
                    input_path,
                    json.dumps(input_data, ensure_ascii=False) if input_data else None,
                    response_format,
                    filename,
                    client_ip,
                    stored_idempotency_key,
                    request_fingerprint,
                    MAX_ATTEMPTS,
                    audio_bytes,
                    usage_id,
                    api_key_id,
                ),
            )
            db.executemany(
                "INSERT INTO task_runs(task_id,usage_id,position,model_id,status,max_attempts,available_at,updated_at) VALUES(?,?,?,?,'pending',?,?,?)",
                [
                    (task_id, usage_id, i, mid, MAX_ATTEMPTS, stamp, stamp)
                    for i, mid in enumerate(ordered)
                ],
            )
            db.execute(
                "INSERT INTO task_events(task_id,usage_id,created_at,event_type,message) VALUES(?,?,?,?,?)",
                (
                    task_id,
                    usage_id,
                    stamp,
                    "queued",
                    f"Request accepted with {len(ordered)} model(s): {', '.join(ordered)}",
                ),
            )
            if private_upload_id and not db.execute(
                "UPDATE uploads SET status='scheduled',updated_at=?,task_id=? "
                "WHERE upload_id=? AND api_key_id IS ? AND status='completed' "
                "AND expires_at>? AND object_key=?",
                (stamp, task_id, private_upload_id, upload_owner, now(), _remote_key(input_path)),
            ).rowcount:
                raise PrivateUploadUnavailable()
    except (OverflowError, IdempotencyConflict, PrivateUploadUnavailable):
        raise
    except Exception:
        if idempotency_key:
            existing = get_by_key(idempotency_key, api_key_id)
            if existing:
                if (
                    existing.get("request_fingerprint")
                    and request_fingerprint
                    and existing["request_fingerprint"] != request_fingerprint
                ):
                    raise IdempotencyConflict()
                return existing, False
        raise
    notify_work()
    return get_task(task_id), True


def serialize_run(run, response_format="verbose_json"):
    result = json.loads(run["result_json"]) if run.get("result_json") else None
    content_type = "application/json"
    if result and "text" in result:
        if response_format == "json":
            result = {"text": result["text"]}
        elif response_format == "text":
            result = result["text"]
            content_type = "text/plain"
        elif response_format in {"srt", "vtt"}:

            def stamp(seconds, decimal):
                milliseconds = round(seconds * 1000)
                hours, milliseconds = divmod(milliseconds, 3600000)
                minutes, milliseconds = divmod(milliseconds, 60000)
                seconds, milliseconds = divmod(milliseconds, 1000)
                return f"{hours:02}:{minutes:02}:{seconds:02}{decimal}{milliseconds:03}"

            blocks = []
            for index, segment in enumerate(result.get("segments", []), 1):
                blocks.append(
                    ("" if response_format == "vtt" else f"{index}\n")
                    + f"{stamp(segment['start'],'.' if response_format=='vtt' else ',')} --> {stamp(segment['end'],'.' if response_format=='vtt' else ',')}\n{segment['text']}"
                )
            result = (
                ("WEBVTT\n\n" if response_format == "vtt" else "")
                + "\n\n".join(blocks)
                + "\n"
            )
            content_type = (
                "text/vtt" if response_format == "vtt" else "application/x-subrip"
            )
    return {
        "position": run["position"] + 1,
        "model": run["model_id"],
        "status": run["status"],
        "attempts": run["attempts"],
        "started_at": run["started_at"],
        "finished_at": run["finished_at"],
        "duration_seconds": run.get("duration_seconds"),
        "processing_seconds": run.get("processing_seconds"),
        "content_type": content_type,
        "result": result,
        "error": run.get("error"),
        "device_id": run.get("device_id"),
        "device_type": run.get("device_type"),
        "device_reason": run.get("device_reason"),
    }


class TaskManager:
    def __init__(self):
        self.stop_event = threading.Event()
        self.threads = []
        self.instance = uuid.uuid4().hex[:12]
        _draining.clear()  # a fresh manager is a fresh lifecycle
        self._gpu_started = set()
        self._split_started = False

    def _update_owned_run(self, run, values, arguments):
        with closing(connect()) as db, db:
            return db.execute(
                f"UPDATE task_runs SET {values} WHERE id=? AND status='processing' AND worker_id=?",
                (*arguments, run["id"], run["worker_id"]),
            ).rowcount

    def _expire_chat_tasks(self):
        """Purge private chat results and idempotency keys past retention."""
        expiry = (datetime.now(timezone.utc) - timedelta(hours=RESULT_TTL_HOURS)).isoformat()
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                """UPDATE task_runs SET result_json=NULL WHERE task_id IN
                   (SELECT task_id FROM tasks WHERE kind='chat_async'
                    AND status IN ('succeeded','failed','cancelled') AND finished_at<?)""",
                (expiry,),
            )
            db.execute(
                """DELETE FROM tasks WHERE kind='chat_async'
                   AND status IN ('succeeded','failed','cancelled') AND finished_at<?""",
                (expiry,),
            )

    def start(self):
        _draining.clear()
        TASK_DIR.mkdir(parents=True, exist_ok=True)
        self._recover()
        for i in range(WORKERS):
            thread = threading.Thread(
                target=self._loop, args=(f"{self.instance}-cpu-{i}", None), daemon=True
            )
            thread.start()
            self.threads.append(thread)
        for i in range(REMOTE_WORKERS):
            thread = threading.Thread(
                target=self._loop, args=(f"{self.instance}-remote-{i}", None, True), daemon=True
            )
            thread.start()
            self.threads.append(thread)
        self._ensure_gpu_workers()
        for name, target in (("maintenance", self._maintenance_loop), ("gpu-supervisor", self._gpu_supervisor_loop)):
            thread = threading.Thread(target=target, name=f"{self.instance}-{name}", daemon=True)
            thread.start()
            self.threads.append(thread)

    def _idle(self):
        """Sleep until new work is announced, the poll interval passes, or the service stops."""
        if self.stop_event.is_set():
            return
        with _work_signal:
            _work_signal.wait(POLL_SECONDS)

    def _spawn(self, name, *args):
        thread = threading.Thread(target=self._loop, args=(f"{self.instance}-{name}", *args), daemon=True)
        thread.start()
        self.threads.append(thread)

    def _ensure_gpu_workers(self):
        """Start workers for every GPU seen so far; safe to call repeatedly (GPU appears late/returns)."""
        devices = gpu_runtime.discover_gpus()
        for device in devices:
            if device["uuid"] in self._gpu_started:
                continue
            self._gpu_started.add(device["uuid"])
            for slot in range(8):
                self._spawn(f"gpu-{device['uuid'][-8:]}-{slot}", device)
        if len(devices) > 1 and not self._split_started:
            self._split_started = True
            self._spawn("gpu-split", None, False, True)

    def _gpu_supervisor_loop(self):
        while not self.stop_event.wait(GPU_SUPERVISOR_SECONDS):
            try:
                self._ensure_gpu_workers()
            except Exception:
                logger.exception("GPU supervisor could not refresh the device list")

    def _maintenance_loop(self):
        """Stale-run recovery and expiry run on a dedicated thread, never behind a long job."""
        next_expiry = 0.0
        while not self.stop_event.wait(MAINTENANCE_SECONDS):
            try:
                self._reap_stale()
            except Exception:
                logger.exception("Unable to recover stale inference workers")
            if time.monotonic() >= next_expiry:
                next_expiry = time.monotonic() + 3600
                try:
                    self._expire_chat_tasks()
                except Exception:
                    logger.exception("Unable to expire completed chat tasks")

    def stop(self):
        # Drain first: no new claims, running tasks get DRAIN_SECONDS to finish cleanly.
        _draining.set()
        deadline = time.monotonic() + DRAIN_SECONDS
        while time.monotonic() < deadline:
            running = row("SELECT count(*) AS n FROM tasks WHERE status='running'")
            if not running or not running["n"]:
                break
            time.sleep(0.25)
        self.stop_event.set()
        notify_work()
        for thread in self.threads:
            thread.join(timeout=5)

    def _recover(self):
        # Startup occurs before this process starts workers, so every processing lease belongs to a dead process.
        recover_interrupted_chat_completions()
        self._expire_chat_tasks()
        for run in rows(
            """SELECT r.id,r.task_id,r.attempts,r.max_attempts,r.requeues,t.cancel_requested
               FROM task_runs r JOIN tasks t ON t.task_id=r.task_id WHERE r.status='processing'"""
        ):
            if run["cancel_requested"]:
                execute(
                    "UPDATE task_runs SET status='cancelled',finished_at=?,updated_at=?,worker_id=NULL,heartbeat_at=NULL,error='Cancelled during worker restart' WHERE id=?",
                    (now(), now(), run["id"]),
                )
                execute(
                    "UPDATE task_runs SET status='skipped',finished_at=?,updated_at=?,error='Skipped after cancellation' WHERE task_id=? AND status IN ('pending','retrying')",
                    (now(), now(), run["task_id"]),
                )
                continue
            free = run["requeues"] < MAX_INTERRUPTIONS
            if free or run["attempts"] < run["max_attempts"]:
                # A restart is not the task's fault: give the attempt back (bounded by MAX_INTERRUPTIONS).
                execute(
                    "UPDATE task_runs SET status='retrying',worker_id=NULL,available_at=?,updated_at=?,"
                    "attempts=CASE WHEN ? THEN max(attempts-1,0) ELSE attempts END,requeues=requeues+?,"
                    "error='Worker interrupted; run recovered' WHERE id=?",
                    (now(), now(), int(free), int(free), run["id"]),
                )
                execute(
                    "UPDATE tasks SET status='retrying',worker_id=NULL,available_at=?,updated_at=? WHERE task_id=?",
                    (now(), now(), run["task_id"]),
                )
                log_run(
                    run["id"],
                    "Worker interrupted; model run recovered",
                    "warning",
                    "recovered",
                )
            else:
                execute(
                    "UPDATE task_runs SET status='failed',finished_at=?,updated_at=?,worker_id=NULL,heartbeat_at=NULL,error='Worker interrupted on final attempt' WHERE id=?",
                    (now(), now(), run["id"]),
                )
                log_run(
                    run["id"],
                    "Worker interrupted on final attempt; run marked failed",
                    "error",
                    "failed",
                )
        # Repair crashes between committing a run and advancing/finalizing its parent.
        for task in rows("SELECT task_id FROM tasks WHERE status='running'"):
            runs = get_runs(task["task_id"])
            succeeded = next((run for run in runs if run["status"] == "succeeded"), None)
            if succeeded is not None:
                self._skip_remaining(task["task_id"], succeeded["position"])
                self._finish_parent(task["task_id"])
                continue
            if any(run["status"] == "failed" and run["error"] == "asr_no_speech" for run in runs):
                self._finish_parent(task["task_id"])
                continue
            if any(x["status"] in {"pending", "retrying"} for x in runs):
                execute(
                    "UPDATE tasks SET status='queued',worker_id=NULL,heartbeat_at=NULL,available_at=?,updated_at=? WHERE task_id=?",
                    (now(), now(), task["task_id"]),
                )
            elif runs and all(x["status"] in RUN_TERMINAL for x in runs):
                self._finish_parent(task["task_id"])
        expiry = (
            datetime.now(timezone.utc) - timedelta(hours=RESULT_TTL_HOURS)
        ).isoformat()
        for old in rows(
            "SELECT input_path FROM tasks WHERE status IN ('succeeded','partially_succeeded','failed','cancelled') AND finished_at<? AND input_path IS NOT NULL",
            (expiry,),
        ):
            _delete_input(old["input_path"])
        execute(
            "DELETE FROM tasks WHERE status IN ('succeeded','partially_succeeded','failed','cancelled') AND finished_at<?",
            (expiry,),
        )
        # A browser can disappear mid-upload. Abort unfinished multipart
        # sessions and delete completed-but-never-scheduled objects so private
        # object storage cannot grow without bound.
        for upload in rows(
            "SELECT upload_id,status,object_key,backend_upload_id FROM uploads WHERE status IN ('uploading','completed') AND expires_at<=?",
            (now(),),
        ):
            try:
                if upload["status"] == "uploading" and upload["backend_upload_id"]:
                    object_storage.abort_multipart(upload["object_key"], upload["backend_upload_id"])
                elif upload["status"] == "completed":
                    object_storage.delete(upload["object_key"])
            except Exception:
                # Retry cleanup during the next service restart; the DB record
                # remains actionable rather than incorrectly claiming deletion.
                continue
            execute("UPDATE uploads SET status='expired',updated_at=? WHERE upload_id=?", (now(), upload["upload_id"]))
        referenced = {
            str(Path(x["input_path"]))
            for x in rows("SELECT input_path FROM tasks WHERE input_path IS NOT NULL")
        }
        orphan_cutoff = time.time() - STALE_SECONDS
        TASK_DIR.mkdir(parents=True, exist_ok=True)
        for candidate in TASK_DIR.iterdir():
            try:
                if (
                    candidate.is_file()
                    and str(candidate) not in referenced
                    and candidate.stat().st_mtime < orphan_cutoff
                ):
                    candidate.unlink(missing_ok=True)
            except OSError:
                pass

    def _reap_stale(self):
        cutoff = (datetime.now(timezone.utc) - timedelta(seconds=STALE_SECONDS)).isoformat()
        recovered = []
        exhausted = []
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            stale = db.execute(
                """SELECT r.id,r.task_id,r.attempts,r.max_attempts,r.requeues,t.cancel_requested
                   FROM task_runs r JOIN tasks t ON t.task_id=r.task_id
                   WHERE r.status='processing' AND coalesce(r.heartbeat_at,r.attempt_started_at,r.started_at)<?""",
                (cutoff,),
            ).fetchall()
            for run in stale:
                stamp = now()
                if run["cancel_requested"]:
                    changed = db.execute(
                        """UPDATE task_runs SET status='cancelled',worker_id=NULL,heartbeat_at=NULL,
                           finished_at=?,updated_at=?,error='Cancelled after worker heartbeat expired'
                           WHERE id=? AND status='processing'""",
                        (stamp, stamp, run["id"]),
                    ).rowcount
                    if changed:
                        db.execute(
                            "UPDATE task_runs SET status='skipped',finished_at=?,updated_at=?,error='Skipped after cancellation' WHERE task_id=? AND status IN ('pending','retrying')",
                            (stamp, stamp, run["task_id"]),
                        )
                        exhausted.append((run["id"], run["task_id"], True))
                    continue
                free = run["requeues"] < MAX_INTERRUPTIONS
                if free or run["attempts"] < run["max_attempts"]:
                    changed = db.execute(
                        """UPDATE task_runs SET status='retrying',worker_id=NULL,heartbeat_at=NULL,
                           available_at=?,updated_at=?,error='Worker heartbeat expired; run recovered',
                           attempts=CASE WHEN ? THEN max(attempts-1,0) ELSE attempts END,requeues=requeues+?
                           WHERE id=? AND status='processing'""",
                        (stamp, stamp, int(free), int(free), run["id"]),
                    ).rowcount
                    if changed:
                        db.execute(
                            """UPDATE tasks SET status='retrying',worker_id=NULL,heartbeat_at=NULL,
                               available_at=?,updated_at=? WHERE task_id=? AND status='running'""",
                            (stamp, stamp, run["task_id"]),
                        )
                        recovered.append(run["id"])
                else:
                    changed = db.execute(
                        """UPDATE task_runs SET status='failed',worker_id=NULL,heartbeat_at=NULL,
                           finished_at=?,updated_at=?,error='Worker heartbeat expired on final attempt'
                           WHERE id=? AND status='processing'""",
                        (stamp, stamp, run["id"]),
                    ).rowcount
                    if changed:
                        exhausted.append((run["id"], run["task_id"], False))
        for run_id in recovered:
            log_run(run_id, "Worker heartbeat expired; model run recovered", "warning", "recovered")
        for run_id, task_id, cancelled in exhausted:
            if cancelled:
                log_run(run_id, "Cancelled after worker heartbeat expired", "warning", "cancelled")
            else:
                log_run(run_id, "Worker heartbeat expired on final attempt", "error", "failed")
            self._finish_parent(task_id)

    def _claim(self, worker, gpu_id=None, remote_only=False, gpu_group=None, gpu_group_model_id=None):
        if gpu_id and not gpu_group:
            waiting_group = self._next_gpu_group(min_age_seconds=30)
            if waiting_group and gpu_id in {device["uuid"] for device in waiting_group[0]}:
                return None
        if _draining.is_set() or not _has_ready_work():
            return None
        stamp = now()
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            # Select a task only when its *next* model run is ready. Selecting
            # the oldest parent task first used to let a retry backoff block all
            # newer ready work and left CPU capacity idle.
            candidates = db.execute(
                """SELECT t.*, r.id AS next_run_id, r.model_id AS next_model_id
                   FROM tasks t JOIN task_runs r ON r.task_id=t.task_id
                   WHERE t.status IN ('queued','retrying') AND t.available_at<=?
                   AND r.status IN ('pending','retrying') AND r.available_at<=?
                   AND r.position=(SELECT min(first_run.position) FROM task_runs first_run
                                     WHERE first_run.task_id=t.task_id
                                     AND first_run.status IN ('pending','retrying'))
                   ORDER BY t.created_at, t.rowid""",
                (stamp, stamp),
            ).fetchall()
            for candidate in candidates:
                kind = candidate["kind"]
                model_id = candidate["next_model_id"]
                device_reason = None
                # Diarization runs the local Sherpa bundle on CPU. Passing its own
                # kind through the 9Router lookup would ask the question "is this
                # model configured remotely?", which has no meaning here.
                route_kind = (
                    "asr"
                    if kind == "asr"
                    else "llm"
                    if kind in {"chat", "chat_async", "text"}
                    else None
                    if kind == "diarize"
                    else kind
                )
                local_silero = (
                    kind == "asr"
                    and supports_silero(model_id)
                    and (model_id == TINYASR_EN_FA_ID
                         or json.loads(candidate["input_json"] or "{}").get("segmenter") == "silero_vad")
                )
                # Sherpa spans are CPU-only; faster-whisper spans use the normal device choice.
                cpu_silero = local_silero and silero_cpu_only(model_id)
                remote = (
                    route_kind in {"asr", "llm"}
                    and not local_silero
                    and uses_ninerouter(route_kind, model_id)
                )
                if remote_only != remote:
                    continue
                if not gpu_id and not remote:
                    category = ("chat", "chat_async", "text") if kind in {"chat", "chat_async", "text"} else (kind,)
                    limit = LLM_MAX_CONCURRENT if kind in {"chat", "chat_async", "text"} else DECISION_MAX_CONCURRENT if kind == "decision" else None
                    if limit is not None:
                        placeholders = ",".join("?" for _ in category)
                        active = db.execute(
                            f"SELECT count(*) FROM task_runs r JOIN tasks t ON t.task_id=r.task_id "
                            f"WHERE r.status='processing' AND r.device_type='cpu' AND t.kind IN ({placeholders})",
                            category,
                        ).fetchone()[0]
                        if active >= limit:
                            continue
                if gpu_id:
                    if cpu_silero:
                        continue
                    if gpu_group_model_id and model_id != gpu_group_model_id:
                        continue
                    selected_group = gpu_runtime.split_devices(kind, model_id)
                    needs_group = bool(selected_group)
                    if not gpu_runtime.gpu_eligible(kind, model_id) or needs_group != bool(gpu_group):
                        continue
                    if gpu_group and {device["uuid"] for device in selected_group} != {device["uuid"] for device in gpu_group}:
                        continue
                    if not gpu_group and not gpu_runtime.device_has_room(gpu_id, kind, model_id):
                        # Leave the task for a GPU with enough free VRAM (or CPU fallback).
                        continue
                elif cpu_silero:
                    device_reason = "silero_vad_cpu"
                elif not remote:
                    settings = gpu_runtime.get_settings()
                    if gpu_runtime.cuda_model_family(kind, model_id) and not gpu_runtime.model_gpu_artifacts_ready(model_id):
                        device_reason = "gpu_artifacts_missing"
                    if settings["mode"] == "gpu" and gpu_runtime.cuda_model_family(kind, model_id):
                        if gpu_runtime.gpu_eligible(kind, model_id):
                            continue
                        # No compatible GPU right now (driver hiccup, GPU disabled, all quarantined):
                        # keep the task queued and fail it only after the configured wait.
                        if _age_seconds(candidate["created_at"]) < GPU_UNAVAILABLE_TTL_SECONDS:
                            continue
                        device_reason = GPU_UNAVAILABLE_CODE
                    if settings["mode"] == "auto" and gpu_runtime.gpu_eligible(kind, model_id):
                        if _age_seconds(candidate["created_at"]) < settings["cpu_fallback_seconds"]:
                            continue
                        device_reason = "gpu_wait_timeout"
                task_id = candidate["task_id"]
                run = db.execute("SELECT * FROM task_runs WHERE id=?", (candidate["next_run_id"],)).fetchone()
                if not run:
                    continue
                device_type = (
                    "cuda_split" if gpu_group else "cuda" if gpu_id else
                    "remote" if remote_only else "cpu"
                )
                if device_reason == GPU_UNAVAILABLE_CODE:
                    device_type = None
                lease = f"{worker}:{uuid.uuid4().hex}"
                if not db.execute(
                    "UPDATE task_runs SET status='processing',worker_id=?,device_id=?,device_type=?,device_reason=?,started_at=coalesce(started_at,?),attempt_started_at=?,heartbeat_at=?,updated_at=?,attempts=attempts+1 WHERE id=? AND status IN ('pending','retrying')",
                    (lease, gpu_id, device_type, device_reason, stamp, stamp, stamp, stamp, run["id"]),
                ).rowcount:
                    continue
                db.execute(
                    "UPDATE tasks SET status='running',worker_id=?,started_at=coalesce(started_at,?),heartbeat_at=?,updated_at=?,attempts=attempts+1 WHERE task_id=?",
                    (lease, stamp, stamp, stamp, task_id),
                )
                claimed = dict(db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone())
                claimed["run"] = dict(db.execute("SELECT * FROM task_runs WHERE id=?", (run["id"],)).fetchone())
                if claimed.get("usage_id"):
                    db.execute("UPDATE usage SET status='processing' WHERE id=?", (claimed["usage_id"],))
                return claimed
            return None

    def _next_gpu_group(self, min_age_seconds=0):
        ready = rows(
            """SELECT t.kind, t.created_at, r.model_id FROM tasks t JOIN task_runs r ON r.task_id=t.task_id
               WHERE t.status IN ('queued','retrying') AND t.available_at<=?
               AND r.status IN ('pending','retrying') AND r.available_at<=?
               AND r.position=(SELECT min(first_run.position) FROM task_runs first_run
                               WHERE first_run.task_id=t.task_id AND first_run.status IN ('pending','retrying'))
               ORDER BY t.created_at, t.rowid""",
            (now(), now()),
        )
        for run in ready:
            if min_age_seconds:
                try:
                    age = (datetime.now(timezone.utc) - datetime.fromisoformat(run["created_at"])).total_seconds()
                except (TypeError, ValueError):
                    age = 0
                if age < min_age_seconds:
                    continue
            if gpu_runtime.gpu_eligible(run["kind"], run["model_id"]):
                group = gpu_runtime.split_devices(run["kind"], run["model_id"])
                if group:
                    return group, run["model_id"]
        return None

    def _loop(self, worker, gpu_device=None, remote_worker=False, gpu_group=None):
        while not self.stop_event.is_set():
            # Do not start a new job merely because a numerical slot is free:
            # preserve CPU/RAM headroom for the OS and already-running jobs.
            if gpu_device:
                task = None
                try:
                    with gpu_runtime.reserve(gpu_device, timeout=0):
                        task = self._claim(worker, gpu_device["uuid"])
                        if task:
                            self._run(task, object())
                            run = row("SELECT status FROM task_runs WHERE id=?", (task["run"]["id"],))
                            if run and run["status"] == "succeeded":
                                gpu_runtime.record_success(gpu_device["uuid"])
                except TimeoutError:
                    pass
                except Exception:
                    logger.exception("GPU worker failed on %s", gpu_device["uuid"])
                    gpu_runtime.record_error(gpu_device["uuid"], "GPU worker failure")
                if not task:
                    self._idle()
                continue
            if gpu_group:
                task = None
                selected = None
                try:
                    group_candidate = self._next_gpu_group()
                    if not group_candidate:
                        self._idle()
                        continue
                    selected, model_id = group_candidate
                    group_id = ",".join(device["uuid"] for device in selected)
                    with gpu_runtime.reserve_group(selected, timeout=0, required_bytes=gpu_runtime.model_memory_estimate(model_id)):
                        task = self._claim(worker, group_id, gpu_group=selected, gpu_group_model_id=model_id)
                        if task:
                            self._run(task, object())
                            run = row("SELECT status FROM task_runs WHERE id=?", (task["run"]["id"],))
                            if run and run["status"] == "succeeded":
                                gpu_runtime.record_success(group_id)
                except TimeoutError:
                    pass
                except Exception:
                    logger.exception("Multi-GPU worker failed")
                    if selected:
                        gpu_runtime.record_error(group_id, "Multi-GPU worker failure")
                if not task:
                    self._idle()
                continue
            if remote_worker:
                try:
                    task = self._claim(worker, remote_only=True)
                except Exception:
                    logger.exception("Unable to claim the next remote inference task")
                    task = None
                if task:
                    self._run(task, object())
                else:
                    self._idle()
                continue
            try:
                if not admission_allowed(queue_depth() > 0):
                    self._idle()
                    continue
                slot = inference_slot(timeout=0)
                slot.__enter__()
            except InferenceCapacityError:
                self._idle()
                continue
            except Exception:
                logger.exception("Unable to check CPU inference admission")
                self._idle()
                continue
            try:
                task = self._claim(worker)
            except Exception:
                logger.exception("Unable to claim the next queued task")
                task = None
            if not task:
                slot.__exit__(None, None, None)
                self._idle()
                continue
            try:
                self._run(task, slot)
            except Exception:
                logger.exception("CPU inference worker could not persist the task outcome")
            finally:
                slot.__exit__(None, None, None)

    def _finish_parent(self, task_id):
        task = get_task(task_id)
        if not task or task["status"] in TERMINAL:
            return
        runs = get_runs(task_id)
        silence = next((run for run in runs if run["error"] == "asr_no_speech"
                        and run["status"] == "failed"), None)
        if silence:
            self._skip_remaining(task_id, silence["position"], reason="asr_no_speech")
            runs = get_runs(task_id)
        if any(x["status"] not in RUN_TERMINAL for x in runs):
            execute(
                "UPDATE tasks SET status='queued',available_at=?,updated_at=?,worker_id=NULL,heartbeat_at=NULL WHERE task_id=? AND status='running' AND cancel_requested=0",
                (now(), now(), task_id),
            )
            return
        succeeded = sum(x["status"] == "succeeded" for x in runs)
        status = (
            "cancelled"
            if task.get("cancel_requested")
            else "succeeded" if succeeded else "failed"
        )
        results = [serialize_run(x, task["response_format"]) for x in runs]
        result = (
            results[0]["result"]
            if len(results) == 1 and status == "succeeded"
            else {"task_id": task_id, "status": status, "results": results}
        )
        content_type = (
            results[0]["content_type"]
            if len(results) == 1 and status == "succeeded"
            else "application/json"
        )
        total = sum(x.get("processing_seconds") or 0 for x in runs)
        counted = next((x for x in runs if x["status"] == "succeeded" and x.get("usage_source")), None)
        duration = next(
            (
                x.get("duration_seconds")
                for x in runs
                if x.get("duration_seconds") is not None
            ),
            None,
        )
        errors = [
            f"{x['model_id']}: {x['error']}"
            for x in runs
            if x["status"] == "failed" and x.get("error")
        ]
        stamp = now()
        error_text = "\n".join(errors)[:4000] if status == "failed" else None
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT cancel_requested FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if not current:
                return
            if current["cancel_requested"]:
                status, result, content_type, error_text = "cancelled", None, "application/json", None
            usage_status = "success" if status == "succeeded" else "failed"
            changed = db.execute(
                "UPDATE tasks SET status=?,finished_at=?,updated_at=?,result_json=?,duration_seconds=?,processing_seconds=?,error=?,worker_id=NULL,heartbeat_at=NULL WHERE task_id=? AND status NOT IN ('succeeded','partially_succeeded','failed','cancelled')",
                (
                    status,
                    stamp,
                    stamp,
                    json.dumps(result, ensure_ascii=False),
                    duration,
                    total,
                    error_text,
                    task_id,
                ),
            )
            if not changed.rowcount:
                return
            # Keep the final payload on the history row as well as on the task.
            # The dashboard reads history independently, so omitting this made a
            # successful processing result impossible to open from that screen.
            db.execute(
                """UPDATE usage SET status=?,finished_at=?,duration_seconds=?,
                   processing_seconds=?,error=?,result_json=?,content_type=?,
                   prompt_tokens=?,completion_tokens=?,total_tokens=?,usage_origin=?,usage_source=? WHERE id=?""",
                (
                    usage_status,
                    stamp,
                    duration,
                    total,
                    error_text,
                    None if task["kind"] == "chat_async" else json.dumps(result, ensure_ascii=False),
                    content_type,
                    counted and counted["prompt_tokens"],
                    counted and counted["completion_tokens"],
                    counted and counted["total_tokens"],
                    counted and counted["usage_origin"],
                    counted and counted["usage_source"],
                    task.get("usage_id"),
                ),
            )
        log_task(
            task_id,
            f"Task finished with status {status}",
            "info" if status == "succeeded" else "error",
            "finished",
        )
        if status != "succeeded":
            record_failure(
                phase="processing",
                reason={"cancelled": "task_cancelled"}.get(status, "task_failed"),
                detail=error_text or f"Task finished with status {status}",
                task_id=task_id,
                usage_id=task.get("usage_id"),
                client_ip=task.get("client_ip"),
                dedupe_key=f"task:{task_id}:{status}",
            )

    def _skip_remaining(self, task_id, position, *, reason="failover_not_needed"):
        stamp = now()
        skipped = rows(
            "SELECT id FROM task_runs WHERE task_id=? AND position>? "
            "AND status IN ('pending','retrying')",
            (task_id, position),
        )
        execute(
            "UPDATE task_runs SET status='skipped',finished_at=?,updated_at=?,"
            "error=?,worker_id=NULL,heartbeat_at=NULL "
            "WHERE task_id=? AND position>? AND status IN ('pending','retrying')",
            (stamp, stamp, reason, task_id, position),
        )
        for run in skipped:
            log_run(
                run["id"],
                f"Skipped remaining model: {reason}",
                event_type="skipped",
            )

    def _run(self, task, admitted_slot=None):
        run = task["run"]
        started = time.monotonic()
        task_id = task["task_id"]
        log_run(
            run["id"],
            f"Started attempt {run['attempts']} of {run['max_attempts']}",
            event_type="started",
        )
        stop = threading.Event()

        def heartbeat():
            while not stop.wait(10):
                # A transient SQLite error must never end the heartbeat: a silent thread would let a
                # healthy run be reaped as stale and executed a second time.
                try:
                    stamp = now()
                    with closing(connect()) as db, db:
                        db.execute(
                            "UPDATE task_runs SET heartbeat_at=?,updated_at=? WHERE id=? AND status='processing' AND worker_id=?",
                            (stamp, stamp, run["id"], run["worker_id"]),
                        )
                        db.execute(
                            "UPDATE tasks SET heartbeat_at=?,updated_at=? WHERE task_id=? AND status='running' AND worker_id=?",
                            (stamp, stamp, task_id, run["worker_id"]),
                        )
                except Exception:
                    logger.warning("Heartbeat write failed for run %s; will retry", run["id"], exc_info=True)

        thread = threading.Thread(target=heartbeat, daemon=True)
        thread.start()
        args = {}
        try:
            args = json.loads(task["input_json"] or "{}")
            duration = None
            duration_vad = None
            if task["cancel_requested"]:
                raise CancelledError()
            if run.get("device_reason") == GPU_UNAVAILABLE_CODE:
                raise GPUUnavailableError(GPU_UNAVAILABLE_DETAIL)
            provider = None if task["kind"] == "asr" else resolve_settings()
            if task["kind"] == "asr":
                with (nullcontext() if admitted_slot else inference_slot()):
                    local_input, temporary_input = _materialize_input(task)
                    try:
                        stream_mode = args.get("stream_mode")
                        if args.get("stream_pipeline") and not supports_silero(run["model_id"]):
                            raise AsrModelUnavailableError("Install the selected local Silero model")
                        remote_asr = (
                            not args.get("stream_pipeline")
                            and run["model_id"] != TINYASR_EN_FA_ID
                            and not (args.get("segmenter") == "silero_vad" and supports_silero(run["model_id"]))
                            and uses_ninerouter("asr", run["model_id"])
                        )

                        def report_asr_event(message):
                            if (get_task(task_id) or {}).get("cancel_requested"):
                                raise CancelledError()
                            log_run(run["id"], message)

                        def decode_audio(audio_path):
                            if remote_asr:
                                return NineRouterClient(resolve_settings()).transcribe(
                                    run["model_id"], audio_path, args.get("prompt")
                                )
                            decoded_text, decoded_segments, decoded_duration, decoded_vad = transcribe(
                                audio_path,
                                run["model_id"],
                                args.get("beam_size", 2),
                                args.get("vad_filter", True),
                                args.get("prompt"),
                                report_asr_event,
                                **(
                                    {"segmenter": args["segmenter"],
                                     "silero_threshold": args.get("silero_threshold")}
                                    if args.get("segmenter") else {}
                                ),
                            )
                            return {
                                "text": decoded_text,
                                "language": "fa",
                                "duration": decoded_duration,
                                "duration_after_vad": decoded_vad,
                                "model": run["model_id"],
                                "segments": decoded_segments,
                            }
                        if stream_mode:
                            result = transcribe_channels(
                                local_input, decode_audio, mode=stream_mode,
                                model=run["model_id"], pipeline=args["stream_pipeline"],
                            )
                        else:
                            if remote_asr:
                                log_run(run["id"], "Submitting audio to 9Router")
                            try:
                                result = decode_audio(Path(local_input))
                            except NineRouterEmptyTranscriptionError:
                                result = {
                                    "text": "",
                                    "language": "fa",
                                    "duration": None,
                                    "duration_after_vad": None,
                                    "model": run["model_id"],
                                    "segments": [],
                                }
                            from .speech_segmentation import normalize_transcription

                            # VAD-segmented results already carry real span timestamps.
                            already_segmented = any(
                                isinstance(row, dict) and row.get("timestamp_source") == "silero_vad"
                                for row in result.get("segments") or []
                            )
                            if not already_segmented:
                                result = normalize_transcription(
                                    local_input,
                                    result,
                                    decode_audio,
                                    ensure_timestamps=bool(args.get("ensure_timestamps", False)),
                                    diarize=bool(args.get("diarize", False)),
                                    min_seconds=float(args.get("turn_min_seconds", 0.3)),
                                    padding_seconds=float(args.get("turn_padding_seconds", 0.2)),
                                )
                    finally:
                        if temporary_input:
                            Path(local_input).unlink(missing_ok=True)
                duration = result.get("duration")
                duration_vad = result.get("duration_after_vad")
            elif task["kind"] == "text":
                with (nullcontext() if admitted_slot else inference_slot()):
                    if uses_ninerouter("llm", run["model_id"]):
                        messages, options = process_messages(args.get("text"), args["operation"], args["style"], args.get("segments"), args.get("prompt"), args.get("max_tokens"))
                        completion = NineRouterClient(provider).chat(run["model_id"], messages, options)
                        content = completion["choices"][0].get("message", {}).get("content", "")
                        result = {"model": completion.get("model") or run["model_id"], "operation": args["operation"], **process_response(content, args["operation"], args["style"], args.get("segments")), "finish_reason": completion["choices"][0].get("finish_reason"), "usage": completion.get("usage")}
                    else:
                        result = {"model": run["model_id"], "operation": args["operation"], **process_text(run["model_id"], args.get("text"), args["operation"], args["style"], args.get("segments"), args.get("prompt"))}
                duration = duration_vad = None
            elif task["kind"] == "diarize":
                with (nullcontext() if admitted_slot else inference_slot()):
                    local_input, temporary_input = _materialize_input(task)
                    last_report = [0.0]

                    def report_progress(value):
                        # The app polls this task every few seconds; writing on
                        # every chunk would be noise, so throttle the updates.
                        moment = time.monotonic()
                        if value < 1.0 and moment - last_report[0] < 2.0:
                            return
                        last_report[0] = moment
                        try:
                            with closing(connect()) as db, db:
                                db.execute(
                                    "UPDATE tasks SET progress=?,updated_at=? "
                                    "WHERE task_id=? AND status='running' AND worker_id=?",
                                    (round(float(value), 4), now(), task_id, run["worker_id"]),
                                )
                        except Exception:
                            logger.warning("Progress write failed for task %s", task_id, exc_info=True)

                    try:
                        result = _diarize_result(local_input, args, on_progress=report_progress)
                        duration = result.get("duration")
                    finally:
                        if temporary_input:
                            Path(local_input).unlink(missing_ok=True)
                duration_vad = None
            elif task["kind"] == "decision":
                with (nullcontext() if admitted_slot else inference_slot()):
                    from .decision_processing import decide
                    result = decide(run["model_id"], args["state"], args["questions"], args.get("confidence_threshold") or .72)
                duration = duration_vad = None
            elif task["kind"] == "chat":
                # Chat requests are executed by this durable worker too, so
                # they share the exact same persisted FIFO ordering as ASR and
                # text tasks.  Streaming is rendered only after this completed
                # result is stored; native generation never runs in an HTTP
                # request thread.
                with (nullcontext() if admitted_slot else inference_slot()):
                    result = NineRouterClient(provider).chat(run["model_id"], args["messages"], args["options"]) if uses_ninerouter("llm", run["model_id"]) else chat_completion(run["model_id"], args["messages"], **args["options"])
                duration = duration_vad = None
            elif task["kind"] == "chat_async":
                if uses_ninerouter("llm", run["model_id"]):
                    result = NineRouterClient(provider).chat(run["model_id"], args["messages"], args["options"])
                    result.setdefault("id", "chatcmpl-" + uuid.uuid4().hex)
                    result.setdefault("object", "chat.completion")
                    result.setdefault("created", int(time.time()))
                    result["model"] = run["model_id"]
                    duration = duration_vad = None
                else:
                    payload = json.dumps({"model": run["model_id"], "messages": args["messages"],
                                          "options": args["options"]}, ensure_ascii=False)
                    child_env = os.environ.copy()
                    gpu_indices = gpu_runtime.current_device_indices()
                    if gpu_indices:
                        child_env["CUDA_VISIBLE_DEVICES"] = ",".join(map(str, gpu_indices))
                        child_env["ASR_ASSIGNED_GPU_INDICES"] = ",".join(str(index) for index in range(len(gpu_indices)))
                        child_env["ASR_ASSIGNED_GPU_INDEX"] = "0"
                        if gpu_runtime.current_is_split():
                            child_env["ASR_ASSIGNED_GPU_SPLIT"] = "1"
                    with subprocess.Popen(
                        [sys.executable, "-m", "asr_service.services.chat_task_runner"],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        text=True, env=child_env,
                    ) as child:
                        try:
                            deadline = time.monotonic() + CHAT_TASK_TIMEOUT_SECONDS
                            sent = False
                            while True:
                                if (get_task(task_id) or {}).get("cancel_requested"):
                                    raise CancelledError()
                                try:
                                    output, child_errors = child.communicate(
                                        payload if not sent else None,
                                        timeout=min(2, max(0.01, deadline - time.monotonic())),
                                    )
                                    break
                                except subprocess.TimeoutExpired:
                                    sent = True
                                    if time.monotonic() >= deadline:
                                        raise ChatTaskTimeout() from None
                        except (ChatTaskTimeout, CancelledError):
                            child.kill()
                            child.communicate()
                            raise
                        if child.returncode:
                            detail = (child_errors or "").strip()[-600:]
                            logger.warning("Chat subprocess for %s exited with %s: %s", run["model_id"], child.returncode, detail)
                            failure = ChatTaskModelFailure()
                            if gpu_runtime.is_resource_failure(detail):
                                gpu_runtime.note_model_oom(run["model_id"], detail)
                            failure.capacity = bool(
                                gpu_runtime.is_resource_failure(detail) or gpu_runtime.is_device_failure(detail)
                            )
                            raise failure
                    try:
                        result = json.loads(output)
                        if not isinstance(result, dict) or not isinstance(result.get("choices"), list):
                            raise ValueError("Invalid chat completion")
                    except (ValueError, TypeError):
                        raise ChatTaskModelFailure() from None
                    result.setdefault("id", "chatcmpl-" + uuid.uuid4().hex)
                    result.setdefault("object", "chat.completion")
                    result.setdefault("created", int(time.time()))
                    result["model"] = run["model_id"]
                    duration = duration_vad = None
            else:
                raise ValueError(f"Unsupported task kind: {task['kind']}")
            if (get_task(task_id) or {}).get("cancel_requested"):
                raise CancelledError()
            elapsed = time.monotonic() - started
            origin = "9router" if (
                task["kind"] in {"chat", "chat_async", "text"} and uses_ninerouter("llm", run["model_id"])
            ) or (task["kind"] == "asr" and not args.get("stream_pipeline")
                  and uses_ninerouter("asr", run["model_id"])) else "local"
            usage = normalize_usage(
                result.get("usage") if task["kind"] in {"chat", "chat_async", "text"} and isinstance(result, dict) else None,
                origin,
            )
            if not self._update_owned_run(
                run,
                "status='succeeded',finished_at=?,updated_at=?,result_json=?,duration_seconds=?,duration_after_vad=?,processing_seconds=coalesce(processing_seconds,0)+?,worker_id=NULL,heartbeat_at=NULL,error=NULL,"
                "prompt_tokens=?,completion_tokens=?,total_tokens=?,usage_origin=?,usage_source=?",
                (
                    now(),
                    now(),
                    json.dumps(result, ensure_ascii=False),
                    duration,
                    duration_vad,
                    elapsed,
                    usage["prompt_tokens"],
                    usage["completion_tokens"],
                    usage["total_tokens"],
                    usage["origin"],
                    usage["source"],
                ),
            ):
                return
            log_run(
                run["id"],
                f"Completed successfully in {elapsed:.2f} seconds",
                event_type="finished",
            )
            self._skip_remaining(task_id, run["position"])
        except CancelledError:
            elapsed = time.monotonic() - started
            if not self._update_owned_run(
                run,
                "status='cancelled',finished_at=?,updated_at=?,processing_seconds=?,worker_id=NULL,heartbeat_at=NULL,error='Cancelled'",
                (now(), now(), elapsed),
            ):
                return
            execute(
                "UPDATE task_runs SET status='skipped',finished_at=?,updated_at=?,error='Skipped after cancellation' WHERE task_id=? AND status IN ('pending','retrying')",
                (now(), now(), task_id),
            )
            log_run(run["id"], "Model run was cancelled", "warning", "cancelled")
        except Exception as exc:
            elapsed = time.monotonic() - started
            if run.get("device_id"):
                gpu_runtime.record_error(run["device_id"], f"{type(exc).__name__}: {exc}")
                if task["kind"] in {"chat", "chat_async", "text"}:
                    gpu_runtime.note_model_oom(run["model_id"], exc)
            current = row("SELECT * FROM task_runs WHERE id=?", (run["id"],))
            # Out-of-memory and device failures are the GPU's problem, not the task's: requeue without
            # consuming an attempt (bounded by count and age so an input that can never fit still ends).
            capacity = bool(
                current
                and run.get("device_id")
                and not isinstance(exc, (GPUUnavailableError, NoSpeechDetectedError, AsrModelUnavailableError, CancelledError))
                and (
                    getattr(exc, "capacity", False)
                    or gpu_runtime.is_resource_failure(exc)
                    or gpu_runtime.is_device_failure(exc)
                )
                and current["requeues"] < CAPACITY_MAX_REQUEUES
                and _age_seconds(task["created_at"]) < CAPACITY_REQUEUE_MAX_SECONDS
                and not (get_task(task_id) or {}).get("cancel_requested")
            )
            retry = capacity or (
                current
                and current["attempts"] < current["max_attempts"]
                and not (get_task(task_id) or {}).get("cancel_requested")
                and not isinstance(exc, (NoSpeechDetectedError, AsrModelUnavailableError, GPUUnavailableError, InvalidStreamAudio, InvalidTinyAsrAudio))
                and (not isinstance(exc, NineRouterError) or exc.retryable)
            )
            silero_no_speech = (
                task["kind"] == "asr"
                and isinstance(exc, NoSpeechDetectedError)
                and args.get("segmenter") == "silero_vad"
                and supports_silero(run["model_id"])
            )
            if isinstance(exc, InvalidStreamAudio):
                error = "asr_stream_invalid_audio"
            elif silero_no_speech:
                error = "asr_no_speech"
            elif isinstance(exc, GPUUnavailableError) and task["kind"] != "chat_async":
                error = f"{GPU_UNAVAILABLE_CODE}: {GPU_UNAVAILABLE_DETAIL}"
            elif isinstance(exc, InvalidTinyAsrAudio):
                error = str(exc)
            elif isinstance(exc, AsrModelUnavailableError) and run["model_id"] == TINYASR_EN_FA_ID:
                error = "ASR-TINYASR-0001: provision the pinned model and ABI 7 library before retrying"
            elif args.get("stream_pipeline"):
                error = "asr_stream_processing_failed"
            elif task["kind"] == "chat_async":
                error = "task_timeout" if isinstance(exc, ChatTaskTimeout) else "model_failure"
            else:
                error = f"{type(exc).__name__}: {exc}"[:4000]
            detail = f"Attempt failed: {error}"
            if task["kind"] != "chat_async" and not args.get("stream_pipeline"):
                detail += f"\n{traceback.format_exc(limit=20)[:12000]}"
            log_run(run["id"], detail, "error", "failed")
            if retry:
                delay = (
                    min(300, 5 * 2 ** min(current["requeues"], 6)) + random.random()
                    if capacity
                    else min(60, 2 ** current["attempts"] + random.random())
                )
                available = (datetime.now(timezone.utc) + timedelta(seconds=delay)).isoformat()
                give_back = ",attempts=max(attempts-1,0),requeues=requeues+1" if capacity else ""
                if not self._update_owned_run(
                    run,
                    "status='retrying',available_at=?,updated_at=?,processing_seconds=coalesce(processing_seconds,0)+?,error=?,worker_id=NULL,heartbeat_at=NULL"
                    + give_back,
                    (available, now(), elapsed, error),
                ):
                    return
                execute(
                    "UPDATE tasks SET status='retrying',available_at=?,updated_at=?,worker_id=NULL,heartbeat_at=NULL"
                    + (",attempts=max(attempts-1,0)" if capacity else "")
                    + " WHERE task_id=?",
                    (available, now(), task_id),
                )
                log_run(
                    run["id"], f"Retry scheduled for {available}", "warning", "retrying"
                )
                return
            if not self._update_owned_run(
                run,
                "status='failed',finished_at=?,updated_at=?,processing_seconds=coalesce(processing_seconds,0)+?,error=?,worker_id=NULL,heartbeat_at=NULL",
                (now(), now(), elapsed, error),
            ):
                return
        finally:
            stop.set()
            thread.join(timeout=1)
        self._finish_parent(task_id)
        final = get_task(task_id)
        if final and final["status"] in TERMINAL and final["input_path"]:
            _delete_input(final["input_path"])


class GPUUnavailableError(RuntimeError):
    pass


class CancelledError(Exception):
    pass


class ChatTaskTimeout(Exception):
    pass


class ChatTaskModelFailure(Exception):
    capacity = False


class IdempotencyConflict(Exception):
    pass

class PrivateUploadUnavailable(Exception):
    pass


manager = TaskManager()
