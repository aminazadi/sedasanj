"""Fleet-wide LLM admission, including workers routed to isolated tenant databases."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, or_, select, text, update

from app.db import control_session_scope
from app.models import AnalysisCapacityLease, Tenant

logger = logging.getLogger(__name__)

ADMISSION_LOCK = 916228012
LEASE_DURATION = timedelta(minutes=40)
RENEWAL_WINDOW = timedelta(minutes=10)


async def acquire(job_id: UUID, tenant_id: UUID, owner: UUID, limit: int) -> bool:
    async with control_session_scope() as session:
        await session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": ADMISSION_LOCK})
        now = datetime.now(UTC)
        await session.execute(
            delete(AnalysisCapacityLease).where(
                or_(
                    AnalysisCapacityLease.expires_at <= now,
                    AnalysisCapacityLease.tenant_id.in_(
                        select(Tenant.id).where(Tenant.status != "active")
                    ),
                )
            )
        )
        current = await session.get(AnalysisCapacityLease, job_id)
        running = await session.scalar(
            select(func.count())
            .select_from(AnalysisCapacityLease)
            .where(AnalysisCapacityLease.job_id != job_id)
        )
        if (running or 0) >= limit:
            return False
        if current is None:
            session.add(
                AnalysisCapacityLease(
                    job_id=job_id,
                    tenant_id=tenant_id,
                    owner=owner,
                    expires_at=now + LEASE_DURATION,
                )
            )
        else:
            current.owner = owner
            current.expires_at = now + LEASE_DURATION
        return True


async def refresh(job_id: UUID, owner: UUID) -> None:
    now = datetime.now(UTC)
    async with control_session_scope() as session:
        await session.execute(
            update(AnalysisCapacityLease)
            .where(
                AnalysisCapacityLease.job_id == job_id,
                AnalysisCapacityLease.owner == owner,
                AnalysisCapacityLease.expires_at <= now + RENEWAL_WINDOW,
            )
            .values(expires_at=now + LEASE_DURATION)
        )


async def release(job_id: UUID, owner: UUID) -> None:
    try:
        async with control_session_scope() as session:
            await session.execute(
                delete(AnalysisCapacityLease).where(
                    AnalysisCapacityLease.job_id == job_id,
                    AnalysisCapacityLease.owner == owner,
                )
            )
    except Exception:
        logger.exception(
            "analysis capacity release failed; lease will expire", extra={"job_id": str(job_id)}
        )
