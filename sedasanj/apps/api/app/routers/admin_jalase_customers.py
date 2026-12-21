"""Read-only staff view of Jalase-Negar personal accounts: who they are, what
they bought, what they used and which grants are still open."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from app.db import session_scope
from app.deps import StaffDep, StaffSession
from app.errors import ApiError
from app.models import (
    Invoice,
    Order,
    PaymentAttempt,
    Plan,
    PlanVersion,
    Subscription,
    Tenant,
    TokenGrant,
    User,
)
from app.services import jalase_billing
from app.services.phone_numbers import latin_digits

router = APIRouter(prefix="/v1/admin/jalase/customers", tags=["admin"])

PRODUCT = "jalase_negar"


def _like(value: str) -> str:
    return f"%{value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')}%"


@router.get("")
async def list_customers(
    staff: StaffDep,
    session: StaffSession,
    q: Annotated[str | None, Query(max_length=100)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict[str, Any]:
    where = [Tenant.product == PRODUCT, Tenant.status != "deleted"]
    if q and q.strip():
        like = _like(q.strip())
        where.append(
            or_(
                User.display_name.ilike(like, escape="\\"),
                User.mobile_number.ilike(latin_digits(like), escape="\\"),
                Tenant.name.ilike(like, escape="\\"),
            )
        )
    total = int(
        (
            await session.execute(
                select(func.count())
                .select_from(User)
                .join(Tenant, Tenant.id == User.tenant_id)
                .where(*where)
            )
        ).scalar_one()
    )
    rows = (
        await session.execute(
            select(User, Tenant)
            .join(Tenant, Tenant.id == User.tenant_id)
            .where(*where)
            .order_by(User.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
    ).all()
    return {
        "total": total,
        "items": [
            {
                "user_id": str(user.id),
                "tenant_id": str(tenant.id),
                "name": user.display_name,
                "mobile": user.mobile_number,
                "created_at": user.created_at,
                "tenant_status": tenant.status,
            }
            for user, tenant in rows
        ],
    }


@router.get("/{tenant_id}")
async def customer_detail(
    tenant_id: UUID, staff: StaffDep, session: StaffSession
) -> dict[str, Any]:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None or tenant.product != PRODUCT:
        raise ApiError("not_found", "این حساب جلسه‌نگار پیدا نشد.")
    owner = (
        await session.execute(
            select(User).where(User.tenant_id == tenant_id).order_by(User.created_at).limit(1)
        )
    ).scalar_one_or_none()

    async with session_scope(tenant_id) as own:
        subscription = (
            await own.execute(
                select(Subscription, Plan, PlanVersion)
                .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
                .join(Plan, Plan.id == PlanVersion.plan_id)
                .where(Subscription.tenant_id == tenant_id)
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).first()
        usage = await jalase_billing.usage(own, tenant_id)
        grants = (
            (
                await own.execute(
                    select(TokenGrant)
                    .where(TokenGrant.tenant_id == tenant_id)
                    .order_by(TokenGrant.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        orders = (
            await own.execute(
                select(Order, Invoice.id)
                .outerjoin(Invoice, Invoice.order_id == Order.id)
                .where(Order.tenant_id == tenant_id)
                .order_by(Order.created_at.desc())
                .limit(20)
            )
        ).all()
        payments = (
            (
                await own.execute(
                    select(PaymentAttempt)
                    .where(PaymentAttempt.tenant_id == tenant_id)
                    .order_by(PaymentAttempt.created_at.desc())
                    .limit(10)
                )
            )
            .scalars()
            .all()
        )
        history = await jalase_billing.history(own, tenant_id, 30)

    return {
        "tenant": {
            "id": str(tenant.id),
            "name": tenant.name,
            "status": tenant.status,
            "product": tenant.product,
            "created_at": tenant.created_at,
        },
        "owner": None
        if owner is None
        else {
            "id": str(owner.id),
            "name": owner.display_name,
            "mobile": owner.mobile_number,
            "email": owner.email,
            "created_at": owner.created_at,
        },
        "subscription": None
        if subscription is None
        else {
            "status": subscription[0].status,
            "plan_code": subscription[1].code,
            "plan_name": subscription[1].name,
            "billing_period": subscription[0].billing_period,
            "period_start": subscription[0].period_start,
            "period_end": subscription[0].period_end,
            "cancel_at_period_end": subscription[0].cancel_at_period_end,
            "monthly_tokens": subscription[2].llm_monthly_tokens,
            "monthly_price_toman": subscription[2].monthly_price_toman,
        },
        "usage": usage,
        "grants": [
            {
                "id": str(grant.id),
                "source": grant.source,
                "total_tokens": grant.total_tokens,
                "remaining_tokens": grant.remaining_tokens,
                "expires_at": grant.expires_at,
                "created_at": grant.created_at,
            }
            for grant in grants
        ],
        "orders": [
            {
                "id": str(order.id),
                "number": order.number,
                "kind": order.kind,
                "status": order.status,
                "amount_toman": order.amount_toman,
                "created_at": order.created_at,
                "paid_at": order.paid_at,
                "invoice_id": str(invoice_id) if invoice_id else None,
            }
            for order, invoice_id in orders
        ],
        "payments": [
            {
                "id": str(payment.id),
                "order_id": str(payment.order_id),
                "gateway": payment.gateway,
                "status": payment.status,
                "amount_rial": payment.amount_rial,
                "ref_id": payment.ref_id,
                "failure_code": payment.failure_code,
                "created_at": payment.created_at,
            }
            for payment in payments
        ],
        "history": history,
    }
