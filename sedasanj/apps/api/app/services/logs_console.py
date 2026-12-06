"""Admin log console: read real container logs from Loki and build diagnostics snapshots.

The platform already ships stdout/stderr of every compose container into Loki through the
promtail `docker_sd` scrape.  The API therefore queries Loki over the internal network instead
of mounting the Docker socket, which keeps the API container unprivileged.

The AI service runs as its own stack (often on another host), so it exposes an in-process ring
buffer at `/api/logs`; `fetch_aiservice_logs` calls it with the same AISERVICE credentials the
provider pipeline already uses.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID

import httpx
from sqlalchemy import func, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import session_scope
from app.models import (
    AnalysisRun,
    AnalysisStep,
    Call,
    Job,
    JobOutbox,
    Meeting,
    MeetingAnalysisStep,
    MeetingDocument,
)
from app.services.outbox import _ready_tenant_ids
from app.services.platform import resolve_provider_settings
from app.services.processing_events import redact_secrets

LogSource = Literal["platform", "aiservice", "aiservice_loki"]
LogDirection = Literal["forward", "backward"]

ACTIVE_CALL_STATUSES = (
    "received",
    "reserved",
    "stored",
    "transcribing",
    "transcribed",
    "correcting",
    "emotion_queued",
    "emotion_analyzing",
    "analyzing",
)

# Thresholds for the diagnostics snapshot. They are deliberately generous: an idle worker can be
# silent, but a queued job or a running call older than these values is worth looking at.
JOB_STUCK_SECONDS = 15 * 60
CALL_STUCK_SECONDS = 30 * 60
MEETING_STUCK_SECONDS = 30 * 60
DOCUMENT_STUCK_SECONDS = 15 * 60
OUTBOX_STUCK_SECONDS = 5 * 60
SILENT_CONTAINER_SECONDS = 30 * 60

# The console polls itself. Those access lines must never become log entries: they add noise on
# every refresh and make the page look like traffic. They are dropped at the source (API and AI
# service access loggers) and again here for lines already stored in Loki or a remote buffer.
SELF_LOG_MARKERS = ("/v1/admin/logs", "/api/logs", "/admin/logs")

_LEVELS = {
    "trace": "debug",
    "debug": "debug",
    "info": "info",
    "notice": "info",
    "warn": "warn",
    "warning": "warn",
    "error": "error",
    "err": "error",
    "critical": "fatal",
    "fatal": "fatal",
    "panic": "fatal",
}
_LEVEL_RE = re.compile(r"\b(TRACE|DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|ERR|CRITICAL|FATAL|PANIC)\b")
_FIELD_KEYS = (
    "code",
    "event",
    "request_id",
    "trace_id",
    "tenant_id",
    "call_id",
    "job_id",
    "meeting_id",
    "attempt",
    "max",
    "kind",
    "status",
    "path",
    "method",
    "http_status",
    "duration_ms",
    "pid",
    "host",
    "bytes",
    "curl_errno",
)
_MAX_MESSAGE = 8000
_MAX_FIELD = 500
_MAX_FIELD_COUNT = 20


class LogsUnavailable(Exception):
    """A log source could not be read; `code` is a stable API error code."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def _normalize_level(value: object) -> str:
    return _LEVELS.get(str(value or "").strip().lower(), "")


def _truncate(value: str, limit: int) -> str:
    return value if len(value) <= limit else value[:limit] + "…[truncated]"


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def parse_bound(value: str | None, default: datetime) -> datetime:
    """Parse an ISO timestamp; a trailing `Z` and naive values are treated as UTC."""

    if not value:
        return default
    text = value.strip()
    if text.lower() == "now":
        return datetime.now(UTC)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise LogsUnavailable(
            "logs_query_invalid",
            "بازه زمانی لاگ معتبر نیست؛ زمان شروع و پایان را به شکل ISO بفرستید",
        ) from exc
    return _utc(parsed)


def ns(value: datetime) -> int:
    return int(_utc(value).timestamp() * 1_000_000_000)


def iso_from_ns(value: int | str) -> str:
    return datetime.fromtimestamp(int(value) / 1_000_000_000, tz=UTC).isoformat()


def _quote(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _regex_alternation(values: Iterable[str]) -> str:
    escaped = [re.escape(item) for item in values if item]
    return "|".join(escaped)


def container_selector(source: LogSource, settings: Settings) -> str:
    if source == "platform":
        pattern = settings.logs_platform_container_regex
    elif source == "aiservice_loki":
        pattern = settings.logs_aiservice_container_regex
    else:
        # The remote AI service is not a Loki source.
        raise LogsUnavailable(
            "logs_source_invalid",
            "برای لاگ سرویس هوش مصنوعی منبع aiservice یا aiservice_loki را انتخاب کنید",
        )
    return f'{{container=~"{_quote(pattern)}"}}'


def build_query(
    settings: Settings,
    *,
    source: LogSource,
    containers: Iterable[str] = (),
    levels: Iterable[str] = (),
    search: str | None = None,
) -> str:
    selected = [item for item in containers if item]
    if selected:
        selector = f'{{container=~"^({_regex_alternation(selected)})$"}}'
    else:
        selector = container_selector(source, settings)

    parts = [selector]
    normalized_levels = [level for level in (_normalize_level(item) for item in levels) if level]
    if normalized_levels:
        parts.append(f'| level=~"^({_regex_alternation(normalized_levels)})$"')
    if search and search.strip():
        parts.append(f'|= "{_quote(_truncate(search.strip(), 500))}"')
    return " ".join(parts)


def _extract_fields(payload: dict[str, Any]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for key in _FIELD_KEYS:
        value = payload.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, str | int | float | bool):
            fields[key] = _truncate(redact_secrets(str(value)), _MAX_FIELD)
    for key, value in payload.items():
        if len(fields) >= _MAX_FIELD_COUNT:
            break
        if key in fields or key in {"level", "severity", "message", "msg", "exception", "service"}:
            continue
        if isinstance(value, str | int | float | bool):
            fields[key] = _truncate(redact_secrets(str(value)), _MAX_FIELD)
    return fields


def normalize_line(
    *,
    timestamp_ns: int | str,
    line: str,
    container: str,
    stream: str = "",
    service_label: str = "",
    level_label: str = "",
) -> dict[str, Any]:
    """Turn one Loki value into the console's flat JSON shape, redacting secrets."""

    raw = redact_secrets(line)
    message = raw
    level = _normalize_level(level_label)
    service = service_label
    fields: dict[str, str] = {}
    if raw.startswith("{"):
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            message = redact_secrets(
                str(payload.get("message") or payload.get("msg") or payload.get("event") or raw)
            )
            level = level or _normalize_level(payload.get("level") or payload.get("severity"))
            service = str(payload.get("service") or payload.get("component") or service)
            fields = _extract_fields(payload)
            exception = payload.get("exception")
            if exception:
                fields["exception"] = _truncate(redact_secrets(str(exception)), _MAX_MESSAGE)
    if not level:
        match = _LEVEL_RE.search(line)
        if match:
            level = _normalize_level(match.group(1))
    return {
        "ts": iso_from_ns(timestamp_ns),
        "ts_ns": str(timestamp_ns),
        "level": level or "info",
        "container": container,
        "service": service,
        "stream": stream,
        "message": _truncate(message, _MAX_MESSAGE),
        "raw": _truncate(raw, _MAX_MESSAGE),
        "fields": fields,
    }


def is_self_log(item: dict[str, Any]) -> bool:
    """True for an access line produced by this console's own API calls."""

    haystack = f"{item.get('raw') or ''} {item.get('message') or ''}"
    return any(marker in haystack for marker in SELF_LOG_MARKERS)


def item_to_text(item: dict[str, Any]) -> str:
    """One console item as a shell-style text block (timestamp, level, container, message)."""

    stamp = str(item.get("ts") or "")
    level = str(item.get("level") or "info").upper()
    container = str(item.get("container") or "-")
    service = str(item.get("service") or "-")
    message = str(item.get("message") or "")
    lines = [f"{stamp}  {level:<5}  {container}/{service}  {message}"]
    fields = item.get("fields")
    if isinstance(fields, dict):
        extra = "  ".join(f"{key}={value}" for key, value in fields.items() if key != "exception")
        if extra:
            lines.append(f"    {extra}")
        exception = fields.get("exception")
        if exception:
            lines.extend(f"    {line}" for line in str(exception).splitlines())
    return "\n".join(lines)


def _loki_url(settings: Settings) -> str:
    base = (settings.loki_url or "").strip().rstrip("/")
    if not base:
        raise LogsUnavailable(
            "logs_source_unavailable",
            "آدرس Loki تنظیم نشده است؛ LOKI_URL را در استقرار تنظیم و سرویس loki را اجرا کنید",
        )
    return base


async def _loki_get(settings: Settings, path: str, params: dict[str, Any]) -> dict[str, Any]:
    url = f"{_loki_url(settings)}{path}"
    try:
        async with httpx.AsyncClient(timeout=settings.logs_query_timeout_seconds) as client:
            response = await client.get(url, params=params)
    except httpx.HTTPError as exc:
        raise LogsUnavailable(
            "logs_source_unavailable",
            "مخزن لاگ (Loki) در دسترس نیست؛ وضعیت سرویس loki و مقدار LOKI_URL را بررسی کنید",
        ) from exc
    if response.status_code == 404:
        raise LogsUnavailable(
            "logs_source_unavailable",
            "مسیر پرس‌وجوی Loki یافت نشد؛ نسخه Loki و LOKI_URL را بررسی کنید",
        )
    if response.status_code >= 400:
        detail = _truncate(redact_secrets(response.text), 500)
        raise LogsUnavailable(
            "logs_source_unavailable",
            f"Loki پرس‌وجو را رد کرد (HTTP {response.status_code}): {detail}",
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise LogsUnavailable(
            "logs_source_unavailable", "پاسخ Loki قابل خواندن نیست؛ LOKI_URL را بررسی کنید"
        ) from exc
    if not isinstance(payload, dict):
        raise LogsUnavailable("logs_source_unavailable", "پاسخ Loki ساختار مورد انتظار را ندارد")
    if payload.get("status") == "error":
        raise LogsUnavailable(
            "logs_query_invalid",
            f"Loki خطا برگرداند: {redact_secrets(str(payload.get('error') or 'unknown'))}",
        )
    return payload


def normalize_streams(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = payload.get("data")
    if not isinstance(data, dict):
        return []
    streams = data.get("result")
    if not isinstance(streams, list):
        return []
    items: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for stream in streams:
        if not isinstance(stream, dict):
            continue
        labels = stream.get("stream")
        labels = labels if isinstance(labels, dict) else {}
        values = stream.get("values")
        if not isinstance(values, list):
            continue
        for pair in values:
            if not isinstance(pair, list) or len(pair) < 2:
                continue
            timestamp_ns, line = pair[0], pair[1]
            item = normalize_line(
                timestamp_ns=timestamp_ns,
                line=str(line),
                container=str(labels.get("container") or ""),
                stream=str(labels.get("stream") or ""),
                service_label=str(labels.get("service") or ""),
                level_label=str(labels.get("level") or ""),
            )
            if is_self_log(item):
                continue
            key = (item["ts_ns"], item["container"], item["raw"])
            if key in seen:
                continue
            seen.add(key)
            items.append(item)
    # Loki may return newest first; the console always renders a stable oldest→newest list.
    items.sort(key=lambda item: int(item["ts_ns"]))
    return items


async def query_loki(
    settings: Settings,
    *,
    source: LogSource,
    containers: Iterable[str] = (),
    levels: Iterable[str] = (),
    search: str | None = None,
    start: datetime,
    end: datetime,
    limit: int,
    direction: LogDirection = "backward",
) -> dict[str, Any]:
    query = build_query(
        settings, source=source, containers=containers, levels=levels, search=search
    )
    capped = min(max(limit, 1), settings.logs_max_lines)
    payload = await _loki_get(
        settings,
        "/loki/api/v1/query_range",
        {
            "query": query,
            "start": str(ns(start)),
            "end": str(ns(end)),
            "limit": str(capped),
            "direction": direction,
        },
    )
    items = normalize_streams(payload)
    return {
        "items": items,
        "count": len(items),
        "limit": capped,
        "query": query,
        "via": "loki",
        "start": start.isoformat(),
        "end": end.isoformat(),
        "truncated": len(items) >= capped,
    }


async def export_logs(
    session: AsyncSession,
    settings: Settings,
    *,
    source: LogSource,
    containers: Iterable[str] = (),
    levels: Iterable[str] = (),
    search: str | None = None,
    start: datetime,
    end: datetime,
) -> dict[str, Any]:
    """A full, timestamped plain-text export of one window, suitable for attaching to a ticket."""

    containers = tuple(containers)
    levels = tuple(levels)
    limit = settings.logs_max_lines
    if source == "aiservice":
        payload = await fetch_aiservice_logs(session, levels=levels, search=search, limit=limit)
    else:
        payload = await query_loki(
            settings,
            source=source,
            containers=containers,
            levels=levels,
            search=search,
            start=start,
            end=end,
            limit=limit,
            direction="forward",
        )
    items = payload["items"]
    truncated = bool(payload.get("truncated"))
    generated = datetime.now(UTC)
    header = [
        "# SedaSanj log export",
        f"# generated_at: {generated.isoformat()}",
        f"# source: {source}",
        f"# window_start: {start.isoformat()}",
        f"# window_end: {end.isoformat()}",
        f"# containers: {', '.join(containers) or 'all'}",
        f"# levels: {', '.join(levels) or 'all'}",
        f"# search: {search or '-'}",
        f"# lines: {len(items)}",
    ]
    if truncated:
        header.append(
            "# note: the server line limit was reached; narrow the window for a complete capture."
        )
    body = "\n\n".join(item_to_text(item) for item in items)
    text = "\n".join(header) + "\n\n" + (f"{body}\n" if body else "")
    stamp = end.astimezone(UTC).strftime("%Y%m%d-%H%M%S")
    return {
        "filename": f"sedasanj-logs-{stamp}.txt",
        "text": text,
        "count": len(items),
        "truncated": truncated,
    }


async def discover_loki(settings: Settings, *, start: datetime, end: datetime) -> dict[str, Any]:
    containers_payload = await _loki_get(
        settings,
        "/loki/api/v1/label/container/values",
        {"start": str(ns(start)), "end": str(ns(end))},
    )
    services_payload = await _loki_get(
        settings,
        "/loki/api/v1/label/service/values",
        {"start": str(ns(start)), "end": str(ns(end))},
    )
    matcher = re.compile(
        f"(?:{settings.logs_platform_container_regex})|"
        f"(?:{settings.logs_aiservice_container_regex})"
    )
    containers = sorted(
        str(item) for item in containers_payload.get("data") or [] if matcher.search(str(item))
    )
    services = sorted(str(item) for item in services_payload.get("data") or [])[:200]
    return {"containers": containers[:200], "services": services}


async def last_seen_loki(
    settings: Settings, container: str, *, start: datetime, end: datetime
) -> str | None:
    payload = await _loki_get(
        settings,
        "/loki/api/v1/query_range",
        {
            "query": f'{{container="{_quote(container)}"}}',
            "start": str(ns(start)),
            "end": str(ns(end)),
            "limit": "1",
            "direction": "backward",
        },
    )
    items = normalize_streams(payload)
    return items[-1]["ts"] if items else None


# --------------------------------------------------------------------------------------------
# AI service (remote ring buffer)
# --------------------------------------------------------------------------------------------


async def fetch_aiservice_logs(
    session: AsyncSession,
    *,
    levels: Iterable[str] = (),
    search: str | None = None,
    limit: int = 500,
) -> dict[str, Any]:
    settings = get_settings()
    try:
        runtime = await resolve_provider_settings(session)
    except Exception as exc:  # noqa: BLE001 - provider settings are operational inputs
        raise LogsUnavailable(
            "aiservice_logs_unconfigured",
            "تنظیمات اتصال به سرویس هوش مصنوعی قابل خواندن نیست؛ در تنظیمات مدل‌ها آن را بررسی کنید",
        ) from exc
    base = (runtime.asr_provider_base_url or runtime.voicesanj_base_url or "").rstrip("/")
    key = (runtime.asr_provider_api_key or runtime.voicesanj_api_key or "").strip()
    if not base or not key:
        raise LogsUnavailable(
            "aiservice_logs_unconfigured",
            "آدرس یا کلید سرویس هوش مصنوعی تنظیم نشده است؛ در تنظیمات مدل‌ها آن را کامل کنید",
        )
    params: dict[str, Any] = {"limit": str(min(max(limit, 1), settings.logs_max_lines))}
    normalized_levels = [item for item in levels if item]
    if normalized_levels:
        params["level"] = ",".join(normalized_levels)
    if search and search.strip():
        params["q"] = _truncate(search.strip(), 500)
    try:
        async with httpx.AsyncClient(timeout=settings.aiservice_logs_timeout_seconds) as client:
            response = await client.get(
                f"{base}/api/logs",
                params=params,
                headers={"Authorization": f"Bearer {key}"},
            )
    except httpx.HTTPError as exc:
        raise LogsUnavailable(
            "aiservice_logs_unavailable",
            "سرویس هوش مصنوعی پاسخ نداد؛ دسترسی شبکه و آدرس پایه سرویس را بررسی کنید",
        ) from exc
    if response.status_code in {401, 403}:
        raise LogsUnavailable(
            "aiservice_logs_unauthorized",
            "کلید API سرویس هوش مصنوعی دسترسی مدیریتی ندارد؛ کلید اصلی ASR_API_KEY را در "
            "تنظیمات وارد کنید",
        )
    if response.status_code == 404:
        raise LogsUnavailable(
            "aiservice_logs_unsupported",
            "نسخه سرویس هوش مصنوعی صفحه/فهرست لاگ را ندارد؛ سرویس را به نسخه جدید به‌روزرسانی کنید",
        )
    if response.status_code >= 400:
        raise LogsUnavailable(
            "aiservice_logs_unavailable",
            f"سرویس هوش مصنوعی خطا برگرداند (HTTP {response.status_code})",
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise LogsUnavailable(
            "aiservice_logs_unavailable", "پاسخ سرویس هوش مصنوعی قابل خواندن نیست"
        ) from exc
    items = _normalize_aiservice_items(payload)
    return {
        "items": items,
        "count": len(items),
        "limit": params["limit"],
        "query": "",
        "via": "aiservice",
        "start": "",
        "end": "",
        "truncated": len(items) >= int(params["limit"]),
        "meta": payload.get("meta") if isinstance(payload, dict) else None,
    }


def _normalize_aiservice_items(payload: object) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        return []
    items: list[dict[str, Any]] = []
    for entry in raw_items:
        if not isinstance(entry, dict):
            continue
        ts = str(entry.get("ts") or entry.get("timestamp") or "")
        try:
            parsed = parse_bound(ts, datetime.now(UTC))
        except LogsUnavailable:
            parsed = datetime.now(UTC)
        message = redact_secrets(str(entry.get("message") or ""))
        exception = redact_secrets(str(entry.get("exception") or ""))
        level = _normalize_level(entry.get("level")) or "info"
        fields: dict[str, str] = {}
        if exception:
            fields["exception"] = _truncate(exception, _MAX_MESSAGE)
        for key in ("thread", "logger"):
            value = entry.get(key)
            if value:
                fields[key] = _truncate(str(value), _MAX_FIELD)
        item = {
            "ts": parsed.isoformat(),
            "ts_ns": str(ns(parsed)),
            "level": level,
            "container": "aiservice",
            "service": str(entry.get("logger") or "aiservice"),
            "stream": "app",
            "message": _truncate(message, _MAX_MESSAGE),
            "raw": _truncate(message, _MAX_MESSAGE),
            "fields": fields,
        }
        if is_self_log(item):
            continue
        items.append(item)
    items.sort(key=lambda item: int(item["ts_ns"]))
    return items


# --------------------------------------------------------------------------------------------
# Diagnostics snapshot
# --------------------------------------------------------------------------------------------


def _seconds_since(value: datetime | None, now: datetime) -> int | None:
    if value is None:
        return None
    return max(0, int((now - _utc(value)).total_seconds()))


async def _database_snapshot(
    session: AsyncSession,
    *,
    now: datetime,
    tenant_id: UUID | None = None,
    exclude: list[UUID] | None = None,
) -> dict[str, Any]:
    """Queue, call, meeting and document counts that show where processing is stuck."""

    def scope(model: Any) -> Any:
        if tenant_id is not None:
            return model.tenant_id == tenant_id
        if exclude:
            return model.tenant_id.not_in(exclude)
        return true()

    jobs = (
        await session.execute(
            select(
                Job.kind,
                Job.status,
                func.count().label("n"),
                func.min(Job.queued_at).label("oldest"),
            )
            .where(scope(Job))
            .group_by(Job.kind, Job.status)
        )
    ).all()
    job_rows = [
        {
            "kind": str(row.kind),
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in jobs
    ]
    calls = (
        await session.execute(
            select(Call.status, func.count().label("n"), func.min(Call.updated_at).label("oldest"))
            .where(Call.status.in_(ACTIVE_CALL_STATUSES))
            .where(scope(Call))
            .group_by(Call.status)
        )
    ).all()
    call_rows = [
        {
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in calls
    ]
    runs = (
        await session.execute(
            select(
                AnalysisRun.status,
                func.count().label("n"),
                func.min(AnalysisRun.created_at).label("oldest"),
            )
            .where(scope(AnalysisRun))
            .group_by(AnalysisRun.status)
        )
    ).all()
    run_rows = [
        {
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in runs
    ]
    meetings = (
        await session.execute(
            select(
                Meeting.status,
                func.count().label("n"),
                func.min(Meeting.updated_at).label("oldest"),
            )
            .where(Meeting.status.in_(("receiving", "processing")))
            .where(scope(Meeting))
            .group_by(Meeting.status)
        )
    ).all()
    meeting_rows = [
        {
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in meetings
    ]
    documents = (
        await session.execute(
            select(
                MeetingDocument.status,
                func.count().label("n"),
                func.min(MeetingDocument.updated_at).label("oldest"),
            )
            .where(MeetingDocument.status.in_(("queued", "running")))
            .where(scope(MeetingDocument))
            .group_by(MeetingDocument.status)
        )
    ).all()
    document_rows = [
        {
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in documents
    ]
    call_steps = (
        await session.execute(
            select(
                AnalysisStep.status,
                func.count().label("n"),
                func.min(AnalysisStep.queued_at).label("oldest"),
            )
            .where(AnalysisStep.status.in_(("queued", "submitted", "polling")))
            .where(scope(AnalysisStep))
            .group_by(AnalysisStep.status)
        )
    ).all()
    call_step_rows = [
        {
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in call_steps
    ]
    meeting_steps = (
        await session.execute(
            select(
                MeetingAnalysisStep.status,
                func.count().label("n"),
                func.min(MeetingAnalysisStep.updated_at).label("oldest"),
            )
            .where(MeetingAnalysisStep.status.in_(("pending", "running")))
            .where(scope(MeetingAnalysisStep))
            .group_by(MeetingAnalysisStep.status)
        )
    ).all()
    meeting_step_rows = [
        {
            "status": str(row.status),
            "count": int(row.n),
            "oldest_seconds": _seconds_since(row.oldest, now),
        }
        for row in meeting_steps
    ]
    outbox_count, outbox_oldest = (
        await session.execute(
            select(func.count(), func.min(JobOutbox.created_at)).where(
                JobOutbox.dispatched_at.is_(None), scope(JobOutbox)
            )
        )
    ).one()
    return {
        "generated_at": now.isoformat(),
        "jobs": job_rows,
        "calls": call_rows,
        "analysis_runs": run_rows,
        "meetings": meeting_rows,
        "meeting_documents": document_rows,
        "call_analysis_steps": call_step_rows,
        "meeting_analysis_steps": meeting_step_rows,
        "outbox": {
            "pending": int(outbox_count or 0),
            "oldest_seconds": _seconds_since(outbox_oldest, now),
        },
    }


async def pipeline_snapshot(session: AsyncSession) -> dict[str, Any]:
    """Merge the control database and each independently routed organization."""
    now = datetime.now(UTC)
    tenant_ids = (
        await _ready_tenant_ids(active_only=False)
        if get_settings().tenant_databases_enabled
        else []
    )
    snapshot = await _database_snapshot(session, now=now, exclude=tenant_ids)
    semaphore = asyncio.Semaphore(4)

    async def fetch(tenant_id: UUID) -> dict[str, Any]:
        async with semaphore, asyncio.timeout(5), session_scope(tenant_id) as tenant_session:
            return await _database_snapshot(tenant_session, now=now, tenant_id=tenant_id)

    results = await asyncio.gather(
        *(fetch(tenant_id) for tenant_id in tenant_ids), return_exceptions=True
    )
    skipped = 0
    sections = (
        "jobs",
        "calls",
        "analysis_runs",
        "meetings",
        "meeting_documents",
        "call_analysis_steps",
        "meeting_analysis_steps",
    )
    grouped = {
        section: {(row.get("kind"), row["status"]): row for row in snapshot[section]}
        for section in sections
    }
    for result in results:
        if isinstance(result, BaseException):
            skipped += 1
            continue
        for section in sections:
            for row in result[section]:
                key = (row.get("kind"), row["status"])
                existing = grouped[section].get(key)
                if existing is None:
                    grouped[section][key] = row
                else:
                    existing["count"] += row["count"]
                    existing["oldest_seconds"] = max(
                        existing["oldest_seconds"] or 0, row["oldest_seconds"] or 0
                    )
        snapshot["outbox"]["pending"] += result["outbox"]["pending"]
        oldest = result["outbox"]["oldest_seconds"]
        if oldest is not None:
            snapshot["outbox"]["oldest_seconds"] = max(
                snapshot["outbox"]["oldest_seconds"] or 0, oldest
            )
    for section in sections:
        snapshot[section] = list(grouped[section].values())
    snapshot["coverage"] = {"databases": len(tenant_ids) + 1, "unavailable": skipped}
    return snapshot


def _finding(severity: str, title: str, detail: str, action: str) -> dict[str, str]:
    return {"severity": severity, "title": title, "detail": detail, "action": action}


def build_findings(
    snapshot: dict[str, Any],
    *,
    log_items: list[dict[str, Any]],
    last_seen: dict[str, str | None],
    now: datetime,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    unavailable = snapshot.get("coverage", {}).get("unavailable", 0)
    if unavailable:
        findings.append(
            _finding(
                "warning",
                "پوشش گزارش ناقص است",
                f"صف {unavailable} پایگاه داده در این نوبت خوانده نشد.",
                "وضعیت دسترسی پایگاه داده‌های سازمانی را بررسی و گزارش را دوباره اجرا کنید.",
            )
        )

    for row in snapshot["jobs"]:
        if row["status"] not in {"queued", "running"}:
            continue
        age = row["oldest_seconds"] or 0
        if age < JOB_STUCK_SECONDS:
            continue
        kind = row["kind"]
        if kind == "emotion":
            findings.append(
                _finding(
                    "critical",
                    "تحلیل لحن متوقف مانده است",
                    f"{row['count']} کار «{kind}» بیش از {age // 60} دقیقه در وضعیت "
                    f"«{row['status']}» است.",
                    "لاگ worker-emotion را بررسی کنید؛ اگر تحلیل لحن خاموش شده باید کارهای "
                    "emotion در صف ساخته نشوند (تنظیم VOICE_SENTIMENT_ENABLED و مسیر pipeline).",
                )
            )
        else:
            findings.append(
                _finding(
                    "warning",
                    f"کارهای «{kind}» در صف مانده‌اند",
                    f"{row['count']} کار بیش از {age // 60} دقیقه در وضعیت «{row['status']}» است.",
                    f"لاگ worker مربوط به {kind} و وضعیت صف ARQ/Redis را بررسی کنید.",
                )
            )

    for row in snapshot["calls"]:
        age = row["oldest_seconds"] or 0
        if row["status"] in {"emotion_queued", "emotion_analyzing"} and age >= CALL_STUCK_SECONDS:
            findings.append(
                _finding(
                    "critical",
                    "تماس‌ها در مرحله تحلیل لحن گیر کرده‌اند",
                    f"{row['count']} تماس بیش از {age // 60} دقیقه در وضعیت «{row['status']}» است.",
                    "worker-emotion و صف Redis را بررسی کنید؛ اگر تنظیم تحلیل لحن خاموش است، "
                    "گذار وضعیت تماس از emotion_* باید حذف شود.",
                )
            )
        elif row["status"] == "analyzing" and age >= CALL_STUCK_SECONDS:
            findings.append(
                _finding(
                    "warning",
                    "تماس‌ها در مرحله تحلیل متن مانده‌اند",
                    f"{row['count']} تماس بیش از {age // 60} دقیقه در وضعیت analyzing است.",
                    "worker-llm، اتصال AISERVICE و صف analysis_runs را بررسی کنید.",
                )
            )

    for row in snapshot["meeting_documents"]:
        age = row["oldest_seconds"] or 0
        if age >= DOCUMENT_STUCK_SECONDS:
            findings.append(
                _finding(
                    "critical",
                    "خروجی جلسه‌نگار در حال تولید گیر کرده است",
                    f"{row['count']} سند خروجی بیش از {age // 60} دقیقه در وضعیت "
                    f"«{row['status']}» است.",
                    "worker-meeting و رخدادهای meeting_documents را بررسی کنید؛ خطای مدل "
                    "می‌تواند پیش از ثبت سند رخ داده باشد.",
                )
            )

    for row in snapshot["meetings"]:
        age = row["oldest_seconds"] or 0
        if row["status"] == "processing" and age >= MEETING_STUCK_SECONDS:
            findings.append(
                _finding(
                    "warning",
                    "جلسه در مرحله پردازش مانده است",
                    f"{row['count']} جلسه بیش از {age // 60} دقیقه در وضعیت processing است.",
                    "لاگ worker-meeting و مراحل meeting_analysis_steps را بررسی کنید.",
                )
            )

    for row in snapshot["call_analysis_steps"]:
        age = row["oldest_seconds"] or 0
        if age >= JOB_STUCK_SECONDS:
            findings.append(
                _finding(
                    "warning",
                    "مرحله تحلیل تماس معطل مانده است",
                    f"{row['count']} مرحله بیش از {age // 60} دقیقه در وضعیت "
                    f"«{row['status']}» است.",
                    "worker-llm، صف analysis_steps و پاسخ سرویس هوش مصنوعی را بررسی کنید.",
                )
            )

    for row in snapshot["meeting_analysis_steps"]:
        age = row["oldest_seconds"] or 0
        if age >= JOB_STUCK_SECONDS:
            findings.append(
                _finding(
                    "warning",
                    "مرحله تحلیل جلسه معطل مانده است",
                    f"{row['count']} مرحله بیش از {age // 60} دقیقه در وضعیت "
                    f"«{row['status']}» است.",
                    "worker-meeting و پاسخ AISERVICE را بررسی کنید.",
                )
            )

    outbox = snapshot["outbox"]
    if outbox["pending"] and (outbox["oldest_seconds"] or 0) >= OUTBOX_STUCK_SECONDS:
        findings.append(
            _finding(
                "warning",
                "صف تحویل کارها (outbox) عقب افتاده است",
                f"{outbox['pending']} ردیف تحویل‌نشده و قدیمی‌ترین آن "
                f"{outbox['oldest_seconds'] // 60} دقیقه است.",
                "worker-dispatch و وضعیت Redis را بررسی کنید.",
            )
        )

    error_items = [item for item in log_items if item["level"] in {"error", "fatal"}]
    if error_items:
        codes = Counter(
            str(item.get("fields", {}).get("code") or "بدون کد") for item in error_items
        )
        top = "، ".join(f"{code} × {count}" for code, count in codes.most_common(5))
        findings.append(
            _finding(
                "warning",
                "خطا در لاگ‌های بازه انتخابی",
                f"{len(error_items)} خطای ثبت‌شده؛ پرتکرارترین کدها: {top}",
                "خطاها را با فیلتر level=error ببینید و اولین خطا را از پایین به بالا دنبال کنید.",
            )
        )

    silent: list[str] = []
    for container, stamp in last_seen.items():
        if not container.startswith("cbi-worker-"):
            continue
        if stamp is None:
            silent.append(container)
            continue
        age = _seconds_since(datetime.fromisoformat(stamp), now)
        if age is None or age >= SILENT_CONTAINER_SECONDS:
            silent.append(container)
    if silent:
        findings.append(
            _finding(
                "info",
                "کانتینرهای کاری بدون لاگ در بازه",
                f"{len(silent)} کانتینر worker در بازه انتخابی هیچ خطی ثبت نکرده‌اند: "
                + "، ".join(sorted(silent)[:12]),
                "اگر کاری در صف است ولی این workerها لاگ ندارند، سرویس متوقف یا قفل شده است.",
            )
        )

    return findings


def _markdown(
    *,
    minutes: int,
    source: LogSource,
    snapshot: dict[str, Any],
    findings: list[dict[str, str]],
    last_seen: dict[str, str | None],
    error_items: list[dict[str, Any]],
) -> str:
    lines = [
        "# عکس فوری عیب‌یابی صداسنج",
        "",
        f"- زمان: {snapshot['generated_at']}",
        f"- بازه: {minutes} دقیقه گذشته",
        f"- منبع لاگ: {source}",
        "",
        "## یافته‌ها",
    ]
    if findings:
        for item in findings:
            lines += [
                f"### [{item['severity']}] {item['title']}",
                item["detail"],
                f"اقدام: {item['action']}",
                "",
            ]
    else:
        lines += ["مورد مشکوکی در این بازه پیدا نشد.", ""]

    lines += ["## شمارش کارها و وضعیت‌ها", ""]
    if snapshot["jobs"]:
        lines += ["| نوع | وضعیت | تعداد | قدیمی‌ترین (ثانیه) |", "| --- | --- | ---: | ---: |"]
        lines += [
            f"| {row['kind']} | {row['status']} | {row['count']} | {row['oldest_seconds'] or 0} |"
            for row in snapshot["jobs"]
        ]
        lines.append("")
    active_calls = snapshot["calls"]
    if active_calls:
        lines += ["| وضعیت تماس | تعداد | قدیمی‌ترین (ثانیه) |", "| --- | ---: | ---: |"]
        lines += [
            f"| {row['status']} | {row['count']} | {row['oldest_seconds'] or 0} |"
            for row in active_calls
        ]
        lines.append("")
    if snapshot["meeting_documents"]:
        lines += ["| سند خروجی | تعداد | قدیمی‌ترین (ثانیه) |", "| --- | ---: | ---: |"]
        lines += [
            f"| {row['status']} | {row['count']} | {row['oldest_seconds'] or 0} |"
            for row in snapshot["meeting_documents"]
        ]
        lines.append("")
    if snapshot["meetings"]:
        lines += ["| جلسه | تعداد | قدیمی‌ترین (ثانیه) |", "| --- | ---: | ---: |"]
        lines += [
            f"| {row['status']} | {row['count']} | {row['oldest_seconds'] or 0} |"
            for row in snapshot["meetings"]
        ]
        lines.append("")
    if snapshot["call_analysis_steps"]:
        lines += ["| مرحله تحلیل تماس | تعداد | قدیمی‌ترین (ثانیه) |", "| --- | ---: | ---: |"]
        lines += [
            f"| {row['status']} | {row['count']} | {row['oldest_seconds'] or 0} |"
            for row in snapshot["call_analysis_steps"]
        ]
        lines.append("")
    if snapshot["meeting_analysis_steps"]:
        lines += ["| مرحله تحلیل جلسه | تعداد | قدیمی‌ترین (ثانیه) |", "| --- | ---: | ---: |"]
        lines += [
            f"| {row['status']} | {row['count']} | {row['oldest_seconds'] or 0} |"
            for row in snapshot["meeting_analysis_steps"]
        ]
        lines.append("")
    lines += [
        f"- Outbox تحویل‌نشده: {snapshot['outbox']['pending']} "
        f"(قدیمی‌ترین {snapshot['outbox']['oldest_seconds'] or 0} ثانیه)",
        "",
    ]

    if last_seen:
        lines += ["## آخرین لاگ هر کانتینر", "", "| کانتینر | آخرین خط |", "| --- | --- |"]
        lines += [
            f"| {container} | {stamp or 'بدون لاگ در بازه'} |"
            for container, stamp in sorted(last_seen.items())
        ]
        lines.append("")

    if error_items:
        lines += ["## نمونه خطاها", ""]
        for entry in error_items[-10:]:
            fields = entry.get("fields")
            code = fields.get("code", "بدون کد") if isinstance(fields, dict) else "بدون کد"
            lines.append(f"- `{entry['ts']}` [{entry['container']}] {code}: {entry['message']}")
        lines.append("")

    lines += [
        "## دستورهای پیشنهادی روی سرور",
        "",
        "```bash",
        "cd /srv/cbi/sedasanj/deploy",
        "docker compose ps",
        "docker compose logs --tail=200 worker-emotion",
        "docker compose logs --tail=200 worker-llm",
        "docker compose logs --tail=200 worker-meeting",
        "docker compose logs --tail=200 worker-dispatch",
        "```",
    ]
    return "\n".join(lines)


async def diagnostics(
    session: AsyncSession,
    settings: Settings,
    *,
    minutes: int,
    source: LogSource,
) -> dict[str, Any]:
    now = datetime.now(UTC)
    start = now - timedelta(minutes=minutes)
    snapshot = await pipeline_snapshot(session)
    log_items: list[dict[str, Any]] = []
    last_seen: dict[str, str | None] = {}
    loki_error: str | None = None

    if source in {"platform", "aiservice_loki"}:
        try:
            discovery = await discover_loki(settings, start=start, end=now)
            pattern = (
                settings.logs_platform_container_regex
                if source == "platform"
                else settings.logs_aiservice_container_regex
            )
            matcher = re.compile(pattern)
            containers = [item for item in discovery["containers"] if matcher.search(item)]
            if source == "aiservice_loki":
                containers = [item for item in containers if not item.startswith("cbi-")]
            error_payload = await query_loki(
                settings,
                source=source,
                levels=("error", "fatal", "warn"),
                start=start,
                end=now,
                limit=2000,
                direction="backward",
            )
            log_items = error_payload["items"]
            semaphore = asyncio.Semaphore(8)

            async def probe(container: str) -> tuple[str, str | None]:
                async with semaphore:
                    try:
                        stamp = await last_seen_loki(settings, container, start=start, end=now)
                    except LogsUnavailable:
                        stamp = None
                    return container, stamp

            results = await asyncio.gather(*(probe(item) for item in containers[:40]))
            last_seen = dict(results)
        except LogsUnavailable as exc:
            loki_error = exc.detail
    else:
        try:
            remote = await fetch_aiservice_logs(session, limit=2000)
            log_items = [
                item for item in remote["items"] if item["level"] in {"warn", "error", "fatal"}
            ]
            last_seen = {"aiservice": (remote["items"][-1]["ts"] if remote["items"] else None)}
        except LogsUnavailable as exc:
            loki_error = exc.detail

    findings = build_findings(snapshot, log_items=log_items, last_seen=last_seen, now=now)
    if loki_error:
        findings.insert(
            0,
            _finding(
                "critical",
                "منبع لاگ در دسترس نیست",
                loki_error,
                "اتصال Loki یا سرویس هوش مصنوعی را بررسی کنید؛ بدون لاگ، تشخیص فقط بر "
                "شمارش‌های دیتابیس استوار است.",
            ),
        )
    error_items = [item for item in log_items if item["level"] in {"error", "fatal"}]
    return {
        "generated_at": snapshot["generated_at"],
        "minutes": minutes,
        "source": source,
        "snapshot": snapshot,
        "findings": findings,
        "last_seen": last_seen,
        "log_errors": loki_error,
        "error_samples": error_items[-20:],
        "markdown": _markdown(
            minutes=minutes,
            source=source,
            snapshot=snapshot,
            findings=findings,
            last_seen=last_seen,
            error_items=error_items,
        ),
    }
