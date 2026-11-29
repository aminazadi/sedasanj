"""Assistant message quota: one definition of the window and of what counts as used."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import AssistantUsage
from app.services import entitlements, token_quota
from app.services.quotas import quota_period_start


def period_start(subscription_start: datetime, now: datetime) -> datetime:
    """Same window as the plan minutes: the subscription anniversary month."""
    return quota_period_start(subscription_start, now)


async def used_messages(session: AsyncSession, tenant_id: UUID, start: datetime) -> int:
    return int(
        (
            await session.execute(
                select(func.count(AssistantUsage.id)).where(
                    AssistantUsage.tenant_id == tenant_id,
                    AssistantUsage.period_start == start,
                    AssistantUsage.status.in_(("reserved", "succeeded")),
                )
            )
        ).scalar_one()
    )


async def reserve_message(
    session: AsyncSession, tenant_id: UUID, user_id: UUID
) -> tuple[entitlements.Entitlements, AssistantUsage]:
    """Check the plan window and reserve one message in the caller's transaction.

    Both transports (HTTP and Socket.IO) go through this function, so the quota cannot be
    bypassed by sending the same message over the socket. The caller's transaction is short:
    the subscription lock is not held across the LLM call.
    """
    entitlement = await entitlements.effective(session, tenant_id, lock=True)
    if not entitlement.consumption_allowed:
        raise ApiError(
            "subscription_inactive", "assistant is unavailable without an active subscription"
        )
    if entitlement.period_start is None:
        raise ApiError("quota_exceeded", "assistant quota period is unavailable")
    now = datetime.now(UTC)
    start = period_start(entitlement.period_start, now)
    if await used_messages(session, tenant_id, start) >= entitlement.assistant_monthly_messages:
        raise ApiError("quota_exceeded", "assistant monthly message quota is exhausted")
    await token_quota.require_budget(session, tenant_id)
    reserved = AssistantUsage(
        tenant_id=tenant_id,
        user_id=user_id,
        period_start=start,
        status="reserved",
        model=entitlement.assistant_model,
    )
    session.add(reserved)
    await session.flush()
    return entitlement, reserved
