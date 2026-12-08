"""Record a meeting's selected output in its tenant transaction."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import control_session_scope
from app.errors import ApiError
from app.models import Meeting, MeetingDocument, MeetingMinutes
from app.services import (
    jalase_output_types,
    meeting_documents,
    meeting_ingest,
    meeting_progress,
    token_quota,
)
from app.services.queue import JOB_MEETING_MINUTES, QUEUE_MEETING, get_queue

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RequestedOutput:
    minutes_version: int | None = None
    document_id: UUID | None = None


@asynccontextmanager
async def processing_lock(
    tenant_id: UUID, work_id: UUID, *, kind: str = "output"
) -> AsyncIterator[bool]:
    """Prevent a repair delivery from running beside an active worker."""
    async with control_session_scope() as session:
        key = func.hashtextextended(f"meeting-{kind}:{tenant_id}:{work_id}", 0)
        yield bool(await session.scalar(select(func.pg_try_advisory_xact_lock(key))))


async def stage(session: AsyncSession, meeting: Meeting, *, step: str) -> RequestedOutput:
    """Stage the chosen output while the caller holds the meeting lock."""
    if meeting.output_type_code not in (None, "minutes"):
        code = meeting.output_type_code
        existing = await session.scalar(
            select(MeetingDocument)
            .where(
                MeetingDocument.meeting_id == meeting.id,
                MeetingDocument.output_type_code == code,
            )
            .with_for_update()
        )
        version = meeting.output_type_version
        if version is None:
            if existing is not None:
                version = existing.output_type_version
            else:
                async with control_session_scope() as control:
                    _, published = await jalase_output_types.published_version(control, code)
                version = published.version
            meeting.output_type_version = version
        if existing is not None and existing.status == "done":
            await meeting_documents.reopen(session, existing)
            output = RequestedOutput(document_id=existing.id)
        else:
            document, queued = await meeting_documents.create_and_enqueue(
                session,
                tenant_id=meeting.tenant_id,
                meeting_id=meeting.id,
                code=code,
                version_number=version,
                input_values=meeting.output_type_input_values,
                note=existing.user_note if existing is not None else "",
            )
            output = RequestedOutput(document_id=document.id if queued else None)
        meeting.minutes_requested_version = None
        progress = 5
    else:
        latest = await session.scalar(
            select(func.max(MeetingMinutes.version)).where(MeetingMinutes.meeting_id == meeting.id)
        )
        version = meeting.minutes_requested_version or (latest or 0) + 1
        meeting.minutes_requested_version = version
        output = RequestedOutput(minutes_version=version)
        progress = 80 if latest else 5
    meeting.status = "processing"
    meeting.error_code = None
    meeting_progress.set_stage(meeting, "minutes", progress_pct=progress)
    await meeting_progress.record_event(
        session,
        meeting,
        step_key=f"{step}:{uuid4()}",
        kind="minutes",
        status="queued",
        detail=meeting_progress.STAGE_LABELS["minutes"],
    )
    return output


async def retry(session: AsyncSession, meeting: Meeting) -> RequestedOutput:
    if meeting.input_kind != "text":
        raise ApiError(
            "meeting_audio_upgrade_required",
            "جلسه‌نگار را به‌روز کنید و متن جلسه را از دستگاه اصلی دوباره بفرستید",
        )
    if meeting.status == "processing":
        return RequestedOutput()
    if meeting.status not in ("failed_retryable", "failed_terminal"):
        raise ApiError(
            "meeting_closed", "برای تلاش مجدد منتظر پایان پردازش بمانید و وضعیت را تازه کنید"
        )
    await token_quota.require_ai_work(session, meeting.tenant_id)
    if meeting.billed_seconds is None:
        if meeting.status == "failed_terminal":
            meeting.reserved_seconds = 0
        await meeting_ingest.prepare_text_finish(session, meeting, int(meeting.duration_ms or 0))
    return await stage(session, meeting, step="retry")


async def dispatch(tenant_id: UUID, meeting_id: UUID, output: RequestedOutput) -> None:
    """Try immediate delivery. The worker periodically recovers persisted requests."""
    if output.document_id is not None:
        await meeting_documents.enqueue_document(tenant_id, output.document_id)
    elif output.minutes_version is not None:
        await enqueue_minutes(tenant_id, meeting_id, output.minutes_version)


async def enqueue_minutes(tenant_id: UUID, meeting_id: UUID, version: int) -> None:
    try:
        await get_queue().enqueue(
            QUEUE_MEETING,
            JOB_MEETING_MINUTES,
            {"tenant_id": str(tenant_id), "meeting_id": str(meeting_id), "version": version},
            job_id=f"meeting-minutes:{meeting_id}:{version}:{uuid4().hex[:8]}",
        )
    except Exception:
        logger.warning(
            "meeting minutes enqueue failed",
            extra={"extra_fields": {"meeting_id": str(meeting_id)}},
            exc_info=True,
        )
