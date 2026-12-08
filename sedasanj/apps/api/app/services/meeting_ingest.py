"""Chunk intake for meetings: validate, bill by block, store, record and queue transcription."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import session_scope
from app.errors import ApiError
from app.metrics import meeting_chunks_total
from app.models import (
    AudioObject,
    Meeting,
    MeetingChunk,
    MeetingSegment,
    MeetingSpeaker,
    StorageManagedAudio,
    Tenant,
)
from app.schemas import MeetingTranscriptIn, MeetingTranscriptSegmentIn
from app.services import billing, speaker_profiles, storage_admission
from app.services.audio import probe_wav_file
from app.services.queue import JOB_MEETING_CHUNK, QUEUE_MEETING, get_queue
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

MAX_DEVICE_TEXT_ITEMS = 200
MAX_DEVICE_TEXT_CHARS = 2000
# A chunk is up to `meeting_chunk_seconds_max` long, so a handful of blocks is always enough.
MAX_BLOCKS_PER_CHUNK = 4


@dataclass(frozen=True)
class ChunkUpload:
    """A chunk already spooled to disk, with the metadata the app declared for it."""

    path: Path
    declared_sha256: str
    t_start_ms: int
    t_end_ms: int
    device_text: list[dict[str, Any]] | None = None


@dataclass(frozen=True)
class ChunkAccepted:
    chunk_id: UUID
    seq: int
    status: str
    duplicate: bool


def chunk_object_key(tenant_id: UUID, meeting_id: UUID, seq: int) -> str:
    return f"{tenant_id}/meetings/{meeting_id}/{seq}.wav"


def chunk_job_id(chunk_id: UUID) -> str:
    """Stable ARQ job id: a re-enqueue of the same chunk is deduplicated by the queue."""
    return f"meeting-chunk:{chunk_id}"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def clean_device_text(items: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    """Keep only the documented draft fields, bounded in count and length."""
    if not items:
        return None
    cleaned: list[dict[str, Any]] = []
    for item in items[:MAX_DEVICE_TEXT_ITEMS]:
        try:
            cleaned.append(
                {
                    "t_start_ms": int(item["t_start_ms"]),
                    "t_end_ms": int(item["t_end_ms"]),
                    "text": str(item["text"])[:MAX_DEVICE_TEXT_CHARS],
                }
            )
        except (KeyError, TypeError, ValueError):
            raise ApiError(
                "invalid_request",
                "device_text باید فهرستی از t_start_ms، t_end_ms و text باشد؛ آن را اصلاح کنید",
            ) from None
    return cleaned


async def lock_client_meeting(
    session: AsyncSession, tenant_id: UUID, client_meeting_id: UUID
) -> None:
    key = func.hashtextextended(f"meeting-session:{tenant_id}:{client_meeting_id}", 0)
    await session.execute(select(func.pg_advisory_xact_lock(key)))


async def _ensure_block(
    session: AsyncSession,
    *,
    meeting: Meeting,
    tenant: Tenant,
    needed_seconds: int,
    whole_meeting: bool = False,
) -> None:
    """Reserve credit blocks until the reservation covers `needed_seconds` of recorded audio."""
    if tenant.product == "jalase_negar":
        # Personal accounts are metered by LLM tokens; there is no minute ledger to hold.
        return
    settings = get_settings()
    for _ in range(1 if whole_meeting else MAX_BLOCKS_PER_CHUNK):
        if meeting.reserved_seconds >= needed_seconds:
            return
        balance = await billing.get_balance(session, tenant.id)
        requested = (
            needed_seconds - meeting.reserved_seconds
            if whole_meeting
            else settings.meeting_reserve_block_seconds
        )
        amount = min(requested, balance.seconds)
        if amount <= 0:
            raise ApiError(
                "insufficient_credit",
                "اعتبار سازمان تمام شده است؛ حساب را شارژ کنید. تکه‌های قبلی پردازش می‌شوند",
            )
        reservation = await billing.reserve(
            session,
            tenant=tenant,
            meeting_id=meeting.id,
            block=meeting.reserved_blocks,
            duration_ms=amount * 1000,
        )
        meeting.reserved_seconds += reservation.seconds
        meeting.reserved_blocks += 1
    if meeting.reserved_seconds < needed_seconds:
        raise ApiError("insufficient_credit", "اعتبار سازمان کافی نیست؛ حساب را شارژ کنید")


async def _existing_chunk(session: AsyncSession, meeting_id: UUID, seq: int) -> MeetingChunk | None:
    return (
        await session.execute(
            select(MeetingChunk).where(
                MeetingChunk.meeting_id == meeting_id, MeetingChunk.seq == seq
            )
        )
    ).scalar_one_or_none()


def _replay(existing: MeetingChunk, actual_sha256: str) -> ChunkAccepted:
    if existing.sha256 != actual_sha256:
        meeting_chunks_total.labels(result="conflict").inc()
        raise ApiError(
            "meeting_chunk_conflict",
            "برای این شماره قبلاً تکه‌ای با محتوای دیگر ثبت شده؛ وضعیت جلسه را بخوانید و ادامه دهید",
        )
    meeting_chunks_total.labels(result="duplicate").inc()
    return ChunkAccepted(
        chunk_id=existing.id, seq=existing.seq, status=existing.status, duplicate=True
    )


async def accept_chunk(
    session: AsyncSession, meeting: Meeting, seq: int, upload: ChunkUpload, *, repair: bool = False
) -> ChunkAccepted:
    """Store one chunk idempotently by (meeting, seq).

    The caller holds the meeting row locked, so counters and billing blocks cannot race. Raises
    before anything is written when the audio or the credit is not acceptable.
    """
    if repair:
        if (
            meeting.input_kind != "text"
            or meeting.status
            not in ("processing", "complete", "failed_retryable", "failed_terminal")
            or meeting.audio_id is not None
            or (meeting.total_chunks and seq >= meeting.total_chunks)
        ):
            raise ApiError(
                "meeting_closed", "صدای این جلسه قابل ارسال دوباره نیست؛ وضعیت را تازه کنید"
            )
    elif meeting.status != "receiving":
        raise ApiError("meeting_closed", "این جلسه بسته شده است؛ جلسه‌ی جدید شروع کنید")
    if upload.t_end_ms < upload.t_start_ms:
        raise ApiError("invalid_request", "t_end_ms باید بعد از t_start_ms باشد")

    actual_sha256 = await asyncio.to_thread(_file_sha256, upload.path)
    if actual_sha256 != upload.declared_sha256.strip().lower():
        meeting_chunks_total.labels(result="invalid").inc()
        raise ApiError(
            "meeting_chunk_invalid_audio",
            "هش ارسال‌شده با محتوای صدا نمی‌خواند؛ تکه را دوباره از روی فایل محلی بفرستید",
        )

    existing = await _existing_chunk(session, meeting.id, seq)
    if existing is not None:
        audio = await session.get(AudioObject, existing.audio_id) if repair else None
        if not repair or (audio is not None and audio.deleted_at is None):
            return _replay(existing, actual_sha256)
        await session.delete(existing)
        await session.flush()

    try:
        probe = await probe_wav_file(upload.path)
    except ApiError as exc:
        meeting_chunks_total.labels(result="invalid").inc()
        raise ApiError(
            "meeting_chunk_invalid_audio", "فایل WAV تک‌کاناله ۱۶ کیلوهرتز بفرستید"
        ) from exc
    if probe.codec != "pcm_s16le" or probe.sample_rate != 16000 or probe.channels != 1:
        meeting_chunks_total.labels(result="invalid").inc()
        raise ApiError(
            "meeting_chunk_invalid_audio",
            "صدا باید WAV، PCM 16 بیتی، تک‌کاناله و ۱۶ کیلوهرتز باشد؛ دوباره ضبط یا تبدیل کنید",
        )

    tenant = await session.get(Tenant, meeting.tenant_id)
    if tenant is None:
        raise ApiError("unauthorized", "tenant not found")
    if not repair:
        needed_seconds = math.ceil((meeting.received_ms + probe.duration_ms) / 1000)
        await _ensure_block(session, meeting=meeting, tenant=tenant, needed_seconds=needed_seconds)

    key = chunk_object_key(meeting.tenant_id, meeting.id, seq)
    storage = get_storage()
    admission = None
    candidate = key.removesuffix(".wav") + f"-{uuid4().hex}.wav"
    if get_settings().storage_pilot_enabled:
        async with session_scope(meeting.tenant_id) as reservation_session:
            admission = await storage_admission.reserve(
                reservation_session,
                meeting.tenant_id,
                key=candidate,
                bucket=storage.bucket,
                size=probe.bytes,
                timezone=tenant.timezone,
                product=tenant.product,
            )
        if admission is not None:
            key = candidate
            if meeting.received_chunks > 0:
                first = await session.scalar(
                    select(MeetingChunk.audio_id)
                    .where(
                        MeetingChunk.tenant_id == meeting.tenant_id,
                        MeetingChunk.meeting_id == meeting.id,
                    )
                    .order_by(MeetingChunk.created_at, MeetingChunk.id)
                    .limit(1)
                )
                policy = await session.get(StorageManagedAudio, first) if first else None
                admission = storage_admission.Admission.from_audio(policy)
    if admission is None and meeting.input_kind == "text":
        retired = await session.scalar(
            select(AudioObject.id)
            .where(
                AudioObject.tenant_id == meeting.tenant_id,
                AudioObject.bucket == storage.bucket,
                AudioObject.object_key == key,
                AudioObject.deleted_at.is_not(None),
            )
            .limit(1)
        )
        if retired is not None:
            key = candidate
    try:
        await storage.put_path(key, upload.path)
    except Exception:
        if admission is not None:
            async with session_scope(meeting.tenant_id) as reservation_session:
                await storage_admission.discard(reservation_session, meeting.tenant_id, key)
        raise
    audio = AudioObject(
        tenant_id=meeting.tenant_id,
        bucket=storage.bucket,
        object_key=key,
        sha256=actual_sha256,
        bytes=probe.bytes,
        sample_rate=probe.sample_rate,
        channels=probe.channels,
        duration_ms=probe.duration_ms,
        expires_at=datetime.now(UTC) + timedelta(days=tenant.audio_retention_days),
    )
    session.add(audio)
    await session.flush()
    await storage_admission.commit(session, audio, admission)

    inserted = (
        await session.execute(
            pg_insert(MeetingChunk)
            .values(
                tenant_id=meeting.tenant_id,
                meeting_id=meeting.id,
                seq=seq,
                t_start_ms=upload.t_start_ms,
                t_end_ms=upload.t_end_ms,
                audio_id=audio.id,
                sha256=actual_sha256,
                bytes=probe.bytes,
                duration_ms=probe.duration_ms,
                device_text=clean_device_text(upload.device_text),
                status="received",
            )
            .on_conflict_do_nothing(index_elements=["meeting_id", "seq"])
            .returning(MeetingChunk.id)
        )
    ).scalar_one_or_none()
    if inserted is None:
        # Lost a race with a concurrent request for the same seq: compare against the winner.
        winner = await _existing_chunk(session, meeting.id, seq)
        if winner is None:
            raise ApiError("internal", "chunk insert conflicted; retry", retryable=True)
        return _replay(winner, actual_sha256)

    if existing is None:
        meeting.received_chunks += 1
    if not repair:
        meeting.received_ms += probe.duration_ms
    meeting.updated_at = datetime.now(UTC)
    meeting_chunks_total.labels(result="accepted").inc()
    return ChunkAccepted(chunk_id=inserted, seq=seq, status="received", duplicate=False)


async def enqueue_chunk(tenant_id: UUID, meeting_id: UUID, chunk_id: UUID) -> bool:
    """Queue transcription after the commit. A failure is not an error: the reconciler requeues."""
    try:
        await get_queue().enqueue(
            QUEUE_MEETING,
            JOB_MEETING_CHUNK,
            {
                "tenant_id": str(tenant_id),
                "meeting_id": str(meeting_id),
                "chunk_id": str(chunk_id),
            },
            job_id=chunk_job_id(chunk_id),
        )
    except Exception:
        logger.warning(
            "meeting chunk enqueue failed; the reconciler will retry",
            extra={"extra_fields": {"meeting_id": str(meeting_id), "chunk_id": str(chunk_id)}},
            exc_info=True,
        )
        return False
    return True


async def mark_queued(session: AsyncSession, chunk_id: UUID) -> None:
    await session.execute(
        update(MeetingChunk)
        .where(MeetingChunk.id == chunk_id, MeetingChunk.status == "received")
        .values(status="queued", updated_at=datetime.now(UTC))
    )


async def received_seqs(session: AsyncSession, meeting_id: UUID) -> list[int]:
    rows = await session.execute(
        select(MeetingChunk.seq)
        .where(MeetingChunk.meeting_id == meeting_id)
        .order_by(MeetingChunk.seq)
    )
    return [int(seq) for seq in rows.scalars()]


async def available_audio_seqs(session: AsyncSession, meeting_id: UUID) -> set[int]:
    rows = await session.scalars(
        select(MeetingChunk.seq)
        .join(AudioObject, AudioObject.id == MeetingChunk.audio_id)
        .where(MeetingChunk.meeting_id == meeting_id, AudioObject.deleted_at.is_(None))
    )
    return set(rows)


async def processed_seqs(session: AsyncSession, meeting_id: UUID) -> list[int]:
    rows = await session.execute(
        select(MeetingChunk.seq)
        .where(MeetingChunk.meeting_id == meeting_id, MeetingChunk.status == "transcribed")
        .order_by(MeetingChunk.seq)
    )
    return [int(seq) for seq in rows.scalars()]


async def settle_meeting(session: AsyncSession, meeting: Meeting) -> int:
    """Charge the recorded length (the sum of chunk durations) and free the unused hold."""
    tenant = await session.get(Tenant, meeting.tenant_id)
    if tenant is not None and tenant.product == "jalase_negar":
        meeting.billed_seconds = max(0, meeting.received_ms // 1000)
        return meeting.billed_seconds
    try:
        billed = await billing.settle(
            session,
            tenant_id=meeting.tenant_id,
            meeting_id=meeting.id,
            actual_duration_ms=meeting.received_ms,
        )
    except ApiError as exc:
        if exc.code != "not_found":
            raise
        # No held block and no settlement entry (billing returns early when an entry
        # exists): nothing was ever reserved for this meeting, so there is nothing to
        # charge or give back. Before this, `billed_seconds` stayed NULL, so minutes and
        # documents logged the same warning on every retry and the reconciler re-ran the
        # same failing meeting every minute — aborting the rest of the tenant's batch.
        # Zero records "settled, nothing charged" and lets the meeting finish.
        logger.warning(
            "meeting had no held reservation to settle",
            extra={"extra_fields": {"meeting_id": str(meeting.id)}},
        )
        meeting.billed_seconds = 0
        return 0
    meeting.billed_seconds = billed
    return billed


async def release_meeting(session: AsyncSession, meeting: Meeting) -> None:
    await billing.release(session, tenant_id=meeting.tenant_id, meeting_id=meeting.id)


async def reopen_abandoned(session: AsyncSession, meeting: Meeting, tenant: Tenant) -> None:
    """Reopen an unfinished text upload while holding the meeting and media locks."""
    stale = select(MeetingChunk.id).outerjoin(AudioObject, AudioObject.id == MeetingChunk.audio_id)
    stale = stale.where(
        MeetingChunk.tenant_id == tenant.id,
        MeetingChunk.meeting_id == meeting.id,
        or_(AudioObject.id.is_(None), AudioObject.deleted_at.is_not(None)),
    )
    await session.execute(delete(MeetingChunk).where(MeetingChunk.id.in_(stale)))
    count, duration = (
        await session.execute(
            select(func.count(), func.coalesce(func.sum(MeetingChunk.duration_ms), 0)).where(
                MeetingChunk.tenant_id == tenant.id, MeetingChunk.meeting_id == meeting.id
            )
        )
    ).one()
    meeting.received_chunks = int(count)
    meeting.received_ms = int(duration)
    # The expiry worker released the old blocks; keep their keys permanently spent.
    meeting.reserved_seconds = 0
    if tenant.product != "jalase_negar" and meeting.received_ms:
        reservation = await billing.reserve(
            session,
            tenant=tenant,
            meeting_id=meeting.id,
            block=meeting.reserved_blocks,
            duration_ms=meeting.received_ms,
        )
        meeting.reserved_seconds = reservation.seconds
        meeting.reserved_blocks += 1
    meeting.status = "receiving"
    meeting.error_code = None
    meeting.updated_at = datetime.now(UTC)


@dataclass(frozen=True)
class TranscriptAccepted:
    segments: int
    sha256: str
    replay: bool


def _segment_for_digest(segment: MeetingTranscriptSegmentIn) -> dict[str, Any]:
    """Segment fields in the hashed form; newer optional fields join only when they are set.

    Text sent before speaker details existed must keep its hash, or the app re-sending an
    unchanged transcript would look like an edit and rebuild the minutes.
    """
    fields = segment.model_dump()
    if not fields["overlap"]:
        del fields["overlap"]
    if fields["speaker_confidence"] is None:
        del fields["speaker_confidence"]
    return fields


def transcript_digest(payload: MeetingTranscriptIn) -> str:
    """Stable hash of the segment list; the app may re-send the same text any number of times."""
    segments = [_segment_for_digest(segment) for segment in payload.segments]
    document: Any = segments
    if payload.speakers:
        document = {
            "segments": segments,
            "speakers": [
                {
                    "idx": speaker.idx,
                    "label": speaker.label,
                    "profile": str(speaker.profile_client_id)
                    if speaker.profile_client_id
                    else None,
                }
                for speaker in sorted(payload.speakers, key=lambda item: item.idx)
            ],
        }
    canonical = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_transcript(payload: MeetingTranscriptIn) -> None:
    """Order and size rules that a plain schema cannot express."""
    total_chars = 0
    previous_start = 0
    for segment in payload.segments:
        if segment.t_end_ms < segment.t_start_ms or segment.t_start_ms < previous_start:
            raise ApiError(
                "meeting_transcript_invalid",
                "زمان بخش‌های متن باید صعودی باشد؛ اپ را به‌روز کنید و متن را دوباره بفرستید",
            )
        previous_start = segment.t_start_ms
        total_chars += len(segment.text)
    if total_chars > get_settings().meeting_transcript_max_chars:
        raise ApiError(
            "meeting_transcript_invalid",
            "متن جلسه از سقف مجاز بزرگ‌تر است؛ جلسه‌های طولانی را در چند جلسه ضبط کنید",
        )


async def accept_transcript(
    session: AsyncSession, meeting: Meeting, payload: MeetingTranscriptIn
) -> TranscriptAccepted:
    """Store the on-device transcript of a text meeting, replacing any earlier upload.

    The caller holds the meeting row locked. The same text again is a replay, different text
    replaces the previous upload: before `finish` as the first text, and on a completed meeting
    as an edit made in the app (the caller then rebuilds the minutes). A meeting that is being
    processed refuses it, since the minutes job is reading the text.
    """
    if meeting.input_kind != "text":
        raise ApiError(
            "meeting_transcript_invalid",
            "این جلسه برای ارسال صدا شروع شده؛ در اپ جلسه‌ی جدید شروع کنید",
        )
    if meeting.status == "processing":
        raise ApiError(
            "meeting_closed",
            "جلسه در حال پردازش است؛ پس از پایان پردازش ویرایش متن را دوباره بفرستید",
        )
    if meeting.status not in ("receiving", "complete"):
        raise ApiError("meeting_closed", "این جلسه بسته شده است؛ جلسه‌ی جدید شروع کنید")
    validate_transcript(payload)
    digest = transcript_digest(payload)
    if meeting.transcript_sha256 == digest:
        return TranscriptAccepted(segments=len(payload.segments), sha256=digest, replay=True)
    await session.execute(
        delete(MeetingSegment).where(
            MeetingSegment.meeting_id == meeting.id, MeetingSegment.source == "device_asr"
        )
    )
    session.add_all(
        MeetingSegment(
            tenant_id=meeting.tenant_id,
            meeting_id=meeting.id,
            t_start_ms=segment.t_start_ms,
            t_end_ms=segment.t_end_ms,
            speaker_idx=segment.speaker,
            overlap=segment.overlap,
            speaker_confidence=segment.speaker_confidence,
            source="device_asr",
            text=segment.text.strip(),
        )
        for segment in payload.segments
        if segment.text.strip()
    )
    now = datetime.now(UTC)
    meeting.transcript_sha256 = digest
    meeting.transcript_received_at = now
    meeting.asr_identity = payload.asr_identity
    meeting.updated_at = now
    await session.flush()
    await _sync_speakers(session, meeting, payload)
    return TranscriptAccepted(segments=len(payload.segments), sha256=digest, replay=False)


async def _sync_speakers(
    session: AsyncSession, meeting: Meeting, payload: MeetingTranscriptIn
) -> None:
    """Record the names the app gave the speaker numbers, and the profile each one matched.

    An app that sends no speaker list leaves the existing rows alone. A row the panel has linked
    to a user keeps its label, so a re-sent transcript never undoes that rename.
    """
    if not payload.speakers:
        return
    wanted = {speaker.idx: speaker for speaker in payload.speakers}
    profiles = await speaker_profiles.resolve_profile_ids(
        session,
        tenant_id=meeting.tenant_id,
        user_id=meeting.owner_user_id,
        client_ids={s.profile_client_id for s in payload.speakers if s.profile_client_id},
    )
    totals: dict[int, int] = {}
    for segment in payload.segments:
        if segment.speaker is not None and segment.text.strip():
            totals[segment.speaker] = totals.get(segment.speaker, 0) + max(
                0, segment.t_end_ms - segment.t_start_ms
            )
    existing = {
        row.speaker_idx: row
        for row in (
            await session.execute(
                select(MeetingSpeaker).where(MeetingSpeaker.meeting_id == meeting.id)
            )
        )
        .scalars()
        .all()
    }
    for idx, speaker in wanted.items():
        profile_id = profiles.get(speaker.profile_client_id) if speaker.profile_client_id else None
        row = existing.get(idx)
        if row is None:
            session.add(
                MeetingSpeaker(
                    tenant_id=meeting.tenant_id,
                    meeting_id=meeting.id,
                    speaker_idx=idx,
                    label=speaker.label,
                    profile_id=profile_id,
                    total_ms=totals.get(idx, 0),
                )
            )
            continue
        if row.user_id is None:
            row.label = speaker.label
        row.profile_id = profile_id
        row.total_ms = totals.get(idx, 0)
    for idx, row in existing.items():
        if idx not in wanted and row.user_id is None:
            await session.delete(row)
    meeting.speaker_count = len(wanted)
    await session.flush()


async def transcript_end_ms(session: AsyncSession, meeting_id: UUID) -> int | None:
    return (
        await session.execute(
            select(func.max(MeetingSegment.t_end_ms)).where(MeetingSegment.meeting_id == meeting_id)
        )
    ).scalar_one_or_none()


def clamp_text_duration(requested_ms: int, transcript_end: int) -> int:
    """Billable length of a text meeting: what the app says, bounded by the text and a cap."""
    return min(max(requested_ms, transcript_end), get_settings().meeting_max_duration_ms)


async def prepare_text_finish(session: AsyncSession, meeting: Meeting, requested_ms: int) -> None:
    """Check the text is there and hold enough credit for the whole meeting before processing."""
    end_ms = await transcript_end_ms(session, meeting.id)
    if meeting.transcript_sha256 is None or end_ms is None:
        raise ApiError(
            "meeting_transcript_missing",
            "متن جلسه هنوز نرسیده است؛ در اپ «ارسال متن این جلسه» را بزنید",
        )
    duration_ms = clamp_text_duration(requested_ms, int(end_ms))
    tenant = await session.get(Tenant, meeting.tenant_id)
    if tenant is None:
        raise ApiError("unauthorized", "tenant not found")
    await _ensure_block(
        session,
        meeting=meeting,
        tenant=tenant,
        needed_seconds=math.ceil(duration_ms / 1000),
        whole_meeting=True,
    )
    meeting.duration_ms = duration_ms
    meeting.received_ms = duration_ms
