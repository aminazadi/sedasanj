from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from arq.connections import RedisSettings
from arq.worker import func
from sqlalchemy import text

from app.config import get_settings
from app.db import control_session_scope, dispose_engine
from app.logging import configure_logging
from app.metrics import outbox_dispatch_last_success, start_metrics_server
from app.routers.jalase_negar_releases import sweep_orphan_files
from app.services import ml_models, outbox, queue
from app.services.maintenance import refresh_failure_gauge, refresh_queue_depth
from app.services.scheduled_reports import schedule_due_reports

logger = logging.getLogger(__name__)

DISPATCH_LOCK = 916228011
LOOPS = "dispatch_loops"


async def dispatch_tick(ctx: dict[str, Any]) -> str:
    async with control_session_scope() as session:
        acquired = await session.scalar(
            text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": DISPATCH_LOCK}
        )
        if not acquired:
            return "dispatch_skipped"
        offset = ctx.get("tenant_offset", 0)
        delivered = await outbox.dispatch_pending(tenant_offset=offset)
        ctx["tenant_offset"] = offset + 1
    outbox_dispatch_last_success.set_to_current_time()
    return f"dispatched:{delivered}"


async def _schedule_reports(ctx: dict[str, Any]) -> str:
    await schedule_due_reports()
    return "scheduled"


async def _sweep_storage(ctx: dict[str, Any]) -> str:
    for sweep in (sweep_orphan_files, ml_models.sweep):
        try:
            await sweep()
        except Exception:
            logger.exception("dispatch storage sweep failed")
    return "swept"


async def _periodic(job: Any, ctx: dict[str, Any], interval: float) -> None:
    while True:
        started = time.monotonic()
        try:
            async with asyncio.timeout(55):
                await job(ctx)
        except Exception:
            logger.exception("periodic dispatch job failed", extra={"job_name": job.__name__})
        await asyncio.sleep(max(0.05, interval - (time.monotonic() - started)))


async def metrics_tick(ctx: dict[str, Any]) -> str:
    """Refresh the queue/outbox gauges. Separate from dispatch so a slow tenant
    database can only lose a metrics sample, never stall the outbox.

    Every per-tenant read is isolated inside `refresh_queue_depth` and
    `refresh_failure_gauge`; a failure here is logged and reported, never raised,
    because the next run is 15 seconds away.
    """
    try:
        await refresh_queue_depth()
        await refresh_failure_gauge()
        # The outbox sample used to live inside the one-second delivery loop and
        # loaded every pending row to compute it. It is an aggregate now, and it
        # belongs to the same 15-second cadence as the queue samples.
        await outbox.refresh_outbox_gauges()
    except Exception:  # noqa: BLE001 - a gauge is never worth failing a job over
        logger.exception("queue metrics refresh failed")
        return "failed"
    return "metrics"


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging("worker-dispatch", settings.log_level)
    start_metrics_server(settings)
    ctx[LOOPS] = [
        asyncio.create_task(_periodic(job, ctx, interval), name=job.__name__)
        for job, interval in (
            (dispatch_tick, settings.outbox_dispatch_interval_seconds),
            (metrics_tick, 15),
            (_schedule_reports, 60),
            (_sweep_storage, 600),
        )
    ]


async def shutdown(ctx: dict[str, Any]) -> None:
    tasks = ctx.get(LOOPS, [])
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await queue.get_queue().close()
    await dispose_engine()


class WorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    # Read deliveries staged before the in-process scheduler was deployed.
    functions = [
        dispatch_tick,
        metrics_tick,
        func(dispatch_tick, name="cron:dispatch_tick", keep_result=0),
        func(metrics_tick, name="cron:metrics_tick", keep_result=0),
    ]
    queue_name = "q:dispatch"
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 2
    # Above the slowest tick this process is allowed to take, so a slow sample is
    # finished rather than killed and half-done (a killed tick dispatches twice).
    job_timeout = 60
    keep_result = 60
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
