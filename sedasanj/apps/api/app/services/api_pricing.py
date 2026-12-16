from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import CreditGrant, LedgerEntry, OrderItem, PlatformSetting
from app.services import billing


class Rate(BaseModel):
    mode: Literal["inherit", "custom", "free", "paid"] = "inherit"
    price: int = Field(default=0, strict=True, ge=0, le=100_000_000)


def key(tenant: UUID | None) -> str:
    return f"api_rate:{tenant or 'global'}"


async def rate(session: AsyncSession, tenant: UUID | None) -> Rate:
    override = await session.get(PlatformSetting, key(tenant))
    value = Rate.model_validate_json(override.value) if override else Rate()
    if tenant and value.mode == "inherit":
        return Rate(mode="inherit", price=(await rate(session, None)).price)
    return value if tenant or override else Rate(mode="free")


def consume(seconds: int, total: int, amount: int, need: int) -> tuple[int, int]:
    # Preserve the difference of remaining values, including fractional-second rounding.
    available = seconds * amount // total
    target = max(0, available - need)
    left = min(seconds, ((target + 1) * total - 1) // amount)
    return seconds - left, available - left * amount // total


def funds(tenant: UUID) -> Select[tuple[CreditGrant, int]]:
    return (
        select(CreditGrant, OrderItem.total_toman)
        .join(OrderItem, OrderItem.order_id == CreditGrant.source_id)
        .where(
            CreditGrant.tenant_id == tenant,
            OrderItem.tenant_id == tenant,
            CreditGrant.source == "prepaid",
            CreditGrant.expires_at.is_(None),
            CreditGrant.remaining_seconds > 0,
            CreditGrant.total_seconds > 0,
            OrderItem.kind == "credit",
            OrderItem.total_toman > 0,
        )
        .order_by(CreditGrant.created_at, CreditGrant.id)
    )


async def charge(session: AsyncSession, tenant: UUID, policy: Rate, key_id: UUID) -> None:
    price = policy.price if policy.mode in ("inherit", "custom") else 0
    reference = f"api:{policy.mode}:{key_id}:{uuid4()}"
    if not price:
        session.add(
            LedgerEntry(
                tenant_id=tenant,
                kind="adjustment",
                seconds_delta=0,
                toman_delta=0,
                idempotency_key=reference,
            )
        )
        return
    used = 0
    cache = await billing._lock_cache(session, tenant)
    need = price - cache.api_change
    if need > 0 and cache.toman >= price:
        for grant, amount in await session.execute(funds(tenant).with_for_update(of=CreditGrant)):
            delta, value = consume(grant.remaining_seconds, grant.total_seconds, amount, need)
            grant.remaining_seconds -= delta
            used += delta
            need -= value
            if need <= 0:
                break
    if need > 0 or cache.toman < price or cache.seconds < used:
        raise ApiError(
            "insufficient_credit", "برای استفاده از API در حساب سازمان اعتبار تحلیل بخرید."
        )
    cache.api_change = -need
    await billing._apply(
        session,
        tenant_id=tenant,
        call_id=None,
        kind="adjustment",
        seconds_delta=-used,
        toman_delta=-price,
        idempotency_key=reference,
    )
