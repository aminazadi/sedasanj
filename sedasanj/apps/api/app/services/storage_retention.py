"""Preview and purge storage-plan audio using a queue separate from legacy retention."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Select, Text, and_, func, literal, or_, select
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement

from app.config import get_settings
from app.db import routable_tenant_ids, session_scope
from app.errors import ApiError
from app.models import (
    AnalysisRun,
    AudioDeletion,
    AudioObject,
    Call,
    Job,
    Meeting,
    MeetingChunk,
    StorageManagedAudio,
    StorageRollout,
)
from app.services import audio_lifecycle, storage_admission, storage_plans
from app.services.storage import get_storage

logger = logging.getLogger(__name__)
BATCH_SIZE = 15


class PendingDeletion(BaseModel):
    audio_id: UUID
    bytes: int
    queued_at: datetime
    next_attempt_at: datetime | None
    attempts: int
    queued_by_rotation: bool | None
    paused: bool


async def pending_deletions(session: AsyncSession, tenant_id: UUID) -> list[PendingDeletion]:
    policy = await storage_admission.rollout(session, tenant_id)
    deletion_enabled = bool(
        policy and policy.delete_enabled and get_settings().storage_automatic_delete_enabled
    )
    rotation = bool(deletion_enabled and policy and policy.rotation)
    retention = bool(deletion_enabled and policy and policy.retention)
    enabled_origins = {
        origin
        for origin, enabled in (
            (True, rotation),
            (False, retention),
            (None, rotation and retention),
        )
        if enabled
    }
    rows = (
        await session.execute(
            select(StorageManagedAudio, AudioObject.bytes)
            .join(AudioObject, AudioObject.id == StorageManagedAudio.audio_id)
            .where(
                StorageManagedAudio.tenant_id == tenant_id,
                StorageManagedAudio.queued_at.is_not(None),
                StorageManagedAudio.purged_at.is_(None),
                AudioObject.tenant_id == tenant_id,
                AudioObject.deleted_at.is_not(None),
            )
            .order_by(
                StorageManagedAudio.attempts.desc(),
                StorageManagedAudio.queued_at,
                StorageManagedAudio.audio_id,
            )
            .limit(50)
        )
    ).all()
    return [
        PendingDeletion(
            audio_id=row.audio_id,
            bytes=size,
            queued_at=row.queued_at,
            next_attempt_at=row.next_attempt_at,
            attempts=row.attempts,
            queued_by_rotation=row.queued_by_rotation,
            paused=row.queued_by_rotation not in enabled_origins,
        )
        for row, size in rows
        if row.queued_at is not None
    ]


async def cancel_pending(session: AsyncSession, tenant_id: UUID, audio_id: UUID) -> None:
    """Cancel an unprocessed retention deletion while the caller owns the media lock."""
    result = (
        await session.execute(
            select(StorageManagedAudio, AudioObject)
            .join(AudioObject, AudioObject.id == StorageManagedAudio.audio_id)
            .where(
                StorageManagedAudio.audio_id == audio_id,
                StorageManagedAudio.tenant_id == tenant_id,
                StorageManagedAudio.queued_at == AudioObject.deleted_at,
                StorageManagedAudio.purged_at.is_(None),
                AudioObject.tenant_id == tenant_id,
                audio_lifecycle.has_audio_reference(tenant_id),
            )
            .with_for_update()
        )
    ).one_or_none()
    message = "این فایل دیگر قابل بازگردانی از صف نیست. وضعیت فایل یا نسخهٔ پشتیبان را بررسی کنید."
    if result is None:
        raise ApiError("storage_plan_conflict", message)
    record, audio = result
    store = get_storage()
    if audio.bucket != store.bucket or not audio.object_key.startswith(f"{tenant_id}/"):
        raise ApiError("storage_plan_conflict", message)
    if await session.get(AudioDeletion, (tenant_id, audio.bucket, audio.object_key)) is not None:
        raise ApiError("storage_plan_conflict", message)
    try:
        exists = await store.exists(audio.object_key)
    except Exception:
        raise ApiError(
            "storage_accounting_unavailable",
            "موجودبودن فایل تأیید نشد. دسترسی انبار را بررسی و دوباره تلاش کنید.",
            retryable=True,
            retry_after=30,
        ) from None
    if not exists:
        raise ApiError("storage_plan_conflict", message)
    audio.deleted_at = record.queued_at = record.next_attempt_at = record.due_at = None
    record.attempts = 0
    record.rotation_exempt = True
    record.queued_by_rotation = None


def _idle_audio(tenant_id: UUID) -> ColumnElement[bool]:
    busy_call = (
        select(Call.id)
        .where(
            Call.tenant_id == tenant_id,
            Call.audio_id == AudioObject.id,
            Call.status.not_in(("complete", "no_speech", "failed_terminal", "canceled", "missed")),
        )
        .exists()
    )
    busy_job = (
        select(Job.id)
        .join(Call, Call.id == Job.call_id)
        .where(
            Job.tenant_id == tenant_id,
            Call.audio_id == AudioObject.id,
            Job.status.not_in(("succeeded", "failed_terminal", "canceled")),
        )
        .exists()
    )
    busy_analysis = (
        select(AnalysisRun.id)
        .join(Call, Call.id == AnalysisRun.call_id)
        .where(
            AnalysisRun.tenant_id == tenant_id,
            Call.audio_id == AudioObject.id,
            AnalysisRun.status.in_(("queued", "running")),
        )
        .exists()
    )
    busy_meeting = (
        select(Meeting.id)
        .where(
            Meeting.tenant_id == tenant_id,
            Meeting.audio_id == AudioObject.id,
            Meeting.status.in_(("receiving", "processing", "failed_retryable")),
        )
        .exists()
    )
    busy_chunk = (
        select(MeetingChunk.id)
        .join(Meeting, Meeting.id == MeetingChunk.meeting_id)
        .where(
            MeetingChunk.tenant_id == tenant_id,
            MeetingChunk.audio_id == AudioObject.id,
            or_(
                Meeting.status.in_(("receiving", "processing", "failed_retryable")),
                and_(
                    Meeting.status == "complete",
                    Meeting.input_kind == "text",
                    Meeting.audio_id.is_(None),
                    MeetingChunk.seq < Meeting.total_chunks,
                ),
            ),
        )
        .exists()
    )
    return and_(~busy_call, ~busy_job, ~busy_analysis, ~busy_meeting, ~busy_chunk)


def _due(tenant_id: UUID, now: datetime) -> Select[tuple[StorageManagedAudio, AudioObject]]:
    return (
        select(StorageManagedAudio, AudioObject)
        .join(AudioObject, AudioObject.id == StorageManagedAudio.audio_id)
        .where(
            StorageManagedAudio.tenant_id == tenant_id,
            AudioObject.tenant_id == tenant_id,
            StorageManagedAudio.due_at <= now,
            StorageManagedAudio.queued_at.is_(None),
            AudioObject.deleted_at.is_(None),
            _idle_audio(tenant_id),
        )
    )


async def preview(session: AsyncSession, tenant_id: UUID) -> dict[str, int | str]:
    candidates = (
        _due(tenant_id, datetime.now(UTC))
        .with_only_columns(
            AudioObject.bucket,
            AudioObject.object_key,
            func.max(AudioObject.bytes).label("bytes"),
            func.string_agg(
                AudioObject.id.cast(Text), aggregate_order_by(literal(","), AudioObject.id)
            ).label("references"),
        )
        .group_by(AudioObject.bucket, AudioObject.object_key)
        .subquery()
    )
    snapshot = func.jsonb_build_array(
        candidates.c.bucket, candidates.c.object_key, candidates.c.bytes, candidates.c.references
    ).cast(Text)
    digest = func.sha256(
        func.convert_to(
            func.coalesce(
                func.string_agg(
                    snapshot,
                    aggregate_order_by(literal("\n"), candidates.c.bucket, candidates.c.object_key),
                ),
                "",
            ),
            "UTF8",
        )
    )
    count, size, fingerprint = (
        await session.execute(
            select(
                func.count(),
                func.coalesce(func.sum(candidates.c.bytes), 0),
                func.encode(digest, "hex"),
            )
        )
    ).one()
    return {"files": int(count), "bytes": int(size), "fingerprint": str(fingerprint)}


async def _rotation_candidates(
    session: AsyncSession, tenant_id: UUID, capacity: int, *, lock: bool = False
) -> list[tuple[AudioObject, StorageManagedAudio | None]]:
    live, _, _ = await storage_admission.usage_bytes(session, tenant_id)
    if live == 0 or live < capacity:
        return []
    needed = live - max(capacity - 1, 0)
    peer = aliased(AudioObject)
    shared = (
        select(peer.id)
        .where(
            peer.tenant_id == tenant_id,
            peer.bucket == AudioObject.bucket,
            peer.object_key == AudioObject.object_key,
            peer.id != AudioObject.id,
            peer.deleted_at.is_(None),
        )
        .exists()
    )
    store = get_storage()
    query = (
        select(AudioObject, StorageManagedAudio)
        .outerjoin(StorageManagedAudio, StorageManagedAudio.audio_id == AudioObject.id)
        .where(
            AudioObject.tenant_id == tenant_id,
            AudioObject.deleted_at.is_(None),
            AudioObject.bucket == store.bucket,
            AudioObject.object_key.startswith(f"{tenant_id}/"),
            AudioObject.bytes > 0,
            ~shared,
            _idle_audio(tenant_id),
            or_(
                StorageManagedAudio.audio_id.is_(None),
                StorageManagedAudio.rotation_exempt.is_(False),
            ),
        )
        .order_by(AudioObject.created_at, AudioObject.id)
        .limit(BATCH_SIZE)
    )
    if lock:
        query = query.with_for_update(of=AudioObject, skip_locked=True)
    rows = (await session.execute(query)).all()
    if lock and rows:
        # A retry may have scheduled work while this selection was taking its audio locks.
        idle_ids = set(
            await session.scalars(
                select(AudioObject.id).where(
                    AudioObject.tenant_id == tenant_id,
                    AudioObject.id.in_([audio.id for audio, _ in rows]),
                    _idle_audio(tenant_id),
                )
            )
        )
        rows = [row for row in rows if row[0].id in idle_ids]
    candidates: list[tuple[AudioObject, StorageManagedAudio | None]] = []
    for audio, record in rows:
        candidates.append((audio, record))
        needed -= audio.bytes
        if needed <= 0:
            break
    return candidates


async def preview_rotation(
    session: AsyncSession, tenant_id: UUID, capacity: int
) -> dict[str, int | str]:
    rows = await _rotation_candidates(session, tenant_id, capacity)
    keys = ";".join(f"{audio.id}:{audio.bytes}" for audio, _ in rows)
    signature = sha256(f"{capacity};{keys}".encode())
    return {
        "files": len(rows),
        "bytes": sum(audio.bytes for audio, _ in rows),
        "fingerprint": signature.hexdigest(),
    }


async def sweep_account(tenant_id: UUID) -> tuple[int, int]:
    settings = get_settings()
    async with audio_lifecycle.try_media_cleanup(tenant_id) as acquired:
        if not acquired:
            return 0, 0
        async with session_scope(tenant_id) as session:
            policy = await storage_admission.rollout(session, tenant_id)
            if policy is None:
                return 0, 0
            await storage_plans.lock(session, tenant_id)
            await session.refresh(policy)
            await storage_admission.release_expired(session, tenant_id)
            if not (settings.storage_automatic_delete_enabled and policy.delete_enabled):
                return 0, 0
            now = datetime.now(UTC)
            # Give already issued playback URLs their full lifetime before physical deletion.
            wait = timedelta(seconds=settings.audio_presign_ttl_seconds + 60)
            rotated = 0
            if policy.rotation:
                capacity = await storage_admission.effective_capacity(session, policy, now)
                for audio, record in await _rotation_candidates(
                    session, tenant_id, capacity, lock=True
                ):
                    if record is None:
                        record = StorageManagedAudio(
                            audio_id=audio.id,
                            tenant_id=tenant_id,
                            gift_revision=policy.gift_revision,
                        )
                        session.add(record)
                    audio.expires_at = None
                    record.queued_at = audio.deleted_at = now
                    record.queued_by_rotation = True
                    record.next_attempt_at = now + wait
                    rotated += 1
                await session.flush()
            staged = 0
            if policy.retention and rotated < BATCH_SIZE:
                rows = (
                    await session.execute(
                        _due(tenant_id, now)
                        .order_by(StorageManagedAudio.due_at, StorageManagedAudio.audio_id)
                        .limit(BATCH_SIZE - rotated)
                        .with_for_update(skip_locked=True)
                    )
                ).all()
                for record, audio in rows:
                    record.queued_at = audio.deleted_at = now
                    record.queued_by_rotation = False
                    record.next_attempt_at = now + wait
                staged = len(rows)
            await session.flush()
        if rotated:
            logger.info(
                "Storage rotation queued oldest idle audio",
                extra={
                    "extra_fields": {
                        "event": "storage.rotation_queued",
                        "tenant_id": str(tenant_id),
                        "files": rotated,
                    }
                },
            )
        async with session_scope(tenant_id) as session:
            # A pause can only be committed after this already-started batch finishes.
            policy = await session.get(StorageRollout, tenant_id, with_for_update={"read": True})
            deleted = (
                await _purge(
                    session, tenant_id, now, retention=policy.retention, rotation=policy.rotation
                )
                if policy and policy.delete_enabled
                else 0
            )
        return rotated + staged, deleted


async def _purge(
    session: AsyncSession,
    tenant_id: UUID,
    now: datetime,
    *,
    retention: bool,
    rotation: bool,
) -> int:
    if not (retention or rotation):
        return 0
    enabled_origin = (
        literal(True)
        if retention and rotation
        else StorageManagedAudio.queued_by_rotation.is_(rotation)
    )
    query = (
        select(StorageManagedAudio, AudioObject)
        .join(AudioObject, AudioObject.id == StorageManagedAudio.audio_id)
        .where(
            StorageManagedAudio.tenant_id == tenant_id,
            AudioObject.tenant_id == tenant_id,
            StorageManagedAudio.next_attempt_at <= now,
            StorageManagedAudio.purged_at.is_(None),
            enabled_origin,
            AudioObject.deleted_at.is_not(None),
            _idle_audio(tenant_id),
        )
        .order_by(StorageManagedAudio.next_attempt_at, StorageManagedAudio.audio_id)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    storage = get_storage()
    deleted = 0
    for record, audio in (await session.execute(query)).all():
        live = await session.scalar(
            select(AudioObject.id)
            .where(
                AudioObject.tenant_id == tenant_id,
                AudioObject.bucket == audio.bucket,
                AudioObject.object_key == audio.object_key,
                AudioObject.deleted_at.is_(None),
            )
            .limit(1)
        )
        if live is not None:
            record.next_attempt_at = now + timedelta(hours=1)
            continue
        if audio.bucket != storage.bucket or not audio.object_key.startswith(f"{tenant_id}/"):
            record.next_attempt_at = now + timedelta(days=1)
            logger.error(
                "Storage cleanup refused a mismatched object",
                extra={
                    "extra_fields": {
                        "code": "storage_cleanup_invalid_location",
                        "event": "storage.delete_failed",
                        "tenant_id": str(tenant_id),
                        "audio_id": str(audio.id),
                    }
                },
            )
            continue
        try:
            await storage.delete(audio.object_key)
        except Exception as exc:
            record.attempts += 1
            record.next_attempt_at = now + timedelta(minutes=2 ** min(record.attempts, 8))
            logger.warning(
                "Storage object deletion failed",
                extra={
                    "extra_fields": {
                        "code": "storage_cleanup_failed",
                        "event": "storage.delete_failed",
                        "tenant_id": str(tenant_id),
                        "audio_id": str(audio.id),
                        "attempt": record.attempts,
                        "error_type": type(exc).__name__,
                    }
                },
            )
            continue
        record.purged_at, record.next_attempt_at = now, None
        deleted += 1
    return deleted


async def sweep() -> tuple[int, int]:
    if not get_settings().storage_pilot_enabled:
        return 0, 0
    queued, removed = 0, 0
    for tenant_id in await routable_tenant_ids():
        try:
            staged, deleted = await sweep_account(tenant_id)
        except Exception as exc:
            logger.warning(
                "Storage retention could not access account state",
                extra={
                    "extra_fields": {
                        "code": "database_unavailable",
                        "event": "storage.retention_failed",
                        "tenant_id": str(tenant_id),
                        "error_type": type(exc).__name__,
                    }
                },
            )
            continue
        queued += staged
        removed += deleted
    return queued, removed
