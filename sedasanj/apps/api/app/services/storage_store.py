"""Immutable marketplace SKU bindings for published Jalase-Negar storage versions."""

from __future__ import annotations

import hashlib
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import session_scope
from app.errors import ApiError
from app.models import PlatformSetting, StoragePlanVersion, StorageRollout, StoreSku
from app.services import storage_plans

Store = Literal["bazaar", "myket"]
_PREFIX = "storage-store:"


class Binding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store: Store
    sku: str = Field(pattern=r"^[A-Za-z0-9_.\-]{1,64}$")
    version_id: UUID
    active: bool = True


def key(store: Store, sku: str) -> str:
    digest = hashlib.sha256(f"{store}:{sku}".encode()).hexdigest()
    return f"{_PREFIX}{digest[:48]}"


async def get(session: AsyncSession, store: Store, sku: str) -> Binding | None:
    row = await session.get(PlatformSetting, key(store, sku))
    return Binding.model_validate_json(row.value) if row is not None else None


async def bindings(session: AsyncSession) -> list[Binding]:
    values = await session.scalars(
        select(PlatformSetting.value).where(PlatformSetting.key.startswith(_PREFIX))
    )
    return sorted(
        (Binding.model_validate_json(value) for value in values),
        key=lambda row: (row.store, row.sku),
    )


async def set_binding(session: AsyncSession, payload: Binding) -> Binding:
    storage_key = key(payload.store, payload.sku)
    await storage_plans.lock(session, storage_key)
    row = await session.get(PlatformSetting, storage_key, populate_existing=True)
    if row is not None:
        old = Binding.model_validate_json(row.value)
        if old.version_id != payload.version_id:
            raise ApiError(
                "storage_plan_conflict", "شناسهٔ فروشگاه به نسخهٔ دیگری وصل است. شناسهٔ تازه بسازید."
            )
    legacy = await session.scalar(
        select(StoreSku.id).where(StoreSku.store == payload.store, StoreSku.sku == payload.sku)
    )
    if legacy is not None:
        raise ApiError("storage_plan_conflict", "این شناسهٔ فروشگاه قبلاً استفاده شده است.")
    if row is None or payload.active:
        version = await session.get(StoragePlanVersion, payload.version_id)
        if version is None or version.product != "jalase_negar" or version.status != "published":
            raise ApiError("plan_not_sellable", "یک نسخهٔ منتشرشدهٔ جلسه‌نگار را انتخاب کنید.")
    if row is None:
        session.add(PlatformSetting(key=storage_key, value=payload.model_dump_json()))
    else:
        row.value = payload.model_dump_json()
    return payload


async def catalogue(
    session: AsyncSession,
    store: Store,
    tenant_id: UUID,
) -> tuple[list[dict[str, object]], list[str]]:
    rows = [row for row in await bindings(session) if row.store == store]
    recoverable = [row.sku for row in rows]
    if not rows or not get_settings().storage_pilot_enabled:
        return [], recoverable
    async with session_scope(tenant_id) as tenant_session:
        rollout = await tenant_session.get(StorageRollout, tenant_id)
        if rollout is None or not rollout.checkout:
            return [], recoverable
    versions = {
        version.id: version
        for version in await session.scalars(
            select(StoragePlanVersion).where(
                StoragePlanVersion.id.in_([row.version_id for row in rows]),
                StoragePlanVersion.product == "jalase_negar",
                StoragePlanVersion.status == "published",
            )
        )
    }
    return [
        {
            "sku": row.sku,
            "plan": storage_plans.view(versions[row.version_id]).model_dump(mode="json"),
        }
        for row in rows
        if row.active and row.version_id in versions
    ], recoverable
