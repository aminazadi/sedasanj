"""Call export: metadata CSV plus the matching call audio in one ZIP."""

from __future__ import annotations

import csv
import io
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Result, Select, func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Executable

from app.config import get_settings
from app.errors import ApiError
from app.models import AudioObject, Call, ExportJob, Transcript
from app.services.audio_lifecycle import protect_tenant_media
from app.services.call_export import to_jalali
from app.services.export_center import jobs, params
from app.services.export_center.bundle import BundleWriter, too_large
from app.services.phone_numbers import normalize_call_number
from app.services.storage import Storage

CALL_FILTERS = ("from", "to", "q", "intent", "sentiment", "number", "direction", "status")
AUDIO_SUFFIX = ".wav"


@dataclass
class BuildResult:
    items: int = 0
    issues: dict[str, int] = field(default_factory=dict)


async def _statement(job: ExportJob) -> Select[Any]:
    from app.routers.calls import _filtered_calls_stmt

    filters = params.mapping(job.filters)
    return _filtered_calls_stmt(
        jobs.principal_for(job),
        from_=params.date(filters, "from"),
        to=params.date(filters, "to"),
        q=params.text(filters, "q"),
        intent=params.text(filters, "intent", max_length=40),
        sentiment=params.text(filters, "sentiment", max_length=40),
        number=params.text(filters, "number", max_length=40),
        direction=params.text(filters, "direction", max_length=20),
        status_filter=params.text(filters, "status", max_length=20),
    )


def timed_out() -> ApiError:
    return ApiError(
        "worker_timeout", "جست‌وجوی داده‌ها بیش از حد طول کشید؛ بازه یا فیلترها را محدودتر کنید."
    )


def _canceled_by_timeout(exc: DBAPIError) -> bool:
    orig = exc.orig
    state = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    # PostgreSQL also uses 57014 for explicit user cancellation.
    message = getattr(getattr(orig, "diag", None), "message_primary", None) or str(orig)
    return state == "57014" and "due to statement timeout" in str(message).partition("\n")[0]


async def _execute(session: AsyncSession, statement: Executable) -> Result[Any]:
    """Run a listing query under statement_timeout so a hung query fails as worker_timeout."""
    seconds = int(get_settings().export_query_timeout_seconds)
    await session.execute(text(f"SET LOCAL statement_timeout = '{seconds}s'"))
    try:
        return await session.execute(statement)
    except DBAPIError as exc:
        if _canceled_by_timeout(exc):
            raise timed_out() from exc
        raise


async def estimate(job: ExportJob, session: AsyncSession) -> tuple[int, int]:
    stmt = await _statement(job)
    ids = (
        stmt.with_only_columns(Call.id.label("call_id"), Call.audio_id.label("audio_id"))
        .order_by(None)
        .subquery()
    )
    items = int((await _execute(session, select(func.count()).select_from(ids))).scalar_one() or 0)
    audio_bytes = int(
        (
            await _execute(
                session,
                select(func.coalesce(func.sum(AudioObject.bytes), 0))
                .select_from(ids)
                .outerjoin(AudioObject, AudioObject.id == ids.c.audio_id)
                .where(AudioObject.deleted_at.is_(None)),
            )
        ).scalar_one()
        or 0
    )
    return items, audio_bytes


def audio_filename(call: Call) -> str:
    """Readable audio path with the call numbers and a unique ID suffix.

    Both the caller and dialed number are included once (internal calls often have
    distinct extensions), and the call UUID prevents collisions between calls that
    share the same pair of numbers.
    """
    numbers: list[str] = []
    for raw in (call.caller_number, call.dialed_number):
        number = normalize_call_number(raw) if raw else ""
        if number and number not in numbers:
            numbers.append(number)
    label = "-".join(numbers) or "unknown"
    day = call.started_at.date().isoformat() if call.started_at else "unknown"
    return f"audio/{day}/{label}-{call.id}{AUDIO_SUFFIX}"


def _metadata_row(
    call: Call, transcript: Transcript | None, audio: AudioObject | None
) -> dict[str, object]:
    return {
        "call_id": str(call.id),
        "started_at": call.started_at.isoformat() if call.started_at else "",
        "started_at_jalali": to_jalali(call.started_at) if call.started_at else "",
        "direction": call.direction or "",
        "caller_number": call.caller_number or "",
        "dialed_number": call.dialed_number or "",
        "agent_extension": call.agent_extension or "",
        "call_type": call.call_type or "",
        "status": call.status or "",
        "duration_ms": call.duration_ms or 0,
        "billed_seconds": call.billed_seconds or 0,
        "audio_bytes": audio.bytes if audio else 0,
        "transcript_chars": len(transcript.full_text or "") if transcript else 0,
    }


async def build(
    job: ExportJob,
    *,
    storage: Storage,
    session: AsyncSession,
    path: Path,
    on_item: Callable[[int, int], Awaitable[None]] | None = None,
) -> BuildResult:
    settings = get_settings()
    include_transcript = params.flag(
        params.mapping(job.filters), "include_transcript", default=True
    )
    stmt = await _statement(job)
    rows = (await _execute(session, stmt.limit(settings.export_max_calls + 1))).all()
    if len(rows) > settings.export_max_calls:
        raise too_large()
    if not rows:
        raise ApiError("export_empty", "هیچ تماسی با این فیلترها پیدا نشد؛ بازه را تغییر دهید.")
    result = BuildResult()
    metadata: list[dict[str, object]] = []
    issues: list[dict[str, str]] = []
    now = datetime.now(UTC)
    async with protect_tenant_media(job.tenant_id):
        with BundleWriter(path, byte_limit=settings.export_max_bytes) as bundle:
            for index, row in enumerate(rows, start=1):
                call: Call = row[0]
                audio = await session.get(AudioObject, call.audio_id) if call.audio_id else None
                transcript = await session.get(Transcript, call.id)
                metadata.append(_metadata_row(call, transcript, audio))
                if on_item is not None:
                    await on_item(index, len(rows))
                if include_transcript and transcript is not None and transcript.full_text:
                    bundle.add_text(
                        f"transcripts/{call.id}.txt",
                        transcript.corrected_text or transcript.full_text,
                    )
                reason = None
                if call.audio_id is None:
                    reason = "no_audio"
                elif audio is None or audio.deleted_at is not None:
                    reason = "audio_missing"
                elif audio.expires_at is not None and audio.expires_at <= now:
                    reason = "audio_expired"
                if reason is None and audio is not None:
                    try:
                        await bundle.add_storage(audio_filename(call), storage, audio.object_key)
                    except ApiError:
                        raise
                    except Exception:
                        reason = "audio_unreadable"
                if reason is not None:
                    issues.append(
                        {
                            "call_id": str(call.id),
                            "started_at": call.started_at.isoformat() if call.started_at else "",
                            "reason": reason,
                        }
                    )
                    result.issues[reason] = result.issues.get(reason, 0) + 1
            result.items = len(metadata)
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, fieldnames=list(metadata[0].keys()))
            writer.writeheader()
            writer.writerows(metadata)
            bundle.add_text("calls.csv", buffer.getvalue())
            if issues:
                issue_buffer = io.StringIO()
                issue_writer = csv.DictWriter(
                    issue_buffer, fieldnames=["call_id", "started_at", "reason"]
                )
                issue_writer.writeheader()
                issue_writer.writerows(issues)
                bundle.add_text("issues.csv", issue_buffer.getvalue())
            bundle.add_manifest(
                {
                    "kind": "calls",
                    "generated_at": now.isoformat(),
                    "count": result.items,
                    "audio_files": result.items - sum(result.issues.values()),
                    "issues": result.issues,
                    "filters": params.mapping(job.filters),
                }
            )
    return result
