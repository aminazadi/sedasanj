"""Export worker: builds panel data-extraction bundles (`q:export`).

Retries are owned by the `export_jobs` row, not by arq: a failed build is
requeued through the outbox with backoff, and the maintenance sweep requeues
jobs whose worker disappeared. `max_tries = 1` keeps arq from running the same
export twice.
"""

from __future__ import annotations

from typing import Any

from arq.connections import RedisSettings
from arq.worker import func

from app.config import get_settings
from app.db import dispose_engine
from app.logging import configure_logging
from app.metrics import start_metrics_server
from app.services import queue
from app.services.export_center.worker import run_export


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging("worker-export", settings.log_level)
    start_metrics_server(settings)


async def shutdown(ctx: dict[str, Any]) -> None:
    await queue.get_queue().close()
    await dispose_engine()


class WorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    functions = [func(run_export, name=queue.JOB_EXPORT)]
    queue_name = queue.QUEUE_EXPORT
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 2
    max_tries = 1
    job_timeout = 3600
    keep_result = 3600
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
