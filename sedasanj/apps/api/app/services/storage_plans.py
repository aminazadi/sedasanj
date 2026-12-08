"""Versioned storage plans and tenant-local paid periods."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope
from app.errors import ApiError
from app.models import (
    Order,
    OrderItem,
    StoragePlanVersion,
    StorageRollout,
    StorageTerm,
    Tenant,
    User,
)
from app.services import audit, commerce
from app.services.commerce_settings import get_commerce_settings
from app.services.storage_gifts import GIB, MAX_GIFT_GIB

Product = Literal["sedasanj", "jalase_negar"]
PurchaseChannel = Literal["web", "bazaar", "myket"]
ITEM_KIND = "storage_capacity"
GRACE = timedelta(days=7)


class PlanDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    product: Product
    code: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,31}$")
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    capacity_gib: int = Field(ge=1, le=MAX_GIFT_GIB)
    price_toman: int = Field(ge=1_000, le=2_000_000_000)
    term_days: int = Field(ge=1, le=3650)
    web_enabled: bool = True
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    delete_minute: int | None = Field(default=None, ge=0, le=1439)

    @model_validator(mode="after")
    def retention_requires_time(self) -> PlanDraft:
        if (self.retention_days is None) != (self.delete_minute is None):
            raise ValueError("retention days and deletion time must both be set or both be empty")
        if self.product == "sedasanj" and not self.web_enabled:
            raise ValueError("SedaSanj storage plans require web checkout")
        return self


class PlanVersionOut(PlanDraft):
    id: UUID
    revision: int
    status: Literal["draft", "published", "retired"]
    published_at: datetime | None


class PurchaseSnapshot(BaseModel):
    version_id: UUID
    capacity_bytes: int = Field(gt=0, le=MAX_GIFT_GIB * GIB)
    term_days: int = Field(ge=1, le=3650)
    retention_days: int | None = Field(ge=1, le=3650)
    delete_minute: int | None = Field(ge=0, le=1439)
    channel: PurchaseChannel = "web"


def view(row: StoragePlanVersion) -> PlanVersionOut:
    return PlanVersionOut.model_validate(
        {
            "id": row.id,
            "product": row.product,
            "code": row.code,
            "name": row.name,
            "revision": row.revision,
            "status": row.status,
            "capacity_gib": row.capacity_bytes // GIB,
            "price_toman": row.price_toman,
            "term_days": row.term_days,
            "web_enabled": row.web_enabled,
            "retention_days": row.retention_days,
            "delete_minute": row.delete_minute,
            "published_at": row.published_at,
        }
    )


async def lock(session: AsyncSession, key: UUID | str) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": f"storage:{key}"},
    )


async def draft(session: AsyncSession, payload: PlanDraft) -> StoragePlanVersion:
    await lock(session, f"catalog:{payload.product}:{payload.code}")
    revision = await session.scalar(
        select(func.max(StoragePlanVersion.revision)).where(
            StoragePlanVersion.product == payload.product, StoragePlanVersion.code == payload.code
        )
    )
    fields = payload.model_dump(exclude={"capacity_gib"})
    row = StoragePlanVersion(
        **fields, capacity_bytes=payload.capacity_gib * GIB, revision=(revision or 0) + 1
    )
    session.add(row)
    await session.flush()
    return row


async def transition(
    session: AsyncSession, version_id: UUID, action: Literal["publish", "retire"]
) -> tuple[StoragePlanVersion, UUID | None]:
    row = await session.get(StoragePlanVersion, version_id)
    if row is None:
        raise ApiError("not_found", "نسخهٔ پلن پیدا نشد. فهرست را دوباره باز کنید.")
    await lock(session, f"catalog:{row.product}:{row.code}")
    await session.refresh(row)
    now = datetime.now(UTC)
    if action == "retire":
        if row.status == "retired":
            return row, None
        row.status, row.retired_at = "retired", now
        return row, None
    if row.status == "published":
        return row, None
    previous = await session.scalar(
        select(StoragePlanVersion).where(
            StoragePlanVersion.product == row.product,
            StoragePlanVersion.code == row.code,
            StoragePlanVersion.status == "published",
        )
    )
    if row.status != "draft" or (previous is not None and previous.revision >= row.revision):
        raise ApiError("storage_plan_conflict", "نسخهٔ تازه‌ای از پلن بسازید و همان را منتشر کنید.")
    if previous is not None:
        previous.status, previous.retired_at = "retired", now
        await session.flush()
    row.status, row.published_at = "published", now
    return row, previous.id if previous else None


async def active_term(session: AsyncSession, tenant_id: UUID, now: datetime) -> StorageTerm | None:
    result = await session.scalars(
        select(StorageTerm)
        .where(
            StorageTerm.tenant_id == tenant_id,
            StorageTerm.revoked_at.is_(None),
            StorageTerm.starts_at <= now,
            StorageTerm.ends_at > now,
        )
        .order_by(StorageTerm.starts_at.desc())
        .limit(1)
    )
    return result.first()


async def offer_list(product: str) -> list[PlanVersionOut]:
    async with control_session_scope() as session:
        rows = await session.scalars(
            select(StoragePlanVersion)
            .where(
                StoragePlanVersion.product == product,
                StoragePlanVersion.status == "published",
                StoragePlanVersion.web_enabled.is_(True),
            )
            .order_by(StoragePlanVersion.capacity_bytes, StoragePlanVersion.code)
        )
        return [view(row) for row in rows]


async def require_checkout(session: AsyncSession, tenant_id: UUID) -> None:
    access = (
        await session.get(StorageRollout, tenant_id)
        if get_settings().storage_pilot_enabled
        else None
    )
    if access is None or not access.checkout:
        raise ApiError(
            "plan_not_sellable", "فروش پلن فضا برای این حساب فعال نیست. با پشتیبانی تماس بگیرید."
        )


async def create_order(
    session: AsyncSession,
    *,
    tenant: Tenant,
    user: User,
    version_id: UUID,
    idempotency_key: str,
    channel: PurchaseChannel = "web",
) -> Order:
    existing = await session.scalar(
        select(Order).where(Order.tenant_id == tenant.id, Order.idempotency_key == idempotency_key)
    )
    if existing is not None:
        return await _replay_order(session, existing, version_id, channel)
    if channel == "web":
        await require_checkout(session, tenant.id)
    async with control_session_scope() as control:
        row = await control.get(StoragePlanVersion, version_id)
        if (
            row is None
            or row.product != tenant.product
            or row.published_at is None
            or (channel == "web" and (row.status != "published" or not row.web_enabled))
        ):
            raise ApiError(
                "plan_not_sellable", "این نسخه قابل خرید نیست. فهرست پلن‌ها را تازه کنید."
            )
        snapshot = PurchaseSnapshot(
            version_id=row.id,
            capacity_bytes=row.capacity_bytes,
            term_days=row.term_days,
            retention_days=row.retention_days,
            delete_minute=row.delete_minute,
            channel=channel,
        )
        price, name = row.price_toman, row.name
        tax_percent = (await get_commerce_settings(control)).tax_percent
    order = Order(
        tenant_id=tenant.id,
        number=f"ST-{datetime.now(UTC):%Y%m%d}-{secrets.token_hex(6).upper()}",
        kind=ITEM_KIND,
        status="draft",
        amount_toman=price,
        callback_token=secrets.token_urlsafe(32),
        idempotency_key=idempotency_key,
        customer_name=user.display_name or user.email,
        customer_email=user.email,
        customer_mobile=user.mobile_number or "",
        invoice_profile={},
    )
    try:
        async with session.begin_nested():
            session.add(order)
            await session.flush()
    except IntegrityError:
        winner = await session.scalar(
            select(Order).where(
                Order.tenant_id == tenant.id, Order.idempotency_key == idempotency_key
            )
        )
        if winner is None:
            raise
        return await _replay_order(session, winner, version_id, channel)
    session.add(
        OrderItem(
            tenant_id=tenant.id,
            order_id=order.id,
            kind=ITEM_KIND,
            description=f"فضای ذخیره‌سازی {name}",
            quantity=1,
            unit_price_toman=price,
            total_toman=price,
            metadata_json=snapshot.model_dump(mode="json"),
        )
    )
    await commerce.apply_tax(session, order, price, tax_percent)
    return order


async def _replay_order(
    session: AsyncSession, order: Order, version_id: UUID, channel: PurchaseChannel
) -> Order:
    row = (
        await session.scalar(
            select(OrderItem).where(OrderItem.order_id == order.id, OrderItem.kind == ITEM_KIND)
        )
        if order.kind == ITEM_KIND
        else None
    )
    if (
        row is None
        or row.metadata_json.get("version_id") != str(version_id)
        or row.metadata_json.get("channel", "web") != channel
    ):
        raise ApiError(
            "conflict_idempotency", "این شناسه برای خرید دیگری استفاده شده است. سفارش تازه بسازید."
        )
    return order


async def apply_purchase(session: AsyncSession, item: OrderItem, now: datetime) -> None:
    await lock(session, item.tenant_id)
    if await session.get(StorageTerm, item.id) is not None:
        return
    tenant = await session.get(Tenant, item.tenant_id)
    if tenant is None or tenant.status == "deleted":
        item.metadata_json = {**item.metadata_json, "fulfilment": "needs_attention"}
        await audit.record(
            session,
            actor_type="system",
            tenant_id=item.tenant_id,
            action="storage.purchase_closed_account",
            payload={"order_id": str(item.order_id)},
        )
        return
    snapshot = PurchaseSnapshot.model_validate(item.metadata_json)
    end = await session.scalar(
        select(func.max(StorageTerm.ends_at)).where(
            StorageTerm.tenant_id == item.tenant_id,
            StorageTerm.revoked_at.is_(None),
            StorageTerm.ends_at > now,
        )
    )
    start = end or now
    session.add(
        StorageTerm(
            order_item_id=item.id,
            tenant_id=item.tenant_id,
            plan_version_id=snapshot.version_id,
            capacity_bytes=snapshot.capacity_bytes,
            retention_days=snapshot.retention_days,
            delete_minute=snapshot.delete_minute,
            starts_at=start,
            ends_at=start + timedelta(days=snapshot.term_days),
        )
    )
    await audit.record(
        session,
        actor_type="system",
        tenant_id=item.tenant_id,
        action="storage.purchase_applied",
        payload={"order_id": str(item.order_id)},
    )


async def revoke_purchase(session: AsyncSession, item: OrderItem, now: datetime) -> None:
    await lock(session, item.tenant_id)
    term = await session.get(StorageTerm, item.id)
    if term is not None and term.revoked_at is None:
        term.revoked_at = now
