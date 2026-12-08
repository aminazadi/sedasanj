"""Control-plane storage gift settings for observation-only capacity reports."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import PlatformSetting

logger = logging.getLogger(__name__)

SETTING_KEY = "storage_gifts"
GIB = 1024**3
MAX_GIFT_GIB = (2**53 - 1) // GIB


class GiftRetention(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    days: int = Field(ge=1, le=3650)
    minute: int = Field(ge=0, le=1439)


class StorageGifts(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    revision: int = Field(ge=0)
    sedasanj_gib: int = Field(ge=0, le=MAX_GIFT_GIB)
    jalase_negar_gib: int = Field(ge=0, le=MAX_GIFT_GIB)
    sedasanj_retention: GiftRetention | None = None
    jalase_negar_retention: GiftRetention | None = None

    def bytes_for(self, product: str) -> int:
        return (self.jalase_negar_gib if product == "jalase_negar" else self.sedasanj_gib) * GIB

    def retention_for(self, product: str) -> GiftRetention | None:
        return self.jalase_negar_retention if product == "jalase_negar" else self.sedasanj_retention


DEFAULT_GIFTS = StorageGifts(revision=0, sedasanj_gib=10, jalase_negar_gib=1)


def _read(row: PlatformSetting | None) -> StorageGifts:
    if row is None:
        return DEFAULT_GIFTS
    try:
        return StorageGifts.model_validate_json(row.value)
    except ValidationError:
        logger.error(
            "Storage gift settings are invalid",
            extra={
                "extra_fields": {"event": "storage.gifts_invalid", "code": "database_unavailable"}
            },
        )
        raise ApiError(
            "database_unavailable",
            "تنظیمات فضای هدیه قابل خواندن نیست. شناسهٔ پیگیری را به پشتیبانی بدهید.",
        ) from None


async def load(session: AsyncSession) -> StorageGifts:
    return _read(await session.get(PlatformSetting, SETTING_KEY))


async def update(
    session: AsyncSession, proposed: StorageGifts
) -> tuple[StorageGifts, StorageGifts]:
    # This serializes the first write as well as updates to an existing setting row.
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": SETTING_KEY},
    )
    row = await session.get(PlatformSetting, SETTING_KEY, populate_existing=True)
    previous = _read(row)
    if previous.revision != proposed.revision:
        raise ApiError(
            "conflict",
            "تنظیمات فضای هدیه تغییر کرده است. آخرین مقادیر را باز کنید و دوباره ذخیره کنید.",
        )
    if previous == proposed:
        return previous, previous

    current = proposed.model_copy(update={"revision": previous.revision + 1})
    if row is None:
        session.add(PlatformSetting(key=SETTING_KEY, value=current.model_dump_json()))
    else:
        row.value = current.model_dump_json()
        row.updated_at = datetime.now(UTC)
    return previous, current
