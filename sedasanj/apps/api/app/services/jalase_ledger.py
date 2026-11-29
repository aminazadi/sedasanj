"""Append-only movements of Jalase-Negar extra credit (bought, gifted, spent).

The monthly plan allowance has no stored grant, so it is not part of this
ledger.  Everything here changes the balance that `/usage` reports as
``bonus_hours``; ``balance_after`` is the sum of the remaining token grants at
the moment of the write, which makes the newest row a cheap reconciliation
check against the grants table.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import JalaseCreditLedger, TokenGrant

SOURCES = (
    "purchase",
    "reward",
    "invite",
    "admin",
    "usage",
    "expiry",
    "refund",
    "adjustment",
)


async def _lock(session: AsyncSession, tenant_id: UUID) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": f"jalase-credit:{tenant_id}"},
    )


async def grant_balance(session: AsyncSession, tenant_id: UUID) -> int:
    """Remaining extra tokens, the same figure the plans screen shows."""
    return int(
        (
            await session.execute(
                select(func.coalesce(func.sum(TokenGrant.remaining_tokens), 0)).where(
                    TokenGrant.tenant_id == tenant_id,
                    TokenGrant.remaining_tokens > 0,
                )
            )
        ).scalar_one()
    )


async def record(
    session: AsyncSession,
    tenant_id: UUID,
    delta_tokens: int,
    *,
    source: str,
    description: str,
    source_id: UUID | None = None,
    idempotency_key: str | None = None,
    occurred_at: datetime | None = None,
) -> int:
    """Append one movement and return the balance after it.

    The caller must have already applied the matching change to the grants (or
    the usage row); this function only records it.  `idempotency_key` makes a
    retried write return the stored balance instead of adding a second row.
    """
    if source not in SOURCES:
        raise ValueError(f"unknown credit source: {source}")
    if delta_tokens == 0 and source != "adjustment":
        return await grant_balance(session, tenant_id)
    await _lock(session, tenant_id)
    if idempotency_key:
        existing = (
            await session.execute(
                select(JalaseCreditLedger.balance_after).where(
                    JalaseCreditLedger.tenant_id == tenant_id,
                    JalaseCreditLedger.idempotency_key == idempotency_key,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            return int(existing)
    balance = max(0, await grant_balance(session, tenant_id))
    session.add(
        JalaseCreditLedger(
            tenant_id=tenant_id,
            delta_tokens=delta_tokens,
            balance_after=balance,
            source=source,
            source_id=source_id,
            description=description,
            idempotency_key=idempotency_key,
            created_at=occurred_at or datetime.now(UTC),
        )
    )
    return balance


async def entries(
    session: AsyncSession, tenant_id: UUID, *, limit: int = 50, offset: int = 0
) -> dict[str, object]:
    total = int(
        (
            await session.execute(
                select(func.count()).select_from(JalaseCreditLedger).where(
                    JalaseCreditLedger.tenant_id == tenant_id
                )
            )
        ).scalar_one()
    )
    rows = (
        (
            await session.execute(
                select(JalaseCreditLedger)
                .where(JalaseCreditLedger.tenant_id == tenant_id)
                .order_by(
                    JalaseCreditLedger.created_at.desc(),
                    JalaseCreditLedger.id.desc(),
                )
                .offset(offset)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return {
        "total": total,
        "balance_tokens": await grant_balance(session, tenant_id),
        "items": [
            {
                "id": str(row.id),
                "delta_tokens": row.delta_tokens,
                "balance_after": row.balance_after,
                "source": row.source,
                "description": row.description,
                "created_at": row.created_at,
            }
            for row in rows
        ],
    }
