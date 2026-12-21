"""Meeting export: transcript, minutes, documents and optionally the audio."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import (
    AudioObject,
    ExportJob,
    Meeting,
    MeetingDocument,
    MeetingDocumentVersion,
    MeetingMinutes,
    MeetingSegment,
)
from app.services import document_docx, document_pdf
from app.services.audio_lifecycle import protect_tenant_media
from app.services.call_export import to_jalali
from app.services.document_pdf import Document
from app.services.export_center import params
from app.services.export_center.bundle import BundleWriter, too_large
from app.services.storage import Storage

MEETING_FILTERS = ("from", "to", "q", "status", "output_type", "owner")
DOCUMENT_FORMATS = ("md", "pdf", "docx")


@dataclass
class BuildResult:
    items: int = 0
    issues: dict[str, int] = field(default_factory=dict)


def _is_org_admin(job: ExportJob) -> bool:
    return str(job.options.get("requester_role") or "") == "org_admin"


def _statement(job: ExportJob) -> Select[tuple[Meeting]]:
    from app.routers.calls import _parse_date_boundary

    filters = params.mapping(job.filters)
    stmt = select(Meeting).where(Meeting.tenant_id == job.tenant_id)
    if not _is_org_admin(job):
        stmt = stmt.where(Meeting.owner_user_id == job.requested_by)
    elif (owner := params.text(filters, "owner", max_length=40)) is not None:
        try:
            stmt = stmt.where(Meeting.owner_user_id == UUID(owner))
        except ValueError as exc:
            raise params.invalid("شناسه مالک جلسه معتبر نیست.") from exc
    if (from_ := params.date(filters, "from")) is not None:
        boundary = _parse_date_boundary(from_, end=False)
        if boundary is not None:
            stmt = stmt.where(Meeting.started_at >= boundary)
    if (to := params.date(filters, "to")) is not None:
        boundary = _parse_date_boundary(to, end=True)
        if boundary is not None:
            stmt = stmt.where(Meeting.started_at <= boundary)
    if (q := params.text(filters, "q")) is not None:
        stmt = stmt.where(Meeting.title.ilike(f"%{q}%"))
    if (status := params.text(filters, "status", max_length=20)) is not None:
        stmt = stmt.where(Meeting.status == status)
    if (output := params.text(filters, "output_type", max_length=40)) is not None:
        stmt = stmt.where(Meeting.output_type_code == output)
    return stmt.order_by(Meeting.started_at.desc(), Meeting.id.desc())


async def estimate(job: ExportJob, session: AsyncSession) -> tuple[int, int]:
    stmt = _statement(job)
    ids = (
        stmt.with_only_columns(Meeting.id.label("meeting_id"), Meeting.audio_id.label("audio_id"))
        .order_by(None)
        .subquery()
    )
    items = int(await session.scalar(select(func.count()).select_from(ids)) or 0)
    if not params.flag(params.mapping(job.filters), "include_audio"):
        return items, 0
    audio_bytes = int(
        await session.scalar(
            select(func.coalesce(func.sum(AudioObject.bytes), 0))
            .select_from(ids)
            .outerjoin(AudioObject, AudioObject.id == ids.c.audio_id)
            .where(AudioObject.deleted_at.is_(None))
        )
        or 0
    )
    return items, audio_bytes


def _transcript_text(segments: list[MeetingSegment]) -> str:
    lines: list[str] = []
    for segment in segments:
        start = segment.t_start_ms or 0
        stamp = f"{start // 60000:02d}:{(start // 1000) % 60:02d}"
        speaker = f"گوینده {segment.speaker_idx + 1}: " if segment.speaker_idx is not None else ""
        lines.append(f"[{stamp}] {speaker}{(segment.text or '').strip()}")
    return "\n".join(lines)


async def _render_document(
    title: str,
    markdown: str,
    formats: tuple[str, ...],
    base: str,
    bundle: BundleWriter,
) -> None:
    if "md" in formats:
        bundle.add_text(f"{base}.md", markdown)
    if "pdf" in formats:
        document = Document(
            title=title,
            kind="meeting",
            metadata=(("جلسه", title),),
            markdown=markdown,
        )
        bundle.add_bytes(f"{base}.pdf", await asyncio.to_thread(document_pdf.render, document))
    if "docx" in formats:
        bundle.add_bytes(
            f"{base}.docx", await asyncio.to_thread(document_docx.render, markdown, title=title)
        )


async def build(
    job: ExportJob,
    *,
    storage: Storage,
    session: AsyncSession,
    path: Path,
    on_item: Callable[[int, int], Awaitable[None]] | None = None,
) -> BuildResult:
    settings = get_settings()
    filters = params.mapping(job.filters)
    include_audio = params.flag(filters, "include_audio")
    include_transcript = params.flag(filters, "include_transcript", default=True)
    include_minutes = params.flag(filters, "include_minutes", default=True)
    include_documents = params.flag(filters, "include_documents", default=True)
    document_formats = params.choices(filters, "document_formats", DOCUMENT_FORMATS)
    meetings = (
        await session.scalars(_statement(job).limit(settings.export_max_meetings + 1))
    ).all()
    if len(meetings) > settings.export_max_meetings:
        raise too_large()
    if not meetings:
        raise ApiError("export_empty", "هیچ جلسه‌ای با این فیلترها پیدا نشد؛ بازه را تغییر دهید.")
    result = BuildResult()
    now = datetime.now(UTC)
    index_rows: list[dict[str, object]] = []
    issues: list[dict[str, str]] = []
    async with protect_tenant_media(job.tenant_id):
        with BundleWriter(path, byte_limit=settings.export_max_bytes) as bundle:
            for position, meeting in enumerate(meetings, start=1):
                day = meeting.started_at.date().isoformat() if meeting.started_at else "unknown"
                folder = f"meetings/{day}-{meeting.id}"
                files = 0
                metadata: dict[str, object] = {
                    "id": str(meeting.id),
                    "title": meeting.title,
                    "status": meeting.status,
                    "started_at": meeting.started_at.isoformat() if meeting.started_at else None,
                    "started_at_jalali": to_jalali(meeting.started_at)
                    if meeting.started_at
                    else None,
                    "duration_ms": meeting.duration_ms,
                    "output_type": meeting.output_type_code,
                }
                if include_transcript:
                    segments = list(
                        await session.scalars(
                            select(MeetingSegment)
                            .where(
                                MeetingSegment.meeting_id == meeting.id,
                                MeetingSegment.tenant_id == job.tenant_id,
                            )
                            .order_by(MeetingSegment.t_start_ms)
                        )
                    )
                    if segments:
                        bundle.add_text(f"{folder}/transcript.txt", _transcript_text(segments))
                        files += 1
                        metadata["segments"] = len(segments)
                if include_minutes:
                    minutes = list(
                        await session.scalars(
                            select(MeetingMinutes)
                            .where(
                                MeetingMinutes.meeting_id == meeting.id,
                                MeetingMinutes.tenant_id == job.tenant_id,
                            )
                            .order_by(MeetingMinutes.version)
                        )
                    )
                    for minute in minutes:
                        bundle.add_text(f"{folder}/minutes/v{minute.version}.md", minute.content_md)
                        files += 1
                    selected = next(
                        (item for item in minutes if item.is_selected),
                        minutes[-1] if minutes else None,
                    )
                    if selected is not None:
                        bundle.add_text(f"{folder}/minutes.md", selected.content_md)
                        files += 1
                        if selected.structured is not None:
                            bundle.add_json(f"{folder}/minutes.json", selected.structured)
                if include_documents:
                    documents = list(
                        await session.scalars(
                            select(MeetingDocument).where(
                                MeetingDocument.meeting_id == meeting.id,
                                MeetingDocument.tenant_id == job.tenant_id,
                            )
                        )
                    )
                    for document in documents:
                        versions = list(
                            await session.scalars(
                                select(MeetingDocumentVersion)
                                .where(MeetingDocumentVersion.document_id == document.id)
                                .order_by(MeetingDocumentVersion.version)
                            )
                        )
                        selected_document = next(
                            (item for item in versions if item.is_selected),
                            versions[-1] if versions else None,
                        )
                        if selected_document is None:
                            continue
                        await _render_document(
                            meeting.title or "جلسه",
                            selected_document.markdown,
                            document_formats,
                            f"{folder}/documents/{document.output_type_code}",
                            bundle,
                        )
                        files += len(document_formats)
                audio = (
                    await session.get(AudioObject, meeting.audio_id) if meeting.audio_id else None
                )
                reason = None
                if include_audio:
                    if meeting.audio_id is None:
                        reason = "no_audio"
                    elif audio is None or audio.deleted_at is not None:
                        reason = "audio_missing"
                    elif audio.expires_at is not None and audio.expires_at <= now:
                        reason = "audio_expired"
                    else:
                        try:
                            await bundle.add_storage(
                                f"{folder}/audio.wav", storage, audio.object_key
                            )
                            files += 1
                        except ApiError:
                            raise
                        except Exception:
                            reason = "audio_unreadable"
                if reason is not None:
                    issues.append({"meeting_id": str(meeting.id), "reason": reason})
                    result.issues[reason] = result.issues.get(reason, 0) + 1
                metadata["files"] = files
                bundle.add_json(f"{folder}/metadata.json", metadata)
                index_rows.append(
                    {
                        "meeting_id": str(meeting.id),
                        "title": meeting.title or "",
                        "started_at": metadata["started_at"] or "",
                        "status": meeting.status or "",
                        "duration_ms": meeting.duration_ms or 0,
                        "files": files,
                    }
                )
                if on_item is not None:
                    await on_item(position, len(meetings))
            result.items = len(meetings)
            bundle.add_text(
                "meetings.csv",
                "\n".join(
                    [",".join(index_rows[0].keys())]
                    + [
                        ",".join(str(value).replace(",", " ") for value in row.values())
                        for row in index_rows
                    ]
                )
                + "\n",
            )
            if issues:
                bundle.add_text(
                    "issues.csv",
                    "meeting_id,reason\n"
                    + "\n".join(f"{item['meeting_id']},{item['reason']}" for item in issues)
                    + "\n",
                )
            bundle.add_manifest(
                {
                    "kind": "meetings",
                    "generated_at": now.isoformat(),
                    "count": result.items,
                    "issues": result.issues,
                    "filters": filters,
                }
            )
    return result
