"""Compare a bounded account inventory with the object store without changing either."""

from __future__ import annotations

import asyncio
import logging
from contextlib import aclosing
from datetime import UTC, datetime, timedelta
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, literal, select, text

from app.db import session_scope
from app.errors import ApiError
from app.models import AudioDeletion, AudioObject, StorageReservation, Tenant
from app.services.storage import get_storage

logger = logging.getLogger(__name__)
MAX_KEYS = 10_000
MAX_SECONDS = 15
RECENT_OBJECT = timedelta(hours=4)


class Reconciliation(BaseModel):
    measured_at: datetime
    complete: bool
    stable: bool
    expected: int = 0
    missing: int = 0
    wrong_size: int = 0
    unexpected: int = 0
    invalid_location: int = 0
    conflicting_reference: int = 0
    recent_untracked: int = 0


async def _references(tenant_id: UUID) -> dict[tuple[str, str], tuple[int, int] | None] | None:
    async with session_scope(tenant_id, repeatable_read=True) as session:
        await session.execute(text("SET LOCAL statement_timeout = '4s'"))
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None or tenant.status == "deleted":
            raise ApiError("not_found", "حساب فعال را از فهرست دوباره انتخاب کنید.")
        live = select(
            AudioObject.bucket, AudioObject.object_key, AudioObject.bytes.label("size")
        ).where(AudioObject.tenant_id == tenant_id, AudioObject.deleted_at.is_(None))
        # A tracked retirement or lease may still own an object even without a live pointer.
        tracked = live.union_all(
            select(AudioObject.bucket, AudioObject.object_key, literal(None)).where(
                AudioObject.tenant_id == tenant_id, AudioObject.deleted_at.is_not(None)
            ),
            select(AudioDeletion.bucket, AudioDeletion.object_key, literal(None)).where(
                AudioDeletion.tenant_id == tenant_id
            ),
            select(StorageReservation.bucket, StorageReservation.object_key, literal(None)).where(
                StorageReservation.tenant_id == tenant_id
            ),
        ).subquery()
        rows = (
            await session.execute(
                select(
                    tracked.c.bucket,
                    tracked.c.object_key,
                    func.min(tracked.c.size),
                    func.max(tracked.c.size),
                )
                .group_by(tracked.c.bucket, tracked.c.object_key)
                .limit(MAX_KEYS + 1)
            )
        ).all()
        if len(rows) > MAX_KEYS:
            return None
        return {(bucket, key): (lo, hi) if lo is not None else None for bucket, key, lo, hi in rows}


async def reconcile(tenant_id: UUID) -> Reconciliation:
    now = datetime.now(UTC)
    empty = Reconciliation(measured_at=now, complete=False, stable=False)
    try:
        async with asyncio.timeout(MAX_SECONDS):
            refs = await _references(tenant_id)
            if refs is None:
                return empty
            storage = get_storage()
            prefix = f"{tenant_id}/"
            objects: dict[str, tuple[int, datetime]] = {}
            async with aclosing(storage.iter_objects(prefix)) as listing:
                async for key, size, modified in listing:
                    if len(objects) == MAX_KEYS:
                        return empty
                    objects[key] = (size, modified)
            if refs != await _references(tenant_id):
                return empty.model_copy(update={"complete": True})
    except ApiError:
        raise
    except Exception as exc:
        logger.warning(
            "Storage inventory comparison unavailable",
            extra={
                "extra_fields": {
                    "code": "storage_accounting_unavailable",
                    "tenant_id": str(tenant_id),
                    "error_type": type(exc).__name__,
                }
            },
        )
        raise ApiError(
            "storage_accounting_unavailable",
            "تطبیق انبار و دیتابیس انجام نشد. دسترسی هر دو را بررسی و دوباره تلاش کنید.",
            retryable=True,
            retry_after=30,
        ) from None

    report = Reconciliation(measured_at=now, complete=True, stable=True)
    for (bucket, key), sizes in refs.items():
        if sizes is None:
            continue
        report.expected += 1
        lo, hi = sizes
        if bucket != storage.bucket or not key.startswith(prefix):
            report.invalid_location += 1
        elif key not in objects:
            report.missing += 1
        elif lo != hi:
            report.conflicting_reference += 1
        elif objects[key][0] != hi:
            report.wrong_size += 1
    for key, (_, modified) in objects.items():
        if (storage.bucket, key) not in refs:
            if modified > now - RECENT_OBJECT:
                report.recent_untracked += 1
            else:
                report.unexpected += 1
    return report
