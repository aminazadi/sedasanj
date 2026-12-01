"""Jalase-Negar usage shown as hours, and the plan catalogue the app sells from.

The meter itself is the existing LLM token budget (`token_quota`): provider-reported tokens are
deducted from the plan's monthly allowance first, then from bought or gift token grants.  This
module only converts tokens to the "about N hours of meetings" the app shows, using the factor
the admin sets (`jalase_tokens_per_hour`).
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AiUsageEvent
from app.services import commerce, platform, token_quota

TEHRAN = ZoneInfo("Asia/Tehran")

PRODUCT = "jalase_negar"


def to_hours(tokens: int, per_hour: int) -> float:
    """Tokens as hours with one decimal; never negative."""
    return round(max(0, tokens) / max(1, per_hour), 1)


async def usage(session: AsyncSession, tenant_id: UUID) -> dict[str, Any]:
    per_hour = await platform.jalase_tokens_per_hour(session)
    budget = await token_quota.budget(session, tenant_id)
    if budget.unlimited:
        return {"unlimited": True, "tokens_per_hour": per_hour}
    # The free plan is perpetual, so its row carries a sentinel period end.  Showing that as a
    # renewal date made the app print "9999/12/31"; no reset is the honest answer.
    resets_at = budget.period_end
    if resets_at is not None and resets_at.year >= 9000:
        resets_at = None
    return {
        "unlimited": False,
        "tokens_per_hour": per_hour,
        "plan_hours": to_hours(budget.limit, per_hour),
        # Usage can exceed the plan allowance when top-ups pay for the overflow; clipping it
        # to the limit showed a full bar and "0 used" the moment the plan ran out.
        "used_hours": to_hours(budget.used, per_hour),
        "plan_remaining_hours": to_hours(budget.plan_remaining, per_hour),
        "bonus_hours": to_hours(budget.topup_remaining, per_hour),
        # Keep this equal to plan_remaining_hours + bonus_hours after rounding, so the app's
        # "remaining" line never disagrees with the two components it also shows.
        "remaining_hours": to_hours(budget.plan_remaining, per_hour)
        + to_hours(budget.topup_remaining, per_hour),
        "exhausted": (budget.remaining or 0) <= 0,
        "resets_at": resets_at,
    }


async def history(
    session: AsyncSession, tenant_id: UUID, days: int = 30, *, at: datetime | None = None
) -> dict[str, Any]:
    """Provider-reported tokens per Tehran day, with empty days kept so a bar list has a shape."""
    per_hour = await platform.jalase_tokens_per_hour(session)
    now = at or datetime.now(UTC)
    today = now.astimezone(TEHRAN).date()
    first = today - timedelta(days=days - 1)
    start = datetime.combine(first, time.min, tzinfo=TEHRAN)
    day = func.date(func.timezone("Asia/Tehran", AiUsageEvent.created_at))
    rows = (
        await session.execute(
            select(
                day,
                func.coalesce(func.sum(func.coalesce(AiUsageEvent.total_tokens, 0)), 0),
            )
            .where(AiUsageEvent.tenant_id == tenant_id, AiUsageEvent.created_at >= start)
            .group_by(day)
            .order_by(day)
        )
    ).all()
    used = {str(day_value): int(tokens) for day_value, tokens in rows}
    items = []
    total = 0
    total_hours = 0.0
    for offset in range(days):
        value = first + timedelta(days=offset)
        tokens = used.get(value.isoformat(), 0)
        total += tokens
        day_hours = to_hours(tokens, per_hour)
        total_hours = round(total_hours + day_hours, 1)
        items.append({"day": value.isoformat(), "tokens": tokens, "hours": day_hours})
    return {
        "days": days,
        "tokens_per_hour": per_hour,
        "total_tokens": total,
        "total_hours": total_hours,
        "items": items,
    }


async def plans(session: AsyncSession) -> list[dict[str, Any]]:
    """The public Jalase-Negar plans (free first) with their monthly allowance in hours."""
    per_hour = await platform.jalase_tokens_per_hour(session)
    out: list[dict[str, Any]] = []
    for plan, version in await commerce.public_plans(session, product=PRODUCT):
        out.append(_plan(plan.code, plan.name, version, per_hour, buyable=plan.sellable))
    return out


def _plan(code: str, name: str, version: Any, per_hour: int, *, buyable: bool) -> dict[str, Any]:
    tokens = version.llm_monthly_tokens
    return {
        "code": code,
        "name": name,
        "monthly_price_toman": version.monthly_price_toman,
        "monthly_hours": None if tokens is None else to_hours(tokens, per_hour),
        "buyable": buyable and version.monthly_price_toman > 0,
    }


async def free_plan(session: AsyncSession) -> dict[str, Any] | None:
    """The permanent free plan, which is not public but is shown as the starting point."""
    per_hour = await platform.jalase_tokens_per_hour(session)
    plan, version = await commerce.plan_version_by_code(session, "jn_free", product=PRODUCT)
    return _plan(plan.code, plan.name, version, per_hour, buyable=False)


def now() -> datetime:
    return datetime.now(UTC)
