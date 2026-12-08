"""Separate logical audio retirement from retryable object-store deletion."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, nullcontext
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.config import get_settings
from app.db import control_session_scope, routable_tenant_ids, session_scope
from app.metrics import audio_cleanup_total
from app.models import (
    AudioDeletion,
    AudioObject,
    Call,
    Meeting,
    MeetingChunk,
    StorageReservation,
    Tenant,
)
from app.services.storage import Storage, get_storage

logger = logging.getLogger(__name__)
BATCH_SIZE = 25


def _lock_key(tenant_id: UUID) -> ColumnElement[int]:
    return func.hashtextextended(f"sedasanj-tenant-media:{tenant_id}", 0)


@asynccontextmanager
async def protect_tenant_media(tenant_id: UUID) -> AsyncIterator[None]:
    """Pin current tenant objects while a read snapshot is consumed."""
    async with control_session_scope() as session:
        await session.execute(select(func.pg_advisory_xact_lock_shared(_lock_key(tenant_id))))
        yield


@asynccontextmanager
async def try_media_cleanup(tenant_id: UUID) -> AsyncIterator[bool]:
    async with control_session_scope() as session:
        acquired = await session.scalar(
            select(func.pg_try_advisory_xact_lock(_lock_key(tenant_id)))
        )
        yield bool(acquired)


async def stream_audio(
    storage: Storage, audio: AudioObject, *, byte_range: tuple[int, int] | None = None
) -> AsyncIterator[bytes]:
    guard = (
        protect_tenant_media(audio.tenant_id)
        if get_settings().storage_pilot_enabled and audio.expires_at is None
        else nullcontext()
    )
    async with guard:
        async for block in storage.iter_chunks(audio.object_key, byte_range=byte_range):
            yield block


async def queue_delete(
    session: AsyncSession, tenant_id: UUID, bucket: str, key: str, size: int
) -> None:
    await session.execute(
        insert(AudioDeletion)
        .values(tenant_id=tenant_id, bucket=bucket, object_key=key, bytes=size)
        .on_conflict_do_nothing()
    )


async def keep_uploaded(session: AsyncSession, tenant_id: UUID, bucket: str, key: str) -> None:
    await session.execute(
        delete(AudioDeletion).where(
            AudioDeletion.tenant_id == tenant_id,
            AudioDeletion.bucket == bucket,
            AudioDeletion.object_key == key,
        )
    )


async def retire_audio(
    session: AsyncSession, audio: AudioObject, *, charge_pending: bool = True
) -> None:
    if audio.deleted_at is None:
        audio.deleted_at = datetime.now(UTC)
        await queue_delete(
            session,
            audio.tenant_id,
            audio.bucket,
            audio.object_key,
            audio.bytes if charge_pending else 0,
        )


async def stage_account_audio(session: AsyncSession, tenant_id: UUID, now: datetime) -> None:
    # Keep retired references and outstanding upload leases in the durable purge queue.
    safe_at = now + timedelta(seconds=get_settings().audio_presign_ttl_seconds + 60)
    rows = (
        select(
            AudioObject.bucket,
            AudioObject.object_key,
            AudioObject.bytes,
            literal(safe_at).label("safe_at"),
        )
        .where(AudioObject.tenant_id == tenant_id)
        .union_all(
            select(
                StorageReservation.bucket,
                StorageReservation.object_key,
                StorageReservation.bytes,
                func.greatest(StorageReservation.expires_at, safe_at),
            ).where(StorageReservation.tenant_id == tenant_id)
        )
        .subquery()
    )
    query = insert(AudioDeletion).from_select(
        ("tenant_id", "bucket", "object_key", "bytes", "due_at"),
        select(
            literal(tenant_id),
            rows.c.bucket,
            rows.c.object_key,
            func.max(rows.c.bytes),
            func.max(rows.c.safe_at),
        ).group_by(rows.c.bucket, rows.c.object_key),
    )
    await session.execute(
        query.on_conflict_do_update(
            index_elements=[
                AudioDeletion.tenant_id,
                AudioDeletion.bucket,
                AudioDeletion.object_key,
            ],
            set_={"due_at": func.greatest(AudioDeletion.due_at, query.excluded.due_at)},
        )
    )
    await session.execute(
        update(AudioObject)
        .where(AudioObject.tenant_id == tenant_id, AudioObject.deleted_at.is_(None))
        .values(deleted_at=now)
    )
    await session.execute(
        delete(StorageReservation).where(StorageReservation.tenant_id == tenant_id)
    )


async def purge_closed_account_audio(tenant_id: UUID) -> tuple[int, bool]:
    async with try_media_cleanup(tenant_id) as acquired:
        if not acquired:
            return 0, False
        async with session_scope(tenant_id, closed_personal_media=True) as session:
            removed = await _purge_batch(session, tenant_id)
            pending = await session.scalar(
                select(
                    select(AudioDeletion.tenant_id)
                    .where(AudioDeletion.tenant_id == tenant_id)
                    .exists()
                )
            )
        # A routed account may still have queued objects in the former shared database.
        async with control_session_scope() as control:
            removed += await _purge_batch(control, tenant_id)
            pending_shared = await control.scalar(
                select(
                    select(AudioDeletion.tenant_id)
                    .where(AudioDeletion.tenant_id == tenant_id)
                    .exists()
                )
            )
        return removed, not (pending or pending_shared)


def has_audio_reference(
    tenant_id: UUID, *, other_than_meeting: UUID | None = None
) -> ColumnElement[bool]:
    calls = select(Call.id).where(Call.tenant_id == tenant_id, Call.audio_id == AudioObject.id)
    meetings = select(Meeting.id).where(
        Meeting.tenant_id == tenant_id, Meeting.audio_id == AudioObject.id
    )
    chunks = select(MeetingChunk.id).where(
        MeetingChunk.tenant_id == tenant_id, MeetingChunk.audio_id == AudioObject.id
    )
    if other_than_meeting is not None:
        meetings = meetings.where(Meeting.id != other_than_meeting)
        chunks = chunks.where(MeetingChunk.meeting_id != other_than_meeting)
    return (
        calls.correlate(AudioObject).exists()
        | meetings.correlate(AudioObject).exists()
        | chunks.correlate(AudioObject).exists()
    )


async def purge_tenant(tenant_id: UUID) -> int:
    async with try_media_cleanup(tenant_id) as acquired:
        if not acquired:
            return 0
        async with session_scope(tenant_id) as session:
            state = await session.scalar(select(Tenant.status).where(Tenant.id == tenant_id))
            if state == "deleted":
                return 0
            return await _purge_batch(session, tenant_id)


async def _purge_batch(session: AsyncSession, tenant_id: UUID) -> int:
    now = datetime.now(UTC)
    storage = get_storage()
    rows = await session.scalars(
        select(AudioDeletion)
        # due_at defaults to the database clock, so compare with the database clock too: the app
        # host's clock may be a little behind and would hide a just-queued deletion.
        .where(AudioDeletion.tenant_id == tenant_id, AudioDeletion.due_at <= func.now())
        .order_by(AudioDeletion.due_at, AudioDeletion.object_key)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    removed = 0
    for row in rows:
        still_live = await session.scalar(
            select(
                select(AudioObject.id)
                .where(
                    AudioObject.tenant_id == tenant_id,
                    AudioObject.bucket == row.bucket,
                    AudioObject.object_key == row.object_key,
                    AudioObject.deleted_at.is_(None),
                )
                .exists()
            )
        )
        if still_live:
            await session.delete(row)
            continue
        if row.bucket != storage.bucket or not row.object_key.startswith(f"{tenant_id}/"):
            row.due_at = now + timedelta(days=1)
            audio_cleanup_total.labels(result="invalid_location").inc()
            continue
        try:
            await storage.delete(row.object_key)
        except Exception:
            row.attempts += 1
            row.due_at = now + timedelta(minutes=2 ** min(row.attempts, 8))
            audio_cleanup_total.labels(result="storage_error").inc()
            continue
        await session.delete(row)
        removed += 1
    return removed


async def purge_audio_deletions() -> int:
    removed = 0
    for tenant_id in await routable_tenant_ids():
        try:
            removed += await purge_tenant(tenant_id)
        except Exception:
            audio_cleanup_total.labels(result="database_error").inc()
            logger.warning("Audio cleanup failed; check tenant database access")
    audio_cleanup_total.labels(result="deleted").inc(removed)
    return removed
