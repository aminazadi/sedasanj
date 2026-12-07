"""Storage catalog, purchase initiation, and per-account pilot controls."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy import select

from app.config import get_settings
from app.db import session_scope
from app.deps import MeetingsKeyDep, OrgAdminDep, StaffSession, SuperAdminDep, client_ip
from app.errors import ApiError
from app.models import StoragePlanVersion, StorageRollout, Tenant, User
from app.schemas import StaffSensitiveAction
from app.services import (
    audit,
    ratelimit,
    storage_admission,
    storage_gifts,
    storage_plans,
    storage_retention,
    store_billing,
)
from app.services.storage_plans import PlanDraft, PlanVersionOut, Product

router = APIRouter(prefix="/v1", tags=["storage-plans"])


class CatalogTransition(StaffSensitiveAction):
    model_config = ConfigDict(extra="forbid")
    action: Literal["publish", "retire"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=240)]


class RolloutUpdate(StaffSensitiveAction):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=0)
    checkout: bool = False
    enforce: bool = False
    retention: bool = False
    delete_enabled: bool = False
    preview_files: int | None = Field(default=None, ge=0)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=240)]

    @model_validator(mode="after")
    def require_retention_for_deletion(self) -> RolloutUpdate:
        if self.delete_enabled and not self.retention:
            raise ValueError("retention must be enabled before physical deletion")
        return self


class StorageOrderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version_id: UUID


class StorageOrderOut(BaseModel):
    id: UUID
    amount_toman: int
    status: str


@router.get("/admin/storage/plans")
async def admin_catalog(
    staff: SuperAdminDep,
    session: StaffSession,
    product: Product,
    status: Literal["draft", "published", "retired"] | None = None,
    offset: int = Query(default=0, ge=0),
) -> list[PlanVersionOut]:
    query = select(StoragePlanVersion).where(StoragePlanVersion.product == product)
    if status:
        query = query.where(StoragePlanVersion.status == status)
    rows = await session.scalars(
        query.order_by(StoragePlanVersion.created_at.desc(), StoragePlanVersion.id)
        .offset(offset)
        .limit(50)
    )
    return [storage_plans.view(row) for row in rows]


@router.post("/admin/storage/plans", status_code=201)
async def create_version(
    payload: PlanDraft, request: Request, staff: SuperAdminDep, session: StaffSession
) -> PlanVersionOut:
    await ratelimit.enforce(f"storage-plan-edit:{staff.id}", 30)
    row = await storage_plans.draft(session, payload)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="storage.plan_drafted",
        ip=client_ip(request),
        payload={"version_id": str(row.id), **payload.model_dump()},
    )
    return storage_plans.view(row)


@router.post("/admin/storage/plans/{version_id}/transition")
async def transition_version(
    version_id: UUID,
    payload: CatalogTransition,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> PlanVersionOut:
    from app.routers.admin import _verify_sensitive_staff_action

    await ratelimit.enforce(f"storage-plan-publish:{staff.id}", 20)
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    row, previous = await storage_plans.transition(session, version_id, payload.action)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action=f"storage.plan_{row.status}",
        ip=client_ip(request),
        payload={
            "version_id": str(row.id),
            "reason": payload.reason,
            "replaces": str(previous) if previous else None,
        },
    )
    return storage_plans.view(row)


def rollout_view(value: StorageRollout | None) -> dict[str, int | bool | str | None]:
    settings = get_settings()
    return {
        "pilot_gate": settings.storage_pilot_enabled,
        "deletion_gate": settings.storage_automatic_delete_enabled,
        "revision": value.revision if value else 0,
        "checkout": value.checkout if value else False,
        "enforce": value.enforce if value else False,
        "retention": value.retention if value else False,
        "delete_enabled": value.delete_enabled if value else False,
        "gift_bytes": value.gift_bytes if value else None,
        "gift_revision": value.gift_revision if value else None,
        "pending_gift_bytes": value.pending_gift_bytes if value else None,
        "gift_effective_at": value.gift_effective_at.isoformat()
        if value and value.gift_effective_at
        else None,
    }


@router.get("/admin/storage/accounts/{tenant_id}/rollout")
async def get_rollout(tenant_id: UUID, staff: SuperAdminDep) -> dict[str, int | bool | str | None]:
    async with session_scope(tenant_id) as session:
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None or tenant.status == "deleted":
            raise ApiError("not_found", "حساب پیدا نشد. شناسهٔ حساب را بررسی کنید.")
        return rollout_view(await session.get(StorageRollout, tenant_id))


@router.get("/admin/storage/accounts/{tenant_id}/retention-preview")
async def retention_preview(tenant_id: UUID, staff: SuperAdminDep) -> dict[str, int]:
    await ratelimit.enforce(f"storage-retention-preview:{staff.id}", 10)
    async with session_scope(tenant_id) as session:
        if await session.get(Tenant, tenant_id) is None:
            raise ApiError("not_found", "حساب پیدا نشد. شناسهٔ حساب را بررسی کنید.")
        return await storage_retention.preview(session, tenant_id)


@router.put("/admin/storage/accounts/{tenant_id}/rollout")
async def set_rollout(
    tenant_id: UUID,
    payload: RolloutUpdate,
    request: Request,
    staff: SuperAdminDep,
    control: StaffSession,
) -> dict[str, int | bool | str | None]:
    from app.routers.admin import _verify_sensitive_staff_action

    await ratelimit.enforce(f"storage-rollout:{staff.id}", 10)
    await _verify_sensitive_staff_action(
        control, staff, payload.current_password, payload.totp_code
    )
    gifts = await storage_gifts.load(control)
    async with session_scope(tenant_id) as session:
        await storage_plans.lock(session, tenant_id)
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None or tenant.status == "deleted":
            raise ApiError("not_found", "حساب پیدا نشد. شناسهٔ حساب را بررسی کنید.")
        row = await session.get(StorageRollout, tenant_id)
        before = rollout_view(row)
        if payload.revision != before["revision"]:
            raise ApiError(
                "storage_plan_conflict", "تنظیمات پایلوت تغییر کرده است. آخرین مقادیر را بخوانید."
            )
        if payload.delete_enabled and not (row and row.delete_enabled):
            impact = await storage_retention.preview(session, tenant_id)
            if payload.preview_files is None or impact["files"] != payload.preview_files:
                raise ApiError(
                    "storage_plan_conflict", "پیش‌نمایش حذف تغییر کرده است. دوباره آن را بررسی کنید."
                )
        gift_gib = (
            gifts.jalase_negar_gib if tenant.product == "jalase_negar" else gifts.sedasanj_gib
        )
        gift_bytes = gift_gib * storage_gifts.GIB
        if row is None:
            row = StorageRollout(
                tenant_id=tenant_id, gift_bytes=gift_bytes, gift_revision=gifts.revision, revision=0
            )
            session.add(row)
        elif gifts.revision not in (row.gift_revision, row.pending_gift_revision):
            now = datetime.now(UTC)
            current_gift = storage_admission.effective_gift(row, now)
            if gift_bytes < current_gift:
                row.gift_bytes = current_gift
                row.pending_gift_bytes, row.pending_gift_revision = gift_bytes, gifts.revision
                row.gift_effective_at = now + storage_plans.GRACE
            else:
                row.gift_bytes, row.gift_revision = gift_bytes, gifts.revision
                row.pending_gift_bytes = row.pending_gift_revision = row.gift_effective_at = None
        row.checkout, row.enforce = payload.checkout, payload.enforce
        row.retention, row.delete_enabled = payload.retention, payload.delete_enabled
        row.revision += 1
        after = rollout_view(row)
        await audit.record(
            session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=tenant_id,
            action="storage.rollout_updated",
            ip=client_ip(request),
            payload={"before": before, "after": after, "reason": payload.reason},
        )
        return after


async def _catalog(tenant_id: UUID, product: Product) -> list[PlanVersionOut]:
    if not get_settings().storage_pilot_enabled:
        return []
    async with session_scope(tenant_id) as session:
        rollout = await session.get(StorageRollout, tenant_id)
        if rollout is None or not rollout.checkout:
            return []
    return await storage_plans.offer_list(product)


@router.get("/billing/storage/plans")
async def org_catalog(principal: OrgAdminDep) -> list[PlanVersionOut]:
    assert principal.tenant_id is not None
    return await _catalog(principal.tenant_id, "sedasanj")


@router.get("/jalase-negar/storage/plans")
async def personal_catalog(principal: MeetingsKeyDep) -> list[PlanVersionOut]:
    from app.routers.jalase_negar_app import _personal

    tenant_id, _ = await _personal(principal)
    return await _catalog(tenant_id, "jalase_negar")


async def _purchase(
    tenant_id: UUID, user_id: UUID, version_id: UUID, idempotency_key: str
) -> StorageOrderOut:
    await ratelimit.enforce(f"storage-order:{user_id}", 20, 3600)
    async with session_scope(tenant_id) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        if (
            tenant is None
            or tenant.status != "active"
            or user is None
            or user.tenant_id != tenant_id
        ):
            raise ApiError("forbidden", "دسترسی خرید فعال نیست. با مدیر حساب تماس بگیرید.")
        order = await storage_plans.create_order(
            session,
            tenant=tenant,
            user=user,
            version_id=version_id,
            idempotency_key=idempotency_key,
        )
        return StorageOrderOut(id=order.id, amount_toman=order.amount_toman, status=order.status)


@router.post("/billing/storage/orders", status_code=201)
async def org_order(
    payload: StorageOrderIn,
    principal: OrgAdminDep,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> StorageOrderOut:
    assert principal.tenant_id is not None
    return await _purchase(principal.tenant_id, principal.id, payload.version_id, idempotency_key)


@router.post("/jalase-negar/storage/orders", status_code=201)
async def personal_order(
    payload: StorageOrderIn,
    request: Request,
    principal: MeetingsKeyDep,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> StorageOrderOut:
    from app.routers.jalase_negar_app import _personal

    if request.headers.get("x-client-channel", "").strip().lower() in store_billing.STORES:
        raise ApiError(
            "payment_store_only",
            "خرید پلن فضا در این کانال هنوز فعال نیست. بعداً فهرست را بررسی کنید.",
        )
    tenant_id, user_id = await _personal(principal)
    return await _purchase(tenant_id, user_id, payload.version_id, idempotency_key)
