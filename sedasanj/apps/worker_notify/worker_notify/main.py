from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import httpx
from arq import cron, func
from arq.connections import RedisSettings
from sqlalchemy import select, text, update

from app.config import get_settings
from app.db import dispose_engine, resolve_tenant_for_call, session_scope
from app.logging import configure_logging, log_context
from app.metrics import audio_cleanup_total, start_metrics_server, webhook_responses_total
from app.models import (
    Call,
    CallInsight,
    OperatorCallScore,
    SalesInsight,
    Tenant,
    TenantBalanceCache,
    User,
    Webhook,
    WebhookDelivery,
)
from app.services import (
    outbox,
    pipeline,
    progress,
    queue,
    sms_notify,
    usage_alerts,
    webhook_delivery,
)
from app.services.ai_usage import USAGE_WRITE_MAX_TRIES, persist_ai_usage
from app.services.maintenance import (
    expire_abandoned_receivings,
    expire_commerce_state,
    prepare_renewal_orders,
    reconcile_stuck_calls,
    refresh_failure_gauge,
    refresh_queue_depth,
    release_abandoned_reservations,
    run_retention,
    settle_stuck_meetings,
)
from app.services.payments import reconcile_pending
from app.services.subscription_notices import send_due_notices
from worker_notify.mailer import send_email

logger = logging.getLogger(__name__)

EVENTS = ("call.complete", "call.failed", "balance.low", "sales.insight")


async def _build_payload(
    event: str, call_id: UUID, tenant_id: UUID
) -> tuple[UUID, dict[str, Any]] | None:
    async with session_scope(tenant_id) as session:
        call = await session.get(Call, call_id)
        if call is None:
            return None
        insight = (
            await session.execute(
                select(CallInsight).where(
                    CallInsight.call_id == call_id, CallInsight.tenant_id == call.tenant_id
                )
            )
        ).scalar_one_or_none()
        sales = await session.get(SalesInsight, call_id)
        score = (
            await session.execute(
                select(OperatorCallScore)
                .where(
                    OperatorCallScore.call_id == call_id,
                    OperatorCallScore.status == "succeeded",
                )
                .order_by(OperatorCallScore.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        data: dict[str, Any] = {
            "caller_number": call.caller_number,
            "duration_ms": call.duration_ms,
            "summary": insight.summary if insight else None,
            "sentiment": insight.sentiment if insight else None,
            "sentiment_profile": insight.sentiment_profile if insight else None,
            "intent": insight.intent if insight else None,
            "campaign_id": call.campaign_id,
            "source": call.source,
            "external_reference": call.external_reference,
            "sales": {
                "funnel_stage": sales.funnel_stage,
                "outcome": sales.outcome,
                "certainty": sales.certainty,
                "confidence": sales.confidence,
                "product": sales.product,
                "objections": sales.objections,
                "win_loss_reason": sales.win_loss_reason,
                "next_action": sales.next_action,
                "next_action_due_at": sales.next_action_due_at.isoformat()
                if sales.next_action_due_at
                else None,
                "evidence": sales.evidence,
            }
            if sales
            else None,
            "operator_score": score.total_score if score else None,
        }
        if event == "call.failed":
            data["error_code"] = call.error_code
        return call.tenant_id, {
            "version": webhook_delivery.PAYLOAD_VERSION,
            "event": event,
            "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tenant_id": str(call.tenant_id),
            "call_id": str(call_id),
            "data": data,
        }


async def _post_webhook(
    client: httpx.AsyncClient,
    hook: Webhook,
    payload: dict[str, Any],
    *,
    call_id: UUID | None,
    attempt: int,
) -> webhook_delivery.DeliveryResult:
    delivery_id = webhook_delivery.delivery_id_for(hook.id, str(payload["event"]), call_id)
    result = await webhook_delivery.post(
        client, hook, payload, delivery_id=delivery_id, attempt=attempt
    )
    if result.status_code is None:
        webhook_responses_total.labels(status="error").inc()
    else:
        webhook_responses_total.labels(status=f"{result.status_code // 100}xx").inc()
    return result


async def _active_hooks(tenant_id: UUID, event: str) -> list[Webhook]:
    async with session_scope(tenant_id) as session:
        hooks = (
            (
                await session.execute(
                    select(Webhook).where(Webhook.tenant_id == tenant_id, Webhook.active.is_(True))
                )
            )
            .scalars()
            .all()
        )
    return [hook for hook in hooks if event in hook.events]


# A delivery attempt is claimed by inserting a row with no outcome. If the worker dies
# between the claim and the request, the row stays "in flight"; the next attempt may
# take it over after this window, which must stay well above the HTTP timeout (20s).
CLAIM_STALE_AFTER = timedelta(minutes=5)


def _delivery_key(hook_id: UUID, event: str, call_id: UUID | None) -> str:
    return f"cbi-webhook:{hook_id}:{event}:{call_id or 'none'}"


async def _claim_delivery(
    tenant_id: UUID,
    hook_id: UUID,
    call_id: UUID | None,
    event: str,
    body: dict[str, Any],
    attempt: int,
) -> UUID | None:
    """Reserve the only in-flight attempt for this delivery, or return None.

    The partial unique index `uq_webhook_deliveries_inflight` turns the insert into the
    claim: two workers racing for the same `(webhook, event, call)` cannot both pass.
    Rows that already succeeded are skipped here so a retried job cannot POST twice.
    """
    now = datetime.now(UTC)
    key = _delivery_key(hook_id, event, call_id)
    async with session_scope(tenant_id) as session:
        # Serialise claim against finish for this delivery. Without it a retry could read
        # "not delivered" just before the first attempt commits its 2xx row.
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key)::bigint)"), {"key": key}
        )
        delivered = (
            await session.execute(
                select(WebhookDelivery.id)
                .where(
                    WebhookDelivery.tenant_id == tenant_id,
                    WebhookDelivery.webhook_id == hook_id,
                    WebhookDelivery.event == event,
                    WebhookDelivery.call_id.is_not_distinct_from(call_id),
                    WebhookDelivery.status_code >= 200,
                    WebhookDelivery.status_code < 300,
                )
                .limit(1)
            )
        ).first()
        if delivered is not None:
            return None
        inflight = (
            await session.execute(
                select(WebhookDelivery.id)
                .where(
                    WebhookDelivery.tenant_id == tenant_id,
                    WebhookDelivery.webhook_id == hook_id,
                    WebhookDelivery.event == event,
                    WebhookDelivery.call_id.is_not_distinct_from(call_id),
                    WebhookDelivery.status_code.is_(None),
                    WebhookDelivery.error.is_(None),
                    WebhookDelivery.created_at >= now - CLAIM_STALE_AFTER,
                )
                .limit(1)
            )
        ).first()
        if inflight is not None:
            return None
        await session.execute(
            update(WebhookDelivery)
            .where(
                WebhookDelivery.tenant_id == tenant_id,
                WebhookDelivery.webhook_id == hook_id,
                WebhookDelivery.event == event,
                WebhookDelivery.call_id.is_not_distinct_from(call_id),
                WebhookDelivery.status_code.is_(None),
                WebhookDelivery.error.is_(None),
                WebhookDelivery.created_at < now - CLAIM_STALE_AFTER,
            )
            .values(error="stale claim released", latency_ms=0)
        )
        row = WebhookDelivery(
            webhook_id=hook_id,
            tenant_id=tenant_id,
            call_id=call_id,
            event=event,
            payload=body,
            attempt=attempt,
            delivery_id=webhook_delivery.delivery_id_for(hook_id, event, call_id),
        )
        session.add(row)
        await session.flush()
    return row.id


async def _finish_delivery(
    tenant_id: UUID,
    delivery_row_id: UUID,
    result: webhook_delivery.DeliveryResult,
    next_retry_at: datetime | None,
) -> None:
    async with session_scope(tenant_id) as session:
        row = await session.get(WebhookDelivery, delivery_row_id)
        if row is None:
            return
        # Same lock as the claim, so a retry cannot slip in between the checks and this write.
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key)::bigint)"),
            {"key": _delivery_key(row.webhook_id, row.event, row.call_id)},
        )
        row.status_code = result.status_code
        row.next_retry_at = next_retry_at
        row.error = result.error
        row.latency_ms = result.latency_ms


async def _track_outcome(tenant_id: UUID, hook: Webhook, ok: bool) -> None:
    """Count consecutive failures; disable the webhook and tell the admins at the limit."""
    limit = get_settings().webhook_auto_disable_failures
    disabled = False
    async with session_scope(tenant_id) as session:
        row = await session.get(Webhook, hook.id)
        if row is None:
            return
        if ok:
            row.consecutive_failures = 0
        else:
            row.consecutive_failures += 1
            if row.active and row.consecutive_failures >= limit:
                row.active = False
                row.disabled_at = datetime.now(UTC)
                row.disabled_reason = "consecutive_failures"
                disabled = True
    if disabled:
        await _notify_webhook_disabled(tenant_id, hook.url)


async def _notify_webhook_disabled(tenant_id: UUID, url: str) -> None:
    settings = get_settings()
    async with session_scope(tenant_id) as session:
        admins = (
            (
                await session.execute(
                    select(User).where(User.tenant_id == tenant_id, User.role == "org_admin")
                )
            )
            .scalars()
            .all()
        )
    host = httpx.URL(url).host
    for admin in admins:
        await send_email(
            settings,
            admin.email,
            "وب‌هوک غیرفعال شد — CBI Voice Analytics",
            f"وب‌هوک {host} بعد از {settings.webhook_auto_disable_failures} شکست پیاپی غیرفعال شد. "
            "نشانی و پاسخ سرور مقصد را بررسی کنید و سپس در بخش وب‌هوک‌ها دوباره فعالش کنید.",
        )


async def _notify_balance_low(client: httpx.AsyncClient, tenant_id: UUID) -> str:
    settings = get_settings()
    async with session_scope(tenant_id) as session:
        tenant = (
            await session.execute(select(Tenant).where(Tenant.id == tenant_id))
        ).scalar_one_or_none()
        cache = (
            await session.execute(
                select(TenantBalanceCache).where(TenantBalanceCache.tenant_id == tenant_id)
            )
        ).scalar_one_or_none()
        admins = (
            (
                await session.execute(
                    select(User).where(User.tenant_id == tenant_id, User.role == "org_admin")
                )
            )
            .scalars()
            .all()
        )
    if tenant is None or cache is None:
        return "missing"

    body: dict[str, Any] = {
        "version": webhook_delivery.PAYLOAD_VERSION,
        "event": "balance.low",
        "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tenant_id": str(tenant_id),
        "call_id": None,
        "data": {"balance_seconds": cache.seconds, "balance_toman": cache.toman},
    }
    for hook in await _active_hooks(tenant_id, "balance.low"):
        delivery_row_id = await _claim_delivery(tenant_id, hook.id, None, "balance.low", body, 1)
        if delivery_row_id is None:
            continue
        result = await _post_webhook(client, hook, body, call_id=None, attempt=1)
        await _finish_delivery(tenant_id, delivery_row_id, result, None)
        await _track_outcome(tenant_id, hook, result.ok)

    subject = "هشدار اعتبار کم — CBI Voice Analytics"
    email_body = (
        f"اعتبار باقی‌مانده سازمان {tenant.name}: {cache.seconds // 60} دقیقه "
        f"({cache.toman} تومان). لطفاً حساب را شارژ کنید."
    )
    for admin in admins:
        await send_email(settings, admin.email, subject, email_body)
    return "emailed"


async def deliver_event(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    event = str(payload["event"])
    if event not in EVENTS:
        raise ValueError(f"unknown event {event}")
    client: httpx.AsyncClient = ctx["http"]

    if event == "balance.low":
        return await _notify_balance_low(client, UUID(str(payload["tenant_id"])))

    call_id = UUID(str(payload["call_id"]))
    tenant_hint = UUID(str(payload["tenant_id"])) if payload.get("tenant_id") else None
    resolved_tenant = await resolve_tenant_for_call(call_id, tenant_hint)
    if resolved_tenant is None:
        return "missing"
    built = await _build_payload(event, call_id, resolved_tenant)
    if built is None:
        return "missing"
    tenant_id, body = built
    log_context(tenant_id=str(tenant_id), call_id=str(call_id))

    try:
        deliveries = [(hook, event, body) for hook in await _active_hooks(tenant_id, event)]
        if event == "call.complete" and body["data"].get("sales") is not None:
            sales_body = {**body, "event": "sales.insight"}
            deliveries.extend(
                (hook, "sales.insight", sales_body)
                for hook in await _active_hooks(tenant_id, "sales.insight")
            )
        async with session_scope(tenant_id) as session:
            job = await pipeline.mark_job(
                session, tenant_id=tenant_id, call_id=call_id, kind="notify", status="running"
            )
            if job is None:
                return "missing"
            attempt = job.attempt + 1
            if event == "call.complete":
                await progress.report(
                    session,
                    call_id=call_id,
                    tenant_id=tenant_id,
                    pct=95,
                    detail="در حال ارسال اطلاع‌رسانی",
                    kind="notify",
                )

        failures: list[str] = []
        for hook, delivery_event, delivery_body in deliveries:
            delivery_row_id = await _claim_delivery(
                tenant_id, hook.id, call_id, delivery_event, delivery_body, attempt
            )
            if delivery_row_id is None:
                continue
            result = await _post_webhook(
                client, hook, delivery_body, call_id=call_id, attempt=attempt
            )
            next_retry_at = (
                datetime.now(UTC) + pipeline.backoff_for("notify", attempt)
                if not result.ok
                else None
            )
            await _finish_delivery(tenant_id, delivery_row_id, result, next_retry_at)
            await _track_outcome(tenant_id, hook, result.ok)
            if not result.ok:
                failures.append(f"{hook.url}: {result.error}")

        if failures:
            raise RuntimeError("; ".join(failures)[:1000])

        async with session_scope(tenant_id) as session:
            call = (
                await session.execute(
                    select(Call).where(Call.id == call_id, Call.tenant_id == tenant_id)
                )
            ).scalar_one_or_none()
            if call is not None and event == "call.complete":
                call.status = "complete"
                complete = progress.values_for_status("complete")
                call.progress_pct = int(complete["progress_pct"])
                call.progress_detail = str(complete["progress_detail"])
                call.updated_at = datetime.now(UTC)
            await pipeline.mark_job(
                session, tenant_id=tenant_id, call_id=call_id, kind="notify", status="succeeded"
            )
        return "delivered"
    except asyncio.CancelledError:
        await pipeline.handle_cancellation(
            tenant_id=tenant_id,
            call_id=call_id,
            kind="notify",
        )
        raise
    except Exception as exc:  # noqa: BLE001 - retry policy owns the outcome
        retried = await pipeline.handle_failure(
            tenant_id=tenant_id,
            call_id=call_id,
            kind="notify",
            error_code="notify_failed",
            # Hook URLs often carry tokens and bodies echo customer endpoints: keep the
            # tenant-visible detail short and generic; the full error goes to the log only.
            error_detail="تحویل وب‌هوک ناموفق بود؛ نشانی و پاسخ سرور مقصد را بررسی کنید.",
            event=event,
        )
        logger.warning(
            "webhook delivery failed",
            extra={"extra_fields": {"call_id": str(call_id), "error": repr(exc)[:500]}},
        )
        if not retried:
            logger.error("webhook dead-lettered", extra={"extra_fields": {"call_id": str(call_id)}})
            if event == "call.complete":
                # The analysis is finished and billed; a dead webhook must not leave the call in
                # "billed"/"notified", where the reconciler would re-queue it every minute.
                async with session_scope(tenant_id) as session:
                    call = (
                        await session.execute(
                            select(Call).where(Call.id == call_id, Call.tenant_id == tenant_id)
                        )
                    ).scalar_one_or_none()
                    if call is not None and call.status in {"billed", "notified"}:
                        call.status = "complete"
                        complete = progress.values_for_status("complete")
                        call.progress_pct = int(complete["progress_pct"])
                        call.progress_detail = str(complete["progress_detail"])
                        call.updated_at = datetime.now(UTC)
        return "retry" if retried else "dead_letter"


async def jalase_push_cron(ctx: dict[str, Any]) -> int:
    from app.services.jalase_push_worker import run_batch

    return await run_batch()


async def assistant_exports_cron(ctx: dict[str, Any]) -> str:
    from app.services.assistant_exports import purge_expired

    return f"assistant-exports:{await purge_expired()}"


async def audio_cleanup_cron(ctx: dict[str, Any]) -> str:
    from app.services.audio_lifecycle import purge_audio_deletions

    return f"audio-cleanup:{await purge_audio_deletions()}"


async def storage_retention_cron(ctx: dict[str, Any]) -> str:
    from app.services.storage_retention import sweep

    queued, removed = await sweep()
    return f"storage-retention:{queued}:{removed}"


async def storage_notice_cron(ctx: dict[str, Any]) -> str:
    from app.services.storage_notices import queue_due

    return f"storage-notices:{await queue_due()}"


async def jalase_account_cleanup_cron(ctx: dict[str, Any]) -> str:
    from app.services.jalase_accounts import retry_account_cleanups

    return f"jalase-account-cleanup:{await retry_account_cleanups()}"


async def retention_cron(ctx: dict[str, Any]) -> str:
    deleted = await run_retention()
    purged = await outbox.purge_dispatched()
    return f"retention:{deleted}:outbox:{purged}"


async def deliver_report_message(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    """Send one staged report delivery. The row's status is the record; nothing here raises.

    ARQ would retry a raise, and a retried send is a second copy of the same report in the same
    chat. Retrying is `report_delivery.stage_retry`'s job, because only it knows whether the
    platform definitely did not accept the message.
    """
    from app.services import report_delivery

    tenant_id = UUID(str(payload["tenant_id"]))
    delivery_id = UUID(str(payload["delivery_id"]))
    log_context(tenant_id=str(tenant_id))
    try:
        status = await report_delivery.deliver_one(tenant_id, delivery_id)
    except Exception:  # noqa: BLE001 - a stuck row must not kill the queue
        logger.exception(
            "report delivery crashed",
            extra={"extra_fields": {"tenant_id": str(tenant_id), "delivery_id": str(delivery_id)}},
        )
        return "failed"
    if status != "sent":
        logger.info(
            "report delivery finished",
            extra={"extra_fields": {"delivery_id": str(delivery_id), "status": status}},
        )
    return status


async def deliver_report_sms(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    from app.services.report_delivery import queue_report_sms

    created = await queue_report_sms(UUID(payload["tenant_id"]), UUID(payload["run_id"]))
    return f"report-sms:{created}"


async def report_delivery_cron(ctx: dict[str, Any]) -> str:
    """Pick up rows whose backoff has elapsed: a lost enqueue must not strand a report forever."""
    from app.services import report_delivery

    try:
        await report_delivery.refresh_pending_gauge()
    except Exception:  # noqa: BLE001 - a metric must never stall the sweep that sends reports
        logger.exception("messenger pending gauge refresh failed")
    due = await report_delivery.due_delivery_ids()
    counts: dict[str, int] = {}
    for tenant_id, delivery_id in due:
        try:
            status = await report_delivery.deliver_one(tenant_id, delivery_id)
        except Exception:  # noqa: BLE001 - one bad row must not stall the sweep
            logger.exception(
                "report delivery sweep failed",
                extra={"extra_fields": {"delivery_id": str(delivery_id)}},
            )
            status = "failed"
        counts[status] = counts.get(status, 0) + 1
    return f"report-deliveries:{counts}"


async def reconciler_cron(ctx: dict[str, Any]) -> str:
    requeued = await reconcile_stuck_calls()
    try:
        abandoned = await release_abandoned_reservations()
    except Exception:  # noqa: BLE001 - credit release must not stall other reconciliation
        logger.exception("abandoned reservation sweep failed")
        abandoned = 0
    try:
        await settle_stuck_meetings()
    except Exception:  # noqa: BLE001 - meeting billing repair must not stall reconciliation
        logger.exception("stuck meeting billing sweep failed")
    try:
        abandoned_receivings = await expire_abandoned_receivings()
    except Exception:  # noqa: BLE001 - abandoned uploads must not stall reconciliation
        logger.exception("abandoned receiving sweep failed")
        abandoned_receivings = 0
    try:
        from app.services.jalase_rewards import settle_pending_invites

        await settle_pending_invites()
    except Exception:  # noqa: BLE001 - invite repair must not stall reconciliation
        logger.exception("pending invite settlement failed")
    try:
        expired_subscriptions, expired_grants = await expire_commerce_state()
    except Exception:  # noqa: BLE001 - commerce expiry must not stall other reconciliation
        logger.exception("commerce expiry sweep failed")
        expired_subscriptions, expired_grants = 0, 0
    try:
        renewal_orders = await prepare_renewal_orders()
    except Exception:  # noqa: BLE001 - renewal preparation must not stall other reconciliation
        logger.exception("renewal preparation sweep failed")
        renewal_orders = 0
    try:
        notices_sent = await send_due_notices(
            lambda to, subject, body: send_email(get_settings(), to, subject, body)
        )
    except Exception:  # noqa: BLE001 - notices must not stall other reconciliation
        logger.exception("subscription notice sweep failed")
        notices_sent = 0
    try:
        payment_counts = await reconcile_pending()
    except Exception:  # noqa: BLE001 - the payment sweep must not stall other reconciliation
        logger.exception("payment reconciliation sweep failed")
        payment_counts = {"verified": 0, "settled": 0, "expired": 0, "errors": 1}
    try:
        await usage_alerts.sweep()
    except Exception:  # noqa: BLE001 - usage alerts must not stall other reconciliation
        logger.exception("usage alert sweep failed")
    try:
        sms_counts = await sms_notify.deliver_pending()
        if any(sms_counts.values()):
            logger.info("sms sweep", extra={"extra_fields": sms_counts})
    except Exception:  # noqa: BLE001 - sms must not stall other reconciliation
        logger.exception("sms delivery sweep failed")
    await refresh_failure_gauge()
    await refresh_queue_depth()
    return (
        f"reconciled:{requeued}:abandoned:{abandoned}:receivings:{abandoned_receivings}:"
        f"subscriptions:{expired_subscriptions}:"
        f"grants:{expired_grants}:renewals:{renewal_orders}:notices:{notices_sent}:"
        f"payments:{payment_counts['verified']}/{payment_counts['settled']}/"
        f"{payment_counts['expired']}/{payment_counts['errors']}"
    )


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging("worker-notify", settings.log_level)
    for result in ("deleted", "database_error", "storage_error", "invalid_location"):
        audio_cleanup_total.labels(result=result)
    start_metrics_server(settings)
    ctx["http"] = httpx.AsyncClient(timeout=20.0, follow_redirects=False)
    try:
        recovered = await reconcile_stuck_calls()
        if recovered:
            logger.warning(
                "recovered stale calls on startup",
                extra={"extra_fields": {"calls": recovered}},
            )
    except Exception:  # noqa: BLE001 - startup should continue; cron retries within a minute
        logger.exception("startup reconciliation failed")


async def shutdown(ctx: dict[str, Any]) -> None:
    client: httpx.AsyncClient | None = ctx.get("http")
    if client is not None:
        await client.aclose()
    await queue.get_queue().close()
    await dispose_engine()


class WorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    functions = [
        deliver_event,
        deliver_report_message,
        deliver_report_sms,
        func(persist_ai_usage, name=queue.JOB_AI_USAGE, max_tries=USAGE_WRITE_MAX_TRIES),
    ]
    cron_jobs = [
        cron(jalase_push_cron, second={10, 40}),
        cron(retention_cron, hour=2, minute=15),
        cron(audio_cleanup_cron, second=5),
        cron(storage_retention_cron, second=45),
        cron(storage_notice_cron, minute={7, 22, 37, 52}, timeout=600),
        cron(jalase_account_cleanup_cron, minute={3, 18, 33, 48}, timeout=300),
        cron(assistant_exports_cron, minute={0, 10, 20, 30, 40, 50}),
        # Every minute: a delivery row already carries its own `next_attempt_at`, so this only
        # needs to be more frequent than the shortest backoff (five minutes).
        cron(report_delivery_cron, second=20),
        cron(reconciler_cron, second=30),
    ]
    queue_name = queue.QUEUE_NOTIFY
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 8
    job_timeout = 300
    keep_result = 3600
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
