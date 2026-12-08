"""Queue storage alerts using admin-managed templates and durable deduplication."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from math import ceil
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select

from app.config import get_settings
from app.db import control_session_scope, routable_tenant_ids, session_scope
from app.errors import ApiError
from app.models import PlatformSetting, SmsTemplate, StorageTerm, Tenant
from app.services import audit, sms_notify, storage_admission, storage_gifts, storage_plans
from app.services.phone_identity import normalize_mobile
from app.services.storage_gifts import GIB

logger = logging.getLogger(__name__)
CAPACITY = "storage_capacity_warning"
EXPIRY = "storage_term_ending"
GIFT = "storage_gift_decreasing"


@dataclass(frozen=True)
class Notice:
    event: str
    key: str
    params: dict[str, str]


def capacity_band(used: int, limit: int) -> int:
    if limit <= 0:
        return 100 if used > 0 else 0
    return next((band for band in (100, 95, 80) if used * 100 >= band * limit), 0)


def expiry_band(now: datetime, end: datetime) -> int | None:
    remaining = end - now
    if timedelta(0) < remaining <= timedelta(days=7):
        return 1 if remaining <= timedelta(days=1) else 7
    return None


def date_params(now: datetime, effective: datetime, timezone: str) -> dict[str, str]:
    try:
        zone = ZoneInfo(timezone)
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("Asia/Tehran")
    return {
        "DAYS": str(ceil((effective - now).total_seconds() / 86400)),
        "DATE": effective.astimezone(zone).date().isoformat(),
    }


async def queue_account(
    tenant_id: UUID, now: datetime, enabled: set[str], gifts: storage_gifts.StorageGifts
) -> int:
    notices: list[Notice] = []
    band, remaining = 0, 0
    async with session_scope(tenant_id) as session:
        tenant = await session.get(Tenant, tenant_id)
        policy = await storage_admission.rollout(session, tenant_id)
        if tenant is None or tenant.status != "active" or policy is None:
            return 0
        if gifts.revision > max(policy.gift_revision, policy.pending_gift_revision or 0):
            await storage_plans.lock(session, tenant_id)
            await session.refresh(policy)
            if storage_admission.reconcile_gift(policy, gifts, tenant.product, now):
                policy.revision += 1
                await audit.record(
                    session,
                    actor_type="system",
                    tenant_id=tenant_id,
                    action="storage.gift_reconciled",
                    payload={
                        "gift_bytes": policy.gift_bytes,
                        "pending_gift_bytes": policy.pending_gift_bytes,
                        "policy_revision": gifts.revision,
                    },
                )
        if not enabled:
            return 0
        org = tenant.name
        recipients = set()
        for value in await sms_notify.org_admin_mobiles(session, tenant_id):
            try:
                recipients.add(normalize_mobile(value))
            except ApiError:
                logger.warning(
                    "storage notice recipient invalid",
                    extra={"extra_fields": {"tenant_id": str(tenant_id)}},
                )
        if not recipients:
            return 0
        if policy.enforce and CAPACITY in enabled:
            limit = await storage_admission.effective_capacity(session, policy, now)
            stored, pending, _ = await storage_admission.usage_bytes(session, tenant_id)
            band = capacity_band(stored + pending, limit)
            remaining = max(limit - stored - pending, 0)
        if (
            EXPIRY in enabled
            and (term := await storage_plans.active_term(session, tenant_id, now)) is not None
            and (days := expiry_band(now, term.ends_at)) is not None
        ):
            renewal = await session.scalar(
                select(StorageTerm.order_item_id)
                .where(
                    StorageTerm.tenant_id == tenant_id,
                    StorageTerm.starts_at == term.ends_at,
                    StorageTerm.revoked_at.is_(None),
                    StorageTerm.capacity_bytes >= term.capacity_bytes,
                )
                .limit(1)
            )
            if renewal is None:
                notices.append(
                    Notice(
                        EXPIRY,
                        f"term:{term.order_item_id}:{days}",
                        date_params(now, term.ends_at, tenant.timezone),
                    )
                )
        if (
            GIFT in enabled
            and policy.pending_gift_bytes is not None
            and policy.pending_gift_bytes < policy.gift_bytes
            and policy.gift_effective_at is not None
            and policy.gift_effective_at > now
        ):
            params = date_params(now, policy.gift_effective_at, tenant.timezone)
            params["GIFT"] = f"{policy.pending_gift_bytes / GIB:g} GiB"
            notices.append(
                Notice(
                    GIFT,
                    f"gift:{policy.gift_effective_at.isoformat()}:{policy.pending_gift_bytes}",
                    params,
                )
            )

    created = 0
    async with control_session_scope() as control:
        if CAPACITY in enabled:
            key = f"storage:notice-band:{tenant_id}"
            await storage_plans.lock(control, key)
            state = await control.get(PlatformSetting, key)
            previous = int(state.value) if state else 0
            if band > previous:
                notices.append(
                    Notice(
                        CAPACITY,
                        f"capacity:{uuid4()}",
                        {"PERCENT": str(band), "REMAINING": f"{remaining / GIB:.2f} GiB"},
                    )
                )
            if state is not None and band != previous:
                state.value, state.updated_at = str(band), now
            elif state is None and band:
                control.add(PlatformSetting(key=key, value=str(band)))
        for notice in notices:
            for mobile in sorted(recipients):
                queued = await sms_notify.enqueue_delivery(
                    control,
                    notice.event,
                    mobile,
                    {"ORG": org, **notice.params},
                    f"storage:{tenant_id}:{notice.key}:{mobile}",
                    tenant_id,
                )
                created += int(queued)
    return created


async def queue_due() -> int:
    if not get_settings().storage_pilot_enabled:
        return 0
    async with control_session_scope() as session:
        gifts = await storage_gifts.load(session)
        enabled = set(
            await session.scalars(
                select(SmsTemplate.event_key).where(
                    SmsTemplate.event_key.in_((CAPACITY, EXPIRY, GIFT)),
                    SmsTemplate.enabled.is_(True),
                    SmsTemplate.template_id.is_not(None),
                )
            )
        )
    now = datetime.now(UTC)
    created = 0
    for tenant_id in await routable_tenant_ids():
        try:
            created += await queue_account(tenant_id, now, enabled, gifts)
        except Exception:  # noqa: BLE001 - unrelated accounts must still be checked
            logger.exception(
                "storage notice queue failed",
                extra={"extra_fields": {"tenant_id": str(tenant_id)}},
            )
    return created
