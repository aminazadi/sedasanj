"""Deliver a finished scheduled report to messenger chats, once per `(run, chat, format)`.

Three ideas hold this module together:

1. **Staging happens inside the transaction that decides the run's fate.** `stage_for_run` is
   called from `generate_scheduled_report` while the run row is still locked, so a crash between
   "the report succeeded" and "the deliveries were staged" cannot lose a delivery, and a retryable
   failure stages nothing at all (otherwise a report that finally succeeds has already sent three
   failure notices).

2. **The insert is the claim.** `idx_scheduled_report_deliveries_dedupe` is unique on
   `(run_id, platform, chat_id, format)`. Staging twice is a no-op, and two workers racing on one
   row cannot both send. Work is then staged through `outbox.stage`, so the delivery job survives
   the API process that created it.

3. **A retry only happens when the platform definitely did not accept the message.**
   `SendResult.retryable` already encodes that; a read timeout is `messenger_send_timeout` and is
   recorded `failed` with `error_detail='unknown'` and never retried, because Telegram and Bale
   accept no client idempotency key and a retry would deliver the report twice.

Destinations are snapshotted into the row (`destination`), not re-resolved at send time: the
admin chose a role, and the members of that role when the report ran are the ones who should get
it. A recipient with no linked chat becomes `skipped`, never a failed run.
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import session_scope
from app.metrics import messenger_delivery_seconds, messenger_delivery_total
from app.models import (
    MessengerChatLink,
    ScheduledReport,
    ScheduledReportDelivery,
    ScheduledReportRun,
    User,
)
from app.services import document_pdf, outbox, queue, report_export, report_share, sms_notify
from app.services.call_export import TEHRAN, to_jalali
from app.services.messenger import health as messenger_health
from app.services.messenger import ingress as messenger_ingress
from app.services.messenger.base import SEND_OK, code_for
from app.services.messenger.chunking import clean_text, text_length, with_footer
from app.services.report_delivery_config import DeliveryConfig
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

# A report delivery is worth three tries. More than that on a chat that has been blocked for a
# week is noise, not persistence.
MAX_ATTEMPTS = 3
BACKOFF_BASE_MINUTES = 5
# The error codes after which retrying is pointless, so the row ends `failed` immediately.
TERMINAL_CODES = frozenset(
    {
        "messenger_bot_token_invalid",
        "messenger_chat_unreachable",
        "messenger_not_linked",
        "messenger_file_too_large",
        "messenger_platform_unsupported",
        "messenger_send_timeout",  # status unknown: a retry could deliver twice
    }
)


def _window(zone: ZoneInfo, run: ScheduledReportRun) -> str:
    return f"{to_jalali(run.from_date, zone)} تا {to_jalali(run.to_date, zone)}"


def _zone(name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(name or TEHRAN.key)
    except (ValueError, ZoneInfoNotFoundError):
        return TEHRAN


async def _role_links(
    session: AsyncSession, tenant_id: UUID, platform: str, role: str
) -> list[MessengerChatLink]:
    """Every linked chat belonging to a member of `role`, newest link first per user."""
    rows = await session.execute(
        select(MessengerChatLink)
        .join(User, User.id == MessengerChatLink.user_id)
        .where(
            MessengerChatLink.tenant_id == tenant_id,
            MessengerChatLink.platform == platform,
            MessengerChatLink.status == "linked",
            User.role == role,
        )
        .order_by(MessengerChatLink.linked_at.desc())
    )
    return list(rows.scalars())


async def _link_rows(
    session: AsyncSession, tenant_id: UUID, link_ids: list[UUID]
) -> list[MessengerChatLink]:
    """The named links, still linked. A revoked or deleted one simply produces no destination."""
    if not link_ids:
        return []
    rows = await session.execute(
        select(MessengerChatLink).where(
            MessengerChatLink.tenant_id == tenant_id,
            MessengerChatLink.control_link_id.in_(link_ids),
            MessengerChatLink.status == "linked",
        )
    )
    return list(rows.scalars())


async def stage_for_run(session: AsyncSession, run: ScheduledReportRun, outcome: str) -> int:
    """Create the delivery rows for a terminal run, and return how many are sendable.

    `outcome` is `success|error`. A retryable failure must never call this: pass only the branch
    that gives up. Returns 0 when the report has no delivery configured, which is the common case.

    Nothing here may fail the run: the report is finished and its content saved, and a delivery
    problem is something the deliveries ledger reports, not a reason to retry generation.
    """
    try:
        return await _stage(session, run, outcome)
    except Exception:  # noqa: BLE001 - a staged-delivery error must not undo a finished report
        logger.exception(
            "report delivery staging failed",
            extra={
                "extra_fields": {
                    "run_id": str(run.id),
                    "tenant_id": str(run.tenant_id),
                    "outcome": outcome,
                }
            },
        )
        return 0


async def _stage(session: AsyncSession, run: ScheduledReportRun, outcome: str) -> int:
    report = (
        await session.execute(
            select(ScheduledReport).where(
                ScheduledReport.id == run.report_id,
                ScheduledReport.tenant_id == run.tenant_id,
            )
        )
    ).scalar_one_or_none()
    config = DeliveryConfig.parse(report.delivery if report is not None else {})
    if outcome == "success" and config.sms_to_admins:
        await outbox.stage(
            session,
            tenant_id=run.tenant_id,
            queue_name=queue.QUEUE_NOTIFY,
            function_name=queue.JOB_REPORT_SMS,
            payload={"tenant_id": str(run.tenant_id), "run_id": str(run.id)},
        )
    wanted = config.wants_success() if outcome == "success" else config.wants_failure()
    if not wanted:
        return 0

    # One row per destination, per format. Two channels naming the same chat (two linked accounts
    # on one group, or a chat and a role covering it) produce one row: the unique index would
    # reject the second insert anyway, so dedupe here and keep the first label.
    destinations: dict[tuple[str, str], dict[str, Any]] = {}
    # The channels whose chat no longer resolves to a live link. Reported once, in the digest.
    missing: list[str] = []

    def add(link: MessengerChatLink, label: str | None) -> None:
        destinations.setdefault(
            (link.platform, link.chat_id),
            {
                "control_link_id": str(link.control_link_id),
                "chat_type": link.chat_type,
                "label": label,
            },
        )

    named = [c.link_id for c in config.channels if c.kind == "link"]
    for channel in config.channels:
        if channel.kind == "link":
            continue
        links = await _role_links(session, run.tenant_id, channel.platform, channel.role)
        for link in links:
            add(link, link.title or channel.role)
        if not links:
            logger.info(
                "report delivery role has no linked chat",
                extra={
                    "extra_fields": {
                        "run_id": str(run.id),
                        "tenant_id": str(run.tenant_id),
                        "platform": channel.platform,
                        "role": channel.role,
                    }
                },
            )
    labels = {c.link_id: c.label for c in config.channels if c.kind == "link"}
    live = await _link_rows(session, run.tenant_id, named)
    for link in live:
        add(link, labels.get(link.control_link_id) or link.title)
    live_ids = {link.control_link_id for link in live}
    missing = [labels.get(link_id) or str(link_id) for link_id in named if link_id not in live_ids]

    staged = 0
    added: list[ScheduledReportDelivery] = []
    for (platform_name, chat_id), destination in destinations.items():
        for fmt in config.formats:
            row = await _insert_delivery(
                session,
                run=run,
                destination=destination,
                platform_name=platform_name,
                chat_id=chat_id,
                fmt=fmt,
            )
            if row is not None:
                added.append(row)
                staged += 1
    for row in added:
        await outbox.stage(
            session,
            tenant_id=run.tenant_id,
            queue_name=queue.QUEUE_NOTIFY,
            function_name=queue.JOB_REPORT_DELIVERY,
            payload={"tenant_id": str(run.tenant_id), "delivery_id": str(row.id)},
            available_at=row.next_attempt_at,
        )

    # The digest is for the outcome the admin is not otherwise told about: a successful report that
    # arrived does not need a second message announcing itself, and a channel that lost its link
    # cannot be told anything at all. A *failed* run is the case that needs it — the report exists
    # nowhere — so it goes to every channel that still resolves, whoever is left.
    if outcome != "success" and config.digest_on_failure:
        await _stage_digest(session, run=run, destinations=destinations, missing=missing)
    return staged


async def _stage_digest(
    session: AsyncSession,
    *,
    run: ScheduledReportRun,
    destinations: dict[tuple[str, str], dict[str, Any]],
    missing: list[str],
) -> int:
    """One report row per (platform, chat), through the same rows and the same retry loop.

    Where to put it had to be one of two things: a new table, or this ledger with a format a run
    never stages otherwise. The ledger already owns the send, the retry and the attempt budget, so
    the digest borrows them with `format='text'` — a value no saved config can contain, which is
    what keeps it from colliding with a real delivery in the unique index.
    """
    if not destinations:
        return 0
    zone = _zone(run.timezone)
    body = report_export.failure_digest(
        title=run.title or run.name,
        window=_window(zone, run),
        error_code=run.error_code,
        error_detail=run.error_detail,
        panel_url=_panel_url(run),
        missing=missing,
    )
    by_platform: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for (platform_name, chat_id), destination in destinations.items():
        by_platform.setdefault(platform_name, []).append((chat_id, destination))
    staged = 0
    for platform_name, chats in by_platform.items():
        key = _cache_key(run.tenant_id, run.id, f"digest-{platform_name}")
        try:
            await get_storage().put(key, body.encode("utf-8"), "text/plain; charset=utf-8")
        except Exception:  # noqa: BLE001 - the digest is a courtesy; it must not fail staging
            logger.warning(
                "failure digest could not be stored",
                extra={"extra_fields": {"run_id": str(run.id), "platform": platform_name}},
            )
            continue
        for chat_id, destination in chats:
            digest = dict(destination, kind="digest")
            row = await _insert_delivery(
                session,
                run=run,
                destination=digest,
                platform_name=platform_name,
                chat_id=chat_id,
                fmt="markdown",
            )
            if row is None:
                continue
            staged += 1
            await outbox.stage(
                session,
                tenant_id=run.tenant_id,
                queue_name=queue.QUEUE_NOTIFY,
                function_name=queue.JOB_REPORT_DELIVERY,
                payload={"tenant_id": str(run.tenant_id), "delivery_id": str(row.id)},
                available_at=row.next_attempt_at,
            )
    logger.info(
        "failure digest staged",
        extra={
            "extra_fields": {
                "run_id": str(run.id),
                "digests": staged,
                "missing_channels": len(missing),
            }
        },
    )
    return staged


async def _insert_delivery(
    session: AsyncSession,
    *,
    run: ScheduledReportRun,
    destination: dict[str, Any],
    platform_name: str,
    chat_id: str,
    fmt: str,
) -> ScheduledReportDelivery | None:
    statement = (
        pg_insert(ScheduledReportDelivery)
        .values(
            tenant_id=run.tenant_id,
            run_id=run.id,
            report_id=run.report_id,
            destination=destination,
            platform=platform_name,
            chat_id=chat_id,
            chat_type=destination.get("chat_type") or "private",
            recipient_label=str(destination.get("label") or "")[:200] or None,
            format=fmt,
            status="pending",
        )
        .on_conflict_do_nothing(
            index_elements=["run_id", "platform", "chat_id", "format"],
        )
        .returning(ScheduledReportDelivery.id)
    )
    new_id = (await session.execute(statement)).scalar_one_or_none()
    if new_id is None:
        return None  # already staged (or already sent) by an earlier attempt
    return await session.get(ScheduledReportDelivery, new_id)


async def stage_retry(
    session: AsyncSession, row: ScheduledReportDelivery, *, now: datetime | None = None
) -> bool:
    """Give a failed delivery its next attempt, or retire it. Returns whether it was queued.

    `attempts` is already incremented by the caller that claimed the row — counting it again here
    would spend one attempt of the budget per failure rather than per try.
    """
    now = now or datetime.now(UTC)
    if row.error_code in TERMINAL_CODES or int(row.attempts or 0) >= MAX_ATTEMPTS:
        row.status = "failed"
        row.next_attempt_at = None
        return False
    delay = BACKOFF_BASE_MINUTES * (3 ** (row.attempts - 1))
    row.status = "pending"
    row.next_attempt_at = now + timedelta(minutes=delay)
    await outbox.stage(
        session,
        tenant_id=row.tenant_id,
        queue_name=queue.QUEUE_NOTIFY,
        function_name=queue.JOB_REPORT_DELIVERY,
        payload={"tenant_id": str(row.tenant_id), "delivery_id": str(row.id)},
        available_at=row.next_attempt_at,
    )
    return True


async def refresh_pending_gauge() -> dict[str, int]:
    """Set `cbi_messenger_pending` per platform from one grouped count. Called by the sweep.

    A gauge rather than a counter because what an operator needs to know is how many rows are
    waiting *now*; a counter would drift the moment a worker died mid-send.
    """
    from app.metrics import messenger_pending

    async with session_scope(None, staff=True) as session:
        rows = await session.execute(
            text(
                "SELECT platform, count(*) FROM scheduled_report_deliveries "
                "WHERE status IN ('pending','sending') GROUP BY platform"
            )
        )
        counts = {str(platform): int(total) for platform, total in rows.all()}
    for platform, total in counts.items():
        messenger_pending.labels(platform=platform).set(total)
    # A platform with nothing waiting must go back to zero; a set() only on the rows that exist
    # would leave the last non-zero value frozen forever.
    for platform in ("telegram", "bale", "rubika", "soroush"):
        if platform not in counts:
            messenger_pending.labels(platform=platform).set(0)
    return counts


async def due_delivery_ids(limit: int = 50) -> list[tuple[UUID, UUID]]:
    """Rows ready for another attempt, across tenants. The sweep cron's only query."""
    async with session_scope(None, staff=True) as session:
        rows = await session.execute(
            text(
                "SELECT tenant_id, id FROM scheduled_report_deliveries "
                "WHERE status = 'pending' AND next_attempt_at IS NOT NULL "
                "AND next_attempt_at <= now() ORDER BY next_attempt_at LIMIT :limit"
            ),
            {"limit": limit},
        )
        return [(UUID(str(tenant)), UUID(str(row_id))) for tenant, row_id in rows.all()]


# ---------------------------------------------------------------------------------- rendering


def _cache_key(tenant_id: UUID, run_id: UUID, fmt: str) -> str:
    return f"messenger/{tenant_id}/{run_id}/{fmt}"


async def _render_once(run: ScheduledReportRun, fmt: str) -> bytes:
    """The report's bytes, rendered once per `(run, format)` and cached in object storage.

    Two costs make this necessary: `document_pdf.render` takes a process-wide lock, and a report
    staged for ten chats would otherwise be rendered ten times at the same cron tick.
    """
    from starlette.concurrency import run_in_threadpool

    from app.services.storage import get_storage

    storage = get_storage()
    key = _cache_key(run.tenant_id, run.id, fmt)
    try:
        return await storage.get(key)
    except Exception:  # noqa: BLE001 - a cache miss is the normal first case, in every backend
        pass
    zone = _zone(run.timezone)
    window = _window(zone, run)
    title = run.title or run.name
    if fmt == "pdf":
        document = report_export.document_for(
            title=title,
            run_name=run.name,
            window=window,
            zone_key=zone.key,
            content=run.content or "",
            charts=run.charts,
        )
        content = await run_in_threadpool(document_pdf.render, document)
    elif fmt == "xlsx":
        content = await run_in_threadpool(
            report_export.xlsx, title=title, window=window, content=run.content or ""
        )
    else:  # pragma: no cover - markdown is sent as text, never as bytes
        raise ValueError(f"unsupported reported format {fmt}")
    await storage.put(key, content, report_export.MEDIA_TYPES[fmt])
    return content


async def queue_report_sms(tenant_id: UUID, run_id: UUID) -> int:
    async with session_scope(tenant_id) as session:
        run = (
            await session.execute(
                select(ScheduledReportRun.id).where(
                    ScheduledReportRun.tenant_id == tenant_id,
                    ScheduledReportRun.id == run_id,
                    ScheduledReportRun.status == "succeeded",
                )
            )
        ).scalar_one_or_none()
    if run is None:
        return 0
    return await sms_notify.enqueue_for_org_admins(
        tenant_id,
        sms_notify.REPORT_READY,
        {"RUN_ID": run_id},
        f"scheduled-report-ready:{run_id}",
    )


def _panel_url(run: ScheduledReportRun) -> str:
    base = get_settings().public_app_url.rstrip("/")
    return f"{base}/scheduled-reports/runs/{run.id}"


# ------------------------------------------------------------------------------------- sending


async def _deliver_one(row: ScheduledReportDelivery, run: ScheduledReportRun) -> None:
    """Send one row and write the outcome back. Never raises: the row's status is the record."""
    started = time.monotonic()
    payload = (row.destination or {}).get("control_link_id")
    control_link_id = UUID(str(payload)) if payload else None
    target = await messenger_ingress.open_chat_by_link(control_link_id) if control_link_id else None
    bot_id = target.bot.id if target is not None else None
    if target is None:
        outcome = (False, "messenger_not_linked")
    elif (row.destination or {}).get("kind") == "digest":
        try:
            digest_key = _cache_key(run.tenant_id, run.id, f"digest-{row.platform}")
            body = (await get_storage().get(digest_key)).decode("utf-8")
        except Exception:  # noqa: BLE001 - a digest whose text is gone is a failed send
            outcome = (False, "messenger_send_failed")
        else:
            body = clean_text(body)
            if text_length(body) > target.capabilities.summary_text_chars:
                body = with_footer(
                    body,
                    f"جزئیات گزارش در پنل:\n{_panel_url(run)}",
                    target.capabilities.summary_text_chars,
                )
            sent, reason = await messenger_ingress.deliver(target, [body])
            outcome = (sent, SEND_OK if sent else reason)
    elif row.format == "markdown":
        zone = _zone(run.timezone)
        text_body = report_export.text(
            title=run.title or run.name,
            window=_window(zone, run),
            content=(run.content or "").strip(),
            report_url=report_share.url(run.tenant_id, run.id),
            max_chars=target.capabilities.summary_text_chars,
            base_url=get_settings().public_app_url,
        )
        sent, reason = await messenger_ingress.deliver(target, [text_body])
        outcome = (sent, SEND_OK if sent else reason)
    else:
        try:
            content = await _render_once(run, row.format)
        except Exception:  # noqa: BLE001 - a render failure is a failed delivery, not a crash loop
            logger.warning(
                "report delivery render failed",
                extra={
                    "extra_fields": {
                        "run_id": str(run.id),
                        "delivery_id": str(row.id),
                        "format": row.format,
                    }
                },
            )
            outcome = (False, "messenger_send_failed")
        else:
            result = await messenger_ingress.deliver_file(
                target,
                report_export.outbound_file(
                    title=run.title or run.name, run_id=run.id, fmt=row.format, content=content
                ),
                # Only Rubika uploads separately, and only a successful upload leaves an id worth
                # reusing; for the other platforms this is None and the bytes go with the send.
                file_id=row.file_id,
                caption=report_export.view_link(report_share.url(run.tenant_id, run.id)),
            )
            outcome = (result.ok, result.reason)
            row.provider_message_id = result.message_id
            row.file_id = result.file_id
    sent, reason = outcome
    kind = (
        "text"
        if row.format == "markdown" or (row.destination or {}).get("kind") == "digest"
        else "document"
    )
    messenger_delivery_seconds.labels(platform=row.platform, kind=kind).observe(
        time.monotonic() - started
    )
    now = datetime.now(UTC)
    if sent:
        messenger_delivery_total.labels(
            platform=row.platform, format=row.format, result="sent"
        ).inc()
        row.status, row.sent_at, row.error_code, row.error_detail = (
            "sent",
            now,
            None,
            None,
        )
        row.next_attempt_at = None
    else:
        row.error_code = _code(reason)
        row.error_detail = _detail(row.error_code)
        messenger_delivery_total.labels(
            platform=row.platform, format=row.format, result=row.error_code
        ).inc()
        if row.error_code in TERMINAL_CODES:
            row.status = "failed"
            row.next_attempt_at = None
    # Only a real send has a bot to judge; `messenger_not_linked` says nothing about the token. The
    # call opens its own control session, so it happens after this row's outcome is decided and can
    # only ever cost a log line if it fails.
    if bot_id is not None:
        await messenger_health.record_send(
            platform=row.platform, bot_id=bot_id, ok=sent, reason=reason
        )


def _code(reason: str) -> str:
    """A send reason (`provider_unreachable`) or an already-final code (`messenger_not_linked`)."""
    return reason if reason.startswith("messenger_") else code_for(reason)


def _detail(code: str) -> str:
    actions = {
        "messenger_bot_token_invalid": (
            "توکن ربات معتبر نیست؛ توکن را در تنظیمات پیام‌رسان به‌روز کنید."
        ),
        "messenger_chat_unreachable": "گفتگو در دسترس نیست؛ ربات را دوباره به گفتگو اضافه کنید.",
        "messenger_not_linked": (
            "این گفتگو دیگر به سازمان متصل نیست؛ در صفحهٔ ربات‌های پیام‌رسان دوباره متصلش کنید."
        ),
        "messenger_file_too_large": (
            "فایل برای این پیام‌رسان بزرگ است؛ قالب خلاصهٔ متنی را انتخاب کنید."
        ),
        "messenger_send_timeout": (
            "وضعیت ارسال نامشخص است؛ برای جلوگیری از ارسال تکراری دوباره تلاش نمی‌شود."
        ),
    }
    return actions.get(code, "ارسال به پیام‌رسان ناموفق بود؛ در آرشیو گزارش‌ها تلاش را تکرار کنید.")


async def deliver_one(tenant_id: UUID, delivery_id: UUID) -> str:
    """Process one delivery row. Returns the terminal status, for the job's log line."""
    # `skip_locked` is what makes the nightly sweep safe: `report_delivery_cron` and a freshly
    # staged job can hold the same row at once, and blocking the sweep on a row another worker is
    # mid-send with would stall every later row behind a slow 120 s upload.
    async with session_scope(tenant_id) as session:
        row = (
            await session.execute(
                select(ScheduledReportDelivery)
                .where(
                    ScheduledReportDelivery.id == delivery_id,
                    ScheduledReportDelivery.tenant_id == tenant_id,
                )
                .with_for_update(skip_locked=True)
            )
        ).scalar_one_or_none()
        if row is None:
            return "missing"
        if row.status not in ("pending", "sending"):
            return row.status
        run = await session.get(ScheduledReportRun, row.run_id)
        if run is None:
            row.status = "skipped"
            row.error_detail = "گزارش این ارسال حذف شده است."
            return "skipped"
        # Claim it before any network call, so a second worker cannot pick the same row up.
        row.status = "sending"
        row.attempts = int(row.attempts or 0) + 1
        await _deliver_one(row, run)
        if row.status == "sending":
            row.status = "pending"  # left 'sending' only on an unexpected path
        if row.status == "pending":
            queued = await stage_retry(session, row)
            if not queued:
                row.status = "failed"
        return row.status
