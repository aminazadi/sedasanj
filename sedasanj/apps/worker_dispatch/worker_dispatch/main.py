from __future__ import annotations

import logging
import time
from typing import Any

from arq import cron
from arq.connections import RedisSettings

from app.config import get_settings
from app.db import dispose_engine
from app.logging import configure_logging
from app.metrics import start_metrics_server
from app.routers.jalase_negar_releases import sweep_orphan_files
from app.services import ml_models, outbox, queue
from app.services.maintenance import refresh_failure_gauge, refresh_queue_depth
from app.services.scheduled_reports import schedule_due_reports

logger = logging.getLogger(__name__)

# Shared across every job in this worker process. ARQ hands each job a copy of the
# worker context (`ctx = {**self.ctx, **job_ctx}`), so a top-level write in one tick
# is invisible to the next one; only a mutable *value* placed in the context at
# startup — like this dict — is seen by all of them. Every gate below depends on it.
STATE = "dispatch_state"


def _state(ctx: dict[str, Any]) -> dict[str, float]:
    state = ctx.get(STATE)
    if state is None:
        # A job run outside the worker (a test, or an old in-flight job after an
        # upgrade) still works: it simply starts with empty gates.
        state = ctx[STATE] = {}
    return state


async def dispatch_tick(ctx: dict[str, Any]) -> str:
    """Hand outbox rows to their queues, plus the once-a-minute and ten-minute sweeps.

    Deliberately does no fleet-wide reading: this tick runs once a second, so
    anything that touches every tenant database belongs in `metrics_tick`. When it
    did both, each tick took 17–24 s against a 30 s timeout on two slots, and the
    cron (60 jobs a minute) outran the worker until `q:dispatch` held a day of
    backlog and scheduled reports could not be created at all.
    """
    state = _state(ctx)
    now = time.monotonic()
    interval = get_settings().outbox_dispatch_interval_seconds
    if now - state.get("last_dispatch", 0.0) < interval:
        return "dispatch_skipped"
    if now - state.get("last_reports", 0.0) >= 60:
        # Recorded before the work, so a scheduler failure is retried a minute later
        # instead of being retried on every tick.
        state["last_reports"] = now
        try:
            await schedule_due_reports()
        except Exception:  # noqa: BLE001 - the outbox must keep flowing
            logger.exception("scheduled report dispatch failed")
    if now - state.get("last_apk_sweep", 0.0) >= 600:
        state["last_apk_sweep"] = now
        try:
            await sweep_orphan_files()
        except Exception:  # noqa: BLE001 - storage may be down; the outbox must keep flowing
            logger.warning("jalase_negar_apk_sweep_error")
        try:
            await ml_models.sweep()
        except Exception:  # noqa: BLE001
            logger.warning("ml_model_sweep_error")
    delivered = await outbox.dispatch_pending()
    state["last_dispatch"] = now
    return f"dispatched:{delivered}"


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
    # The dict itself is what every later job sees; put it in before the first tick.
    ctx[STATE] = {}
    await dispatch_tick(ctx)


async def shutdown(ctx: dict[str, Any]) -> None:
    await queue.get_queue().close()
    await dispose_engine()


class WorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    functions = [dispatch_tick, metrics_tick]
    cron_jobs = [
        # A fixed job id makes ARQ keep at most one pending tick: while a tick is
        # queued or running, every later fire for the same id is dropped instead of
        # piling up in `q:dispatch`. Without it, a tick slower than one second
        # enqueues 60 jobs a minute that nobody can finish — the day-long backlog
        # behind `delayed=86399s` in the logs.
        cron(dispatch_tick, second=set(range(60)), job_id="cron:dispatch_tick"),
        # The gauges are read by dashboards and alerts, not by the outbox: four
        # samples a minute is plenty and a quarter of the per-tenant read load.
        cron(metrics_tick, second={7, 22, 37, 52}, job_id="cron:metrics_tick"),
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
