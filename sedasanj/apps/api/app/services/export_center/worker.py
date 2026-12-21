"""arq handler for `q:export`: build one bundle, upload it, record the outcome."""

from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path
from time import monotonic
from typing import Any
from uuid import UUID

from app.db import session_scope
from app.errors import ApiError
from app.logging import log_context
from app.services.export_center import calls, jobs, meetings, reports
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

KINDS = {"calls": calls, "meetings": meetings, "reports": reports}
PROGRESS_EVERY = 20


async def run_export(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    started = monotonic()
    fields: dict[str, Any] = {"stage": "payload", "outcome": "failed"}
    level = logging.INFO
    try:
        tenant_id = UUID(str(payload["tenant_id"]))
        export_id = UUID(str(payload["export_id"]))
        log_context(tenant_id=str(tenant_id))
        fields.update(export_id=str(export_id), stage="claim")
        job = await jobs.claim(tenant_id, export_id)
        if job is None:
            fields["outcome"] = "skipped"
            return "skipped"
        kind = KINDS.get(job.kind)
        fields.update(
            kind=job.kind if kind else "unsupported",
            attempt=job.attempts,
            max_attempts=jobs.MAX_ATTEMPTS,
            stage="prepare",
        )
        key = job.object_key
        uploading = False
        error: ApiError | None = None
        response = "failed"
        try:
            if kind is None:
                raise ApiError("export_unsupported_format", "نوع دیگری انتخاب کنید.")
            if not key:
                raise jobs.unavailable()
            storage = get_storage()
            await jobs.progress(job, 0, 0)

            async def on_item(done: int, total: int) -> None:
                fields.update(progress_done=done, progress_total=total)
                if done % PROGRESS_EVERY == 0 or done == total:
                    await jobs.progress(job, done, total)

            with tempfile.TemporaryDirectory(prefix="export-") as tmp:
                path = Path(tmp) / "bundle.zip"
                fields["stage"] = "build"
                before = monotonic()
                try:
                    async with session_scope(tenant_id) as session:
                        result = await kind.build(
                            job, storage=storage, session=session, path=path, on_item=on_item
                        )
                finally:
                    fields["build_ms"] = round((monotonic() - before) * 1000)
                size = path.stat().st_size
                fields.update(size_bytes=size, item_count=result.items, stage="pre_upload")
                await jobs.progress(
                    job, fields.get("progress_done", 0), fields.get("progress_total", 0)
                )
                fields["stage"] = "upload"
                uploading = True
                before = monotonic()
                try:
                    await storage.put_path(key, path, "application/zip")
                finally:
                    fields["upload_ms"] = round((monotonic() - before) * 1000)
            fields["stage"] = "finalize"
            outcome = await jobs.succeed(
                job,
                filename=job.filename or jobs.default_filename(job),
                size_bytes=size,
                item_count=result.items,
                issues=result.issues,
            )
        except Exception as exc:
            if not isinstance(exc, jobs.ExportCanceled):
                error = exc if isinstance(exc, ApiError) else jobs.unavailable()
                fields.update(
                    code=error.code, error_type=type(exc).__name__, retryable=error.retryable
                )
                if exc.__cause__ is not None:
                    fields["cause_type"] = type(exc.__cause__).__name__
                if isinstance(exc, ApiError):
                    response = exc.code if kind else "unsupported"
                level = logging.WARNING if isinstance(exc, ApiError) else logging.ERROR
            fields["failure_stage"] = fields["stage"]
            fields["stage"] = "record_failure"
            outcome = await jobs.fail(job, error)
            # A lost commit acknowledgement may mean the artifact is already published.
            if fields["failure_stage"] == "finalize" and outcome == "superseded":
                uploading = False
        fields["outcome"] = outcome
        if outcome != "succeeded" and uploading and key:
            try:
                await storage.delete(key)
            except Exception as exc:
                level = max(level, logging.WARNING)
                fields.update(cleanup_error_type=type(exc).__name__, cleanup_failed=True)
                fields.setdefault("code", "export_storage_unavailable")
        return response if outcome in ("queued", "failed") else outcome
    except asyncio.CancelledError:
        fields.update(outcome="interrupted", error_type="CancelledError")
        raise
    except Exception as exc:
        level = logging.ERROR
        fields.update(code="export_storage_unavailable", error_type=type(exc).__name__)
        raise jobs.unavailable() from None
    finally:
        fields["duration_ms"] = round((monotonic() - started) * 1000)
        logger.log(level, "export worker finished", extra={"extra_fields": fields})
