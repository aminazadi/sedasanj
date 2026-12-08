"""Event notification SMS through admin-managed SMS providers.

Callers ``enqueue`` a delivery (idempotent by ``dedupe_key``, never raises); the notify worker
calls ``deliver_pending`` every minute.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import control_session_scope, session_scope
from app.errors import ApiError
from app.models import SmsDelivery, SmsTemplate, User
from app.services import demo_settings, negin_sms, report_share
from app.services.phone_identity import normalize_mobile
from app.services.smsir import SmsDeliveryError, send_template

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
REPORT_READY = "scheduled_report_ready"


@dataclass(frozen=True)
class SmsEvent:
    key: str
    title: str  # Persian label shown in admin
    values: tuple[str, ...]  # canonical value keys a template may use


EVENTS: dict[str, SmsEvent] = {
    event.key: event
    for event in (
        SmsEvent(REPORT_READY, "آماده‌شدن گزارش زمان‌بندی‌شده", ("PART1", "PART2", "PART3")),
        SmsEvent("welcome", "خوش‌آمدگویی پس از ثبت‌نام", ("ORG",)),
        SmsEvent("payment_success", "پرداخت موفق", ("ORG", "AMOUNT", "ORDER")),
        SmsEvent("renewal_due", "نزدیک‌شدن سررسید تمدید", ("ORG", "DAYS", "DATE")),
        SmsEvent("trial_ending", "نزدیک‌شدن پایان دوره آزمایشی", ("ORG", "DAYS", "DATE")),
        SmsEvent("subscription_grace", "ورود به مهلت تمدید", ("ORG", "DATE")),
        SmsEvent("subscription_expired", "پایان اشتراک", ("ORG",)),
        SmsEvent("minutes_80", "مصرف ۸۰٪ دقیقه‌های پلن", ("ORG", "PERCENT", "REMAINING")),
        SmsEvent("minutes_95", "مصرف ۹۵٪ دقیقه‌های پلن", ("ORG", "PERCENT", "REMAINING")),
        SmsEvent("minutes_exhausted", "اتمام اعتبار دقیقه", ("ORG",)),
        SmsEvent("tokens_80", "مصرف ۸۰٪ توکن هوش مصنوعی", ("ORG", "PERCENT", "REMAINING")),
        SmsEvent("tokens_95", "مصرف ۹۵٪ توکن هوش مصنوعی", ("ORG", "PERCENT", "REMAINING")),
        SmsEvent("tokens_exhausted", "اتمام توکن هوش مصنوعی", ("ORG",)),
        SmsEvent(
            "storage_capacity_warning", "نزدیک‌شدن به سقف فضای ابری", ("ORG", "PERCENT", "REMAINING")
        ),
        SmsEvent("storage_term_ending", "نزدیک‌شدن پایان پلن فضای ابری", ("ORG", "DAYS", "DATE")),
        SmsEvent(
            "storage_gift_decreasing", "کاهش زمان‌بندی‌شدهٔ فضای هدیه", ("ORG", "DAYS", "DATE", "GIFT")
        ),
        SmsEvent("jalase_welcome", "خوش‌آمدگویی پس از ثبت‌نام جلسه‌نگار", ("NAME",)),
        SmsEvent("jalase_broadcast", "پیام گروهی به کاربران جلسه‌نگار", ("NAME", "MESSAGE")),
    )
}


async def enqueue_delivery(
    session: AsyncSession,
    event_key: str,
    mobile: str,
    params: dict[str, Any],
    dedupe_key: str,
    tenant_id: UUID | None,
) -> bool:
    """Insert a delivery in the caller's transaction."""
    if event_key not in EVENTS:
        raise ValueError(f"unknown sms event {event_key}")
    number = normalize_mobile(mobile)
    if event_key == REPORT_READY:
        if tenant_id is None:
            raise ValueError("report SMS requires a tenant")
        clean = {"RUN_ID": str(UUID(str(params.get("RUN_ID"))))}
    else:
        clean = {
            key: str(value) for key, value in params.items() if key in EVENTS[event_key].values
        }
    result = await session.execute(
        insert(SmsDelivery)
        .values(
            event_key=event_key,
            tenant_id=tenant_id,
            mobile=number,
            params=clean,
            dedupe_key=dedupe_key,
        )
        .on_conflict_do_nothing(index_elements=["dedupe_key"])
        .returning(SmsDelivery.id)
    )
    return result.first() is not None


async def enqueue(
    event_key: str,
    mobile: str,
    params: dict[str, Any],
    dedupe_key: str,
    *,
    tenant_id: UUID | None = None,
) -> bool:
    """Queue one SMS; True when a new delivery was created.  Never raises."""
    try:
        async with control_session_scope() as session:
            return await enqueue_delivery(session, event_key, mobile, params, dedupe_key, tenant_id)
    except (ApiError, ValueError):
        logger.warning("sms not queued", extra={"extra_fields": {"event": event_key}})
    except Exception:  # noqa: BLE001 - a notification must never break the business action
        logger.exception("sms enqueue failed", extra={"extra_fields": {"event": event_key}})
    return False


async def org_admin_mobiles(session: AsyncSession, tenant_id: UUID) -> set[str]:
    mobiles = await session.scalars(
        select(User.mobile_number).where(
            User.tenant_id == tenant_id,
            User.role == "org_admin",
            User.mobile_number.is_not(None),
        )
    )
    return {value for value in mobiles if value}


async def enqueue_for_org_admins(
    tenant_id: UUID, event_key: str, params: dict[str, Any], dedupe_key: str
) -> int:
    """Queue the SMS for every organization admin that has a mobile number."""
    try:
        async with session_scope(tenant_id) as session:
            mobiles = await org_admin_mobiles(session, tenant_id)
    except Exception:  # noqa: BLE001
        logger.exception("sms recipients lookup failed")
        return 0
    created = 0
    for mobile in sorted(mobiles):
        if await enqueue(event_key, mobile, params, f"{dedupe_key}:{mobile}", tenant_id=tenant_id):
            created += 1
    return created


def build_parameters(template: SmsTemplate, params: dict[str, Any]) -> dict[str, str]:
    mapping = template.parameters if isinstance(template.parameters, dict) else {}
    return {str(name): str(params.get(str(source), "")) for name, source in mapping.items()}


SMS_VARIABLE = re.compile(r"\{([A-Za-z][A-Za-z0-9_]*)\}")


def configured(template: SmsTemplate) -> bool:
    if template.mode == "negin_text":
        return bool(template.message_text.strip())
    if template.mode == "negin_template":
        return template.negin_template_index is not None
    return bool(template.template_id)


async def send_event(
    mobile: str, template: SmsTemplate, params: dict[str, Any], settings: demo_settings.DemoSettings
) -> None:
    if template.mode == "negin_text":
        message = SMS_VARIABLE.sub(
            lambda match: str(params.get(match[1], "")), template.message_text
        )
        await negin_sms.send(mobile, settings, message=message)
    elif template.mode == "negin_template":
        parameters = build_parameters(template, params)
        ordered_keys = [str(index) for index in range(len(parameters))]
        if template.negin_template_index is None or parameters.keys() != set(ordered_keys):
            raise negin_sms.NeginSmsError("invalid saved template configuration")
        await negin_sms.send(
            mobile,
            settings,
            template_index=template.negin_template_index,
            values=[parameters[key] for key in ordered_keys],
        )
    else:
        assert template.template_id is not None
        await send_template(
            mobile, template.template_id, build_parameters(template, params), settings
        )


class InvalidReportReference(ValueError):
    pass


def delivery_parameters(
    event_key: str, tenant_id: UUID | None, params: dict[str, Any]
) -> dict[str, Any]:
    if event_key != REPORT_READY:
        return params
    try:
        run_id = UUID(str(params.get("RUN_ID")))
    except ValueError as exc:
        raise InvalidReportReference from exc
    if tenant_id is None:
        raise InvalidReportReference
    parts = report_share.parts(tenant_id, run_id)
    return dict(zip(EVENTS[REPORT_READY].values, parts, strict=True))


async def deliver_pending(limit: int = 50) -> dict[str, int]:
    """Send queued SMS.  Idempotent: a row is claimed (attempts + 1) before the provider call."""
    counts = {"sent": 0, "failed": 0, "skipped": 0, "unknown": 0, "retry": 0}
    async with control_session_scope() as session:
        settings = await demo_settings.load(session)
        ids = (
            await session.scalars(
                select(SmsDelivery.id)
                .where(SmsDelivery.status == "pending", SmsDelivery.attempts < MAX_ATTEMPTS)
                .order_by(SmsDelivery.created_at)
                .limit(limit)
            )
        ).all()
    deadline = time.monotonic() + 45
    for delivery_id in ids:
        if time.monotonic() >= deadline:
            break
        async with control_session_scope() as session:
            row = (
                await session.scalars(
                    update(SmsDelivery)
                    .where(
                        SmsDelivery.id == delivery_id,
                        SmsDelivery.status == "pending",
                        SmsDelivery.attempts < MAX_ATTEMPTS,
                    )
                    .values(status="unknown", attempts=SmsDelivery.attempts + 1)
                    .returning(SmsDelivery)
                )
            ).one_or_none()
            if row is None:
                continue
            tenant_id, event_key, mobile = row.tenant_id, row.event_key, row.mobile
            params = dict(row.params or {})
            template = await session.get(SmsTemplate, event_key)
        status, error, sent = "pending", None, None
        try:
            if template is None or not template.enabled or not configured(template):
                status, error = "skipped", "SMS configuration missing or disabled"
            else:
                params = delivery_parameters(event_key, tenant_id, params)
                await send_event(mobile, template, params, settings)
                status, sent = "sent", datetime.now(UTC)
        except InvalidReportReference:
            status, error = "skipped", "invalid scheduled report reference"
        except (SmsDeliveryError, negin_sms.NeginSmsError) as exc:
            error = str(exc)[:200]
            if exc.unknown:
                status = "unknown"  # The provider may have accepted the send.
            elif not exc.retryable:
                status = "failed"
        async with control_session_scope() as session:
            current = await session.get(SmsDelivery, delivery_id)
            if current is None:
                continue
            if status == "pending" and current.attempts >= MAX_ATTEMPTS:
                status = "failed"
            current.status, current.last_error, current.sent_at = status, error, sent
        counts[status if status != "pending" else "retry"] += 1
    return counts
