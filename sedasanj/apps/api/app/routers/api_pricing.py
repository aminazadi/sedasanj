from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.db import session_scope
from app.deps import OrgAdminDep, StaffSession, SuperAdminDep
from app.errors import ApiError
from app.models import LedgerEntry, PlatformSetting, Tenant, TenantBalanceCache
from app.services import audit
from app.services.api_pricing import Rate, funds, key, rate

router = APIRouter()


class Change(Rate):
    current_password: str
    totp_code: str | None = None


@router.get("/v1/admin/api-pricing")
async def read(
    principal: SuperAdminDep, session: StaffSession, tenant_id: UUID | None = None
) -> Rate:
    return await rate(session, tenant_id)


@router.put("/v1/admin/api-pricing")
async def save(
    body: Change, principal: SuperAdminDep, session: StaffSession, tenant_id: UUID | None = None
) -> Rate:
    from app.routers.admin import _verify_sensitive_staff_action

    await _verify_sensitive_staff_action(session, principal, body.current_password, body.totp_code)
    if tenant_id and not await session.get(Tenant, tenant_id):
        raise ApiError("not_found", "سازمان را دوباره انتخاب کنید.")
    if (not tenant_id and body.mode not in ("custom", "free")) or (
        body.mode == "custom" and not body.price
    ):
        raise ApiError("invalid_request", "حالت معتبر و مبلغ مثبت وارد کنید.")
    value = Rate(mode=body.mode, price=body.price if body.mode == "custom" else 0)
    stmt = insert(PlatformSetting).values(key=key(tenant_id), value=value.model_dump_json())
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=["key"], set_={"value": stmt.excluded.value, "updated_at": func.now()}
        )
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=principal.id,
        tenant_id=tenant_id,
        action="api_pricing.update",
        payload=value.model_dump(),
    )
    return await rate(session, tenant_id)


@router.get("/v1/billing/api-pricing")
async def details(principal: OrgAdminDep) -> dict[str, object]:
    tenant = principal.tenant_id
    assert tenant
    async with session_scope(None, staff=True) as control:
        value = await rate(control, tenant)
    async with session_scope(tenant) as session:
        count, spent = (
            await session.execute(
                select(func.count(), func.coalesce(func.sum(-LedgerEntry.toman_delta), 0)).where(
                    LedgerEntry.tenant_id == tenant,
                    LedgerEntry.kind == "adjustment",
                    LedgerEntry.idempotency_key.like("api:%"),
                    LedgerEntry.created_at >= datetime.now(UTC) - timedelta(days=30),
                )
            )
        ).one()

        cache = await session.get(TenantBalanceCache, tenant)
        available = sum(
            g.remaining_seconds * a // g.total_seconds
            for g, a in await session.execute(funds(tenant))
        )
        return {
            **value.model_dump(),
            "count": count,
            "spent": int(spent),
            "available": max(0, min(cache.toman, available + cache.api_change)) if cache else 0,
        }
