"""Tenant-local admission leases and immutable retention dates for accepted audio."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope
from app.errors import ApiError
from app.models import (
    AudioDeletion,
    AudioObject,
    StorageManagedAudio,
    StorageReservation,
    StorageRollout,
    StorageTerm,
)
from app.services import audio_lifecycle, storage_gifts, storage_plans

logger = logging.getLogger(__name__)
LEASE_TTL = timedelta(hours=4)


@dataclass(frozen=True)
class Admission:
    plan_version_id: UUID | None
    due_at: datetime | None
    gift_revision: int | None = None

    @classmethod
    def from_audio(cls, record: StorageManagedAudio | None) -> Admission:
        if record is None:
            return cls(None, None)
        return cls(record.plan_version_id, record.due_at, record.gift_revision)


def deletion_time(accepted_at: datetime, days: int, minute: int, timezone: str) -> datetime:
    try:
        zone = ZoneInfo(timezone)
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("Asia/Tehran")
    earliest = accepted_at.astimezone(UTC) + timedelta(days=days)
    local_day = earliest.astimezone(zone).date()
    scheduled = datetime.combine(local_day, time(*divmod(minute, 60)))
    for day_offset in range(3):
        local = scheduled + timedelta(days=day_offset)
        for _ in range(1441):
            candidate = local.replace(tzinfo=zone, fold=0).astimezone(UTC)
            if candidate.astimezone(zone).replace(tzinfo=None) == local:
                if candidate >= earliest:
                    return candidate
                break
            local += timedelta(minutes=1)
    raise ValueError("could not resolve storage deletion time")


async def rollout(session: AsyncSession, tenant_id: UUID) -> StorageRollout | None:
    return (
        await session.get(StorageRollout, tenant_id)
        if get_settings().storage_pilot_enabled
        else None
    )


async def effective_capacity(session: AsyncSession, policy: StorageRollout, now: datetime) -> int:
    grace_deadline = now - storage_plans.GRACE
    paid = await session.scalar(
        select(func.max(StorageTerm.capacity_bytes)).where(
            StorageTerm.tenant_id == policy.tenant_id,
            StorageTerm.starts_at <= now,
            StorageTerm.ends_at > grace_deadline,
            or_(StorageTerm.revoked_at.is_(None), StorageTerm.revoked_at > grace_deadline),
            or_(StorageTerm.revoked_at.is_(None), StorageTerm.revoked_at > StorageTerm.starts_at),
        )
    )
    return effective_gift(policy, now) + int(paid or 0)


def effective_gift(policy: StorageRollout, now: datetime) -> int:
    if (
        policy.gift_effective_at
        and now >= policy.gift_effective_at
        and policy.pending_gift_bytes is not None
    ):
        return policy.pending_gift_bytes
    return policy.gift_bytes


def reconcile_gift(
    policy: StorageRollout, gifts: storage_gifts.StorageGifts, product: str, now: datetime
) -> bool:
    if gifts.revision <= max(policy.gift_revision, policy.pending_gift_revision or 0):
        return False
    current = effective_gift(policy, now)
    target = gifts.bytes_for(product)
    if target < current:
        policy.gift_bytes = current
        if target != policy.pending_gift_bytes:
            policy.gift_effective_at = now + storage_plans.GRACE
        policy.pending_gift_bytes = target
        policy.pending_gift_revision = gifts.revision
    else:
        policy.gift_bytes, policy.gift_revision = target, gifts.revision
        policy.pending_gift_bytes = policy.pending_gift_revision = policy.gift_effective_at = None
    return True


async def usage_bytes(session: AsyncSession, tenant_id: UUID) -> tuple[int, int, int]:
    live = (
        select(
            AudioObject.bucket, AudioObject.object_key, func.max(AudioObject.bytes).label("bytes")
        )
        .where(AudioObject.tenant_id == tenant_id, AudioObject.deleted_at.is_(None))
        .group_by(AudioObject.bucket, AudioObject.object_key)
        .subquery()
    )
    live_bytes = select(func.coalesce(func.sum(live.c.bytes), 0)).scalar_subquery()
    live_key = (
        select(AudioObject.id)
        .where(
            AudioObject.tenant_id == tenant_id,
            AudioObject.bucket == AudioDeletion.bucket,
            AudioObject.object_key == AudioDeletion.object_key,
            AudioObject.deleted_at.is_(None),
        )
        .exists()
    )
    legacy_pending = select(
        AudioDeletion.bucket, AudioDeletion.object_key, AudioDeletion.bytes
    ).where(AudioDeletion.tenant_id == tenant_id, ~live_key)
    matching_live = AudioObject.__table__.alias("matching_live")
    managed_pending = (
        select(AudioObject.bucket, AudioObject.object_key, AudioObject.bytes)
        .join(StorageManagedAudio, StorageManagedAudio.audio_id == AudioObject.id)
        .where(
            StorageManagedAudio.tenant_id == tenant_id,
            AudioObject.tenant_id == tenant_id,
            StorageManagedAudio.queued_at.is_not(None),
            StorageManagedAudio.purged_at.is_(None),
            ~select(matching_live.c.id)
            .where(
                matching_live.c.tenant_id == tenant_id,
                matching_live.c.bucket == AudioObject.bucket,
                matching_live.c.object_key == AudioObject.object_key,
                matching_live.c.deleted_at.is_(None),
            )
            .exists(),
        )
    )
    queued = legacy_pending.union_all(managed_pending).subquery()
    unique_pending = (
        select(func.max(queued.c.bytes).label("bytes"))
        .group_by(queued.c.bucket, queued.c.object_key)
        .subquery()
    )
    pending = select(func.coalesce(func.sum(unique_pending.c.bytes), 0)).scalar_subquery()
    reserved = (
        select(func.coalesce(func.sum(StorageReservation.bytes), 0))
        .where(StorageReservation.tenant_id == tenant_id)
        .scalar_subquery()
    )
    row = (await session.execute(select(live_bytes, pending, reserved))).one()
    return int(row[0]), int(row[1]), int(row[2])


async def reserve(
    session: AsyncSession,
    tenant_id: UUID,
    *,
    key: str,
    bucket: str,
    size: int,
    timezone: str,
    product: str = "sedasanj",
) -> Admission | None:
    policy = await rollout(session, tenant_id)
    if policy is None:
        return None
    await session.execute(text("SET LOCAL statement_timeout = '4s'"))
    await storage_plans.lock(session, tenant_id)
    await session.refresh(policy)
    if not (policy.enforce or policy.retention):
        return None
    now = datetime.now(UTC)
    if policy.enforce:
        capacity = await effective_capacity(session, policy, now)
        used = sum(await usage_bytes(session, tenant_id))
        if used + size > capacity:
            logger.info(
                "Storage admission paused at capacity",
                extra={
                    "extra_fields": {
                        "event": "storage.reserve_rejected",
                        "code": "storage_quota_exceeded",
                        "tenant_id": str(tenant_id),
                        "requested_bytes": size,
                        "used_bytes": used,
                        "capacity_bytes": capacity,
                    }
                },
            )
            raise ApiError(
                "storage_quota_exceeded",
                "فضای ابری برای این فایل کافی نیست. فایل را نگه دارید و "
                "فضا آزاد کنید یا پلن بخرید.",
                retryable=True,
                extra={"requested_bytes": size, "remaining_bytes": max(capacity - used, 0)},
            )
    term = await storage_plans.active_term(session, tenant_id, now) if policy.retention else None
    due_at, gift_revision = None, None
    if term is not None and term.retention_days is not None and term.delete_minute is not None:
        due_at = deletion_time(now, term.retention_days, term.delete_minute, timezone)
    elif term is None and policy.retention:
        async with control_session_scope() as control:
            gifts = await storage_gifts.load(control)
        if (retention := gifts.retention_for(product)) is not None:
            due_at = deletion_time(now, retention.days, retention.minute, timezone)
            gift_revision = gifts.revision
    session.add(
        StorageReservation(
            tenant_id=tenant_id,
            object_key=key,
            bucket=bucket,
            bytes=size,
            expires_at=now + LEASE_TTL,
        )
    )
    return Admission(term.plan_version_id if term else None, due_at, gift_revision)


def attach_policy(session: AsyncSession, audio: AudioObject, admitted: Admission) -> None:
    if admitted.plan_version_id is not None or admitted.gift_revision is not None:
        audio.expires_at = None
        session.add(
            StorageManagedAudio(
                audio_id=audio.id,
                tenant_id=audio.tenant_id,
                plan_version_id=admitted.plan_version_id,
                gift_revision=admitted.gift_revision,
                due_at=admitted.due_at,
            )
        )


async def commit(session: AsyncSession, audio: AudioObject, admitted: Admission | None) -> None:
    if admitted is None:
        return
    lease = await session.get(
        StorageReservation, (audio.tenant_id, audio.object_key), with_for_update=True
    )
    if lease is None:
        raise ApiError(
            "database_unavailable", "رزرو فضا منقضی شد. فایل را دوباره ارسال کنید.", retryable=True
        )
    attach_policy(session, audio, admitted)
    await session.delete(lease)


async def discard(session: AsyncSession, tenant_id: UUID, key: str) -> None:
    lease = await session.get(StorageReservation, (tenant_id, key), with_for_update=True)
    if lease is None:
        return
    await audio_lifecycle.queue_delete(session, tenant_id, lease.bucket, key, lease.bytes)
    await session.delete(lease)


async def release_expired(session: AsyncSession, tenant_id: UUID) -> int:
    keys = list(
        await session.scalars(
            select(StorageReservation.object_key)
            .where(
                StorageReservation.tenant_id == tenant_id,
                StorageReservation.expires_at <= func.now(),
            )
            .order_by(StorageReservation.expires_at)
            .limit(100)
            .with_for_update(skip_locked=True)
        )
    )
    for key in keys:
        await discard(session, tenant_id, key)
    return len(keys)


async def release_import(session: AsyncSession, tenant_id: UUID, key: str) -> None:
    await session.execute(
        delete(StorageReservation).where(
            StorageReservation.tenant_id == tenant_id, StorageReservation.object_key == key
        )
    )
