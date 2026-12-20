"""arq handler for `q:export`: build one bundle, upload it, record the outcome."""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path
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
    tenant_id = UUID(str(payload["tenant_id"]))
    export_id = UUID(str(payload["export_id"]))
    log_context(tenant_id=str(tenant_id))
    job = await jobs.claim(tenant_id, export_id)
    if job is None:
        return "skipped"
    kind = KINDS.get(job.kind)
    if kind is None:
        await jobs.fail(
            tenant_id,
            export_id,
            ApiError("export_unsupported_format", "نوع خروجی پشتیبانی نمی‌شود."),
        )
        return "unsupported"
    storage = get_storage()
    try:
        if await jobs.cancel_requested(tenant_id, export_id):
            await jobs.canceled(tenant_id, export_id)
            return "canceled"

        async def on_item(done: int, total: int) -> None:
            if done % PROGRESS_EVERY and done != total:
                return
            await jobs.progress(tenant_id, export_id, done, total)
            if await jobs.cancel_requested(tenant_id, export_id):
                raise jobs.ExportCanceled

        with tempfile.TemporaryDirectory(prefix="export-") as tmp:
            path = Path(tmp) / "bundle.zip"
            async with session_scope(tenant_id) as session:
                result = await kind.build(
                    job, storage=storage, session=session, path=path, on_item=on_item
                )
            if await jobs.cancel_requested(tenant_id, export_id):
                await jobs.canceled(tenant_id, export_id)
                return "canceled"
            assert job.object_key is not None
            await storage.put_path(job.object_key, path, "application/zip")
            size = path.stat().st_size
        await jobs.succeed(
            tenant_id,
            export_id,
            object_key=job.object_key,
            filename=job.filename or f"sedasanj-{job.kind}-{export_id.hex[:8]}.zip",
            size_bytes=size,
            item_count=result.items,
            issues=result.issues,
        )
        return "succeeded"
    except jobs.ExportCanceled:
        await jobs.canceled(tenant_id, export_id)
        return "canceled"
    except ApiError as exc:
        logger.warning(
            "export failed",
            extra={"extra_fields": {"export_id": str(export_id), "code": exc.code}},
        )
        await jobs.fail(tenant_id, export_id, exc)
        return exc.code
    except Exception:
        logger.exception("export crashed: %s", export_id)
        await jobs.fail(tenant_id, export_id, jobs.unavailable())
        return "failed"
