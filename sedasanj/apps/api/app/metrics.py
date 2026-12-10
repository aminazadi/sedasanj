import logging

from prometheus_client import Counter, Gauge, Histogram, start_http_server

from app.config import Settings

logger = logging.getLogger(__name__)

ingest_total = Counter("cbi_ingest_total", "Accepted ingest uploads", ["result"])
audio_cleanup_total = Counter("cbi_audio_cleanup_total", "Audio deletion outcomes", ["result"])
credit_rejects_total = Counter("cbi_credit_rejects_total", "Ingests rejected for credit")
upload_latency_seconds = Histogram(
    "cbi_upload_latency_seconds", "Seconds from ingest start to a stored recording", ["result"]
)
queue_blocked_total = Counter(
    "cbi_queue_blocked_total", "Outbox deliveries that could not reach the queue", ["queue"]
)
patch_drift_total = Counter(
    "cbi_module_patch_drift_total",
    "Doctor reports where a recording hook check is not ok",
    ["check", "status"],
)
meeting_chunks_total = Counter(
    "cbi_meeting_chunks_total", "Meeting chunk uploads by outcome", ["result"]
)
meeting_failures_total = Counter(
    "cbi_meeting_failures_total", "Meeting processing failures", ["code"]
)
jalase_negar_update_checks_total = Counter(
    "cbi_jalase_negar_update_checks_total", "Jalase-Negar in-app update checks", ["result"]
)
jalase_negar_update_install_total = Counter(
    "cbi_jalase_negar_update_install_total",
    "Jalase-Negar automatic update outcomes reported by the app",
    ["result", "error_code", "silent"],
)
jalase_negar_download_total = Counter(
    "cbi_jalase_negar_download_total", "Jalase-Negar APK download requests by outcome", ["result"]
)
ml_model_events_total = Counter(
    "cbi_ml_model_events_total",
    "ML model registry events by action and outcome",
    ["action", "result"],
)
queue_depth = Gauge("cbi_queue_depth", "Pending jobs per queue", ["queue"])
job_wait_seconds = Histogram("cbi_job_wait_seconds", "Time from enqueue to claim", ["kind"])
outbox_dispatch_seconds = Histogram(
    "cbi_outbox_dispatch_seconds", "Time from database commit intent to Redis dispatch"
)
outbox_dispatch_last_success = Gauge(
    "cbi_outbox_dispatch_last_success_timestamp_seconds",
    "Unix timestamp of the last completed outbox dispatch pass",
)
outbox_pending = Gauge("cbi_outbox_pending", "Undispatched durable queue messages")
outbox_oldest_seconds = Gauge(
    "cbi_outbox_oldest_seconds", "Age of the oldest undispatched durable message"
)
oldest_job_seconds = Gauge("cbi_oldest_job_seconds", "Age of the oldest queued job", ["kind"])
llm_submit_seconds = Histogram(
    "cbi_llm_submit_seconds", "Time from LLM job creation to provider submission"
)
llm_provider_wait_seconds = Histogram(
    "cbi_llm_provider_wait_seconds", "Time spent waiting for the provider task"
)
provider_tasks = Gauge("cbi_provider_tasks", "Provider analysis steps", ["status"])
asr_seconds_processed = Counter("cbi_asr_seconds_processed", "Audio seconds transcribed")
asr_call_attempts = Counter(
    "cbi_asr_call_attempts_total",
    "Call transcription attempts by mode and result",
    ["mode", "code"],
)
asr_call_realtime_factor = Histogram(
    "cbi_asr_call_realtime_factor",
    "Track preparation, provider queue and inference seconds divided by call duration",
    ["mode"],
    buckets=(0.1, 0.25, 0.5, 1, 2, 4, 8, 16),
)
llm_tokens_per_second = Histogram("cbi_llm_tokens_per_second", "Observed llama-server throughput")
llm_truncated_total = Counter(
    "cbi_llm_truncated_total",
    "Answers the provider cut at the token cap; the retry asked for more output",
    ["cap"],
)
llm_json_failures_total = Counter(
    "cbi_llm_json_failures_total", "LLM outputs that failed schema validation", ["stage"]
)
webhook_responses_total = Counter(
    "cbi_webhook_responses_total", "Webhook delivery outcomes", ["status"]
)
jobs_failed_retryable = Gauge(
    "cbi_jobs_failed_retryable", "Jobs waiting for a retry after a failure"
)
dead_letter_total = Counter(
    "cbi_dead_letter_total", "Jobs that exhausted retries or failed permanently", ["kind"]
)
calls_stuck = Gauge(
    "cbi_calls_stuck",
    "Calls the reconciler had to rescue, close or time out in the last pass",
    ["kind"],
)
http_requests_total = Counter(
    "cbi_http_requests_total", "HTTP requests", ["method", "path", "status"]
)
http_request_seconds = Histogram("cbi_http_request_seconds", "HTTP latency", ["method", "path"])
# Per-stage breakdown of the fixed overhead every authenticated request pays before its handler:
# token check, rate limit, waiting for a tenant connection slot, resolving the tenant engine and
# opening the transaction. Low cardinality only: the stage name is the whole label set.
db_stage_seconds = Histogram(
    "cbi_db_stage_seconds",
    "Request stage latency: auth, rate_limit, tenant_slot_wait, engine_resolve, tx setup",
    ["stage"],
    buckets=(0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
assistant_tool_calls_total = Counter(
    "cbi_assistant_tool_calls_total", "Assistant tool executions", ["tool", "status"]
)
assistant_tool_seconds = Histogram(
    "cbi_assistant_tool_seconds", "Assistant tool execution latency", ["tool"]
)
assistant_agent_turns_total = Counter(
    "cbi_assistant_agent_turns_total", "Assistant planning turns", ["mode", "result"]
)
assistant_socket_connections_total = Counter(
    "cbi_assistant_socket_connections_total", "Assistant Socket.IO connection outcomes", ["result"]
)
assistant_socket_events_total = Counter(
    "cbi_assistant_socket_events_total", "Assistant Socket.IO events", ["event"]
)
assistant_socket_run_seconds = Histogram(
    "cbi_assistant_socket_run_seconds",
    "Assistant Socket.IO run time from submission to the measured stage",
    ["stage"],
    buckets=(0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30, 60, 120, 300, 600, 1800),
)
scheduled_report_attempts_total = Counter(
    "cbi_scheduled_report_attempts_total", "Scheduled report generation attempts", ["result"]
)
scheduled_report_retries_total = Counter(
    "cbi_scheduled_report_retries_total", "Scheduled report retry attempts queued"
)
scheduled_report_stuck = Counter(
    "cbi_scheduled_report_stuck_total", "Scheduled report runs recovered after worker timeout"
)
scheduled_report_final_failures_total = Counter(
    "cbi_scheduled_report_final_failures_total",
    "Scheduled report runs exhausted or rejected retry policy",
)


def start_metrics_server(settings: Settings) -> None:
    """§14: workers have no HTTP surface, so they expose their own scrape endpoint."""
    if settings.worker_metrics_port <= 0:
        return
    try:
        start_http_server(settings.worker_metrics_port)
    except OSError as exc:
        logger.warning("could not start worker metrics server: %r", exc)


# Messenger. Low cardinality only: a tenant id or a chat id in a label would multiply this series
# by the customer base, so the platform and the outcome are the whole label set.
messenger_delivery_total = Counter(
    "cbi_messenger_delivery_total",
    "Scheduled report deliveries by platform, format and outcome",
    ["platform", "format", "result"],
)
messenger_delivery_seconds = Histogram(
    "cbi_messenger_delivery_seconds",
    "Time from claiming a delivery row to recording its outcome",
    ["platform", "kind"],
    buckets=(0.5, 1, 2.5, 5, 10, 20, 30, 60, 120, 300),
)
messenger_assistant_turns_total = Counter(
    "cbi_messenger_assistant_turns_total",
    "Assistant turns answered over a messenger bot",
    ["platform", "result"],
)
messenger_updates_total = Counter(
    "cbi_messenger_updates_total",
    "Inbound webhook updates by platform and outcome",
    ["platform", "result"],
)
# Backed by a cheap index scan over `scheduled_report_deliveries`, so it stays a gauge refreshed by
# the worker rather than a counter someone has to remember to decrement.
messenger_pending = Gauge(
    "cbi_messenger_pending", "Report deliveries still waiting for an attempt", ["platform"]
)
messenger_bot_disabled_total = Counter(
    "cbi_messenger_bot_disabled_total",
    "Bot tokens disabled automatically after repeated authentication failures",
    ["platform"],
)

ai_usage_events_total = Counter(
    "cbi_ai_usage_events_total",
    "AI token-usage events written to the ledger by provider and source",
    ["provider", "source"],
)
ai_usage_record_failures_total = Counter(
    "cbi_ai_usage_record_failures_total",
    "AI token-usage events that could not be recorded",
    ["reason"],
)
