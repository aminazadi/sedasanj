"""In-process ring buffer of real log records for the AI service admin console.

The service runs as its own Docker stack, often on another host, so the SedaSanj platform cannot
read its container output through Loki.  A bounded `logging.Handler` keeps the newest records in
memory and `/api/logs` serves them to the platform (or to the service's own `/admin/logs` page).

The buffer is deliberately small and lossy: it never grows, never touches disk and keeps no
secrets.  Every message is redacted before it is stored.
"""

from __future__ import annotations

import logging
import os
import re
import threading
import traceback
from collections import Counter, deque
from collections.abc import Iterable
from datetime import datetime, timezone
from typing import Any

_DEFAULT_CAPACITY = 4000
_MAX_MESSAGE = 4000
_MAX_FIELD = 400
_MAX_FIELDS = 12

# The console polls `/api/logs` on every refresh. Recording those access lines would fill the
# buffer with the console's own traffic, so they are skipped before they reach the deque.
_SELF_LOG_MARKERS = ("/api/logs", "/admin/logs")
_SELF_LOG_LOGGERS = frozenset({"uvicorn.access"})

_SECRET_PATTERNS = (
    re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+"),
    re.compile(r"(?i)((?:api[_-]?key|token|secret|password)\s*[:=]\s*)[^\s,;]+"),
    re.compile(r"(?i)([?&](?:api[_-]?key|access[_-]?token|token|secret|password)=)[^&#\s]+"),
    re.compile(r"(?i)(https?://[^\s:/]+:)[^@\s]+@"),
    re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"(sk_(?:live|test)_)[A-Za-z0-9_-]+"),
)

_RESERVED = frozenset(
    {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename", "module",
        "exc_info", "exc_text", "stack_info", "lineno", "funcName", "created", "msecs",
        "relativeCreated", "thread", "threadName", "processName", "process", "taskName",
        "message", "asctime",
    }
)

_LEVELS = {
    "DEBUG": "debug",
    "INFO": "info",
    "WARNING": "warn",
    "WARN": "warn",
    "ERROR": "error",
    "CRITICAL": "fatal",
    "FATAL": "fatal",
}


def redact(value: str) -> str:
    """Strip bearer tokens, API keys and URL credentials from one log message."""

    if not value:
        return ""
    cleaned = value.replace("\x00", " ")
    for pattern in _SECRET_PATTERNS:
        cleaned = pattern.sub(r"\1[REDACTED]", cleaned)
    return cleaned


def _truncate(value: str, limit: int) -> str:
    return value if len(value) <= limit else value[:limit] + "…[truncated]"


def _record_fields(record: logging.LogRecord) -> dict[str, str]:
    fields: dict[str, str] = {}
    for key, value in record.__dict__.items():
        if key in _RESERVED or key.startswith("_") or len(fields) >= _MAX_FIELDS:
            continue
        if isinstance(value, (str, int, float, bool)) and value != "":
            fields[key] = _truncate(redact(str(value)), _MAX_FIELD)
    return fields


def record_to_item(record: logging.LogRecord) -> dict[str, Any]:
    """Convert one `LogRecord` into the console's flat JSON shape."""

    message = redact(record.getMessage())
    exception = ""
    if record.exc_info:
        try:
            exception = redact(
                "".join(traceback.format_exception(*record.exc_info))
            )[-_MAX_MESSAGE:]
        except Exception:  # noqa: BLE001 - a broken exception must not break logging
            exception = ""
    level = _LEVELS.get(record.levelname.upper(), record.levelname.lower())
    return {
        "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
        "level": level,
        "logger": record.name,
        "message": _truncate(message, _MAX_MESSAGE),
        "exception": _truncate(exception, _MAX_MESSAGE),
        "thread": record.threadName,
        "fields": _record_fields(record),
    }


def _capacity() -> int:
    try:
        value = int(os.getenv("ASR_LOG_BUFFER_SIZE", str(_DEFAULT_CAPACITY)))
    except ValueError:
        return _DEFAULT_CAPACITY
    return max(200, min(50_000, value))


class RingBufferHandler(logging.Handler):
    """Keep the newest N records in memory; `snapshot` serves a filtered slice."""

    def __init__(self, capacity: int | None = None) -> None:
        super().__init__(logging.DEBUG)
        self.capacity = capacity or _capacity()
        self._records: deque[dict[str, Any]] = deque(maxlen=self.capacity)
        self._lock = threading.Lock()
        self._total = 0
        self._dropped = 0

    def emit(self, record: logging.LogRecord) -> None:
        if getattr(record, "_ring_buffered", False):
            return
        if record.name in _SELF_LOG_LOGGERS:
            try:
                message = record.getMessage()
            except Exception:  # noqa: BLE001 - a malformed record must not break logging
                message = ""
            if any(marker in message for marker in _SELF_LOG_MARKERS):
                return
        record._ring_buffered = True
        try:
            item = record_to_item(record)
        except Exception:  # noqa: BLE001 - logging must never fail the request
            self.handleError(record)
            return
        with self._lock:
            if len(self._records) == self.capacity:
                self._dropped += 1
            self._records.append(item)
            self._total += 1

    @property
    def retained(self) -> int:
        with self._lock:
            return len(self._records)

    def counts(self) -> dict[str, int]:
        with self._lock:
            return dict(Counter(str(item["level"]) for item in self._records))

    def snapshot(
        self,
        *,
        levels: Iterable[str] = (),
        query: str | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        wanted = {level for level in levels if level}
        needle = (query or "").strip().lower()
        with self._lock:
            records = list(self._records)
        if wanted:
            records = [item for item in records if item["level"] in wanted]
        if needle:
            records = [
                item
                for item in records
                if needle in str(item["message"]).lower()
                or needle in str(item["logger"]).lower()
                or needle in str(item.get("exception") or "").lower()
            ]
        capped = max(1, min(int(limit), self.capacity))
        return records[-capped:]

    def clear(self) -> None:
        with self._lock:
            self._records.clear()
            self._dropped = 0

    def meta(self) -> dict[str, Any]:
        with self._lock:
            retained = len(self._records)
            total = self._total
            dropped = self._dropped
        return {
            "capacity": self.capacity,
            "retained": retained,
            "total_seen": total,
            "dropped": dropped,
            "counts": self.counts(),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }


_handler: RingBufferHandler | None = None
_installed = False
_install_lock = threading.Lock()


def handler() -> RingBufferHandler:
    """Return the process-wide buffer, installing logging handlers on first use."""

    global _handler, _installed
    with _install_lock:
        if _handler is None:
            _handler = RingBufferHandler()
        if not _installed:
            _install_handlers(_handler)
            _installed = True
    return _handler


def _install_handlers(buffer: RingBufferHandler) -> None:
    level_name = os.getenv("ASR_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    root = logging.getLogger()
    if root.level == logging.WARNING:
        root.setLevel(level)
    if not any(
        isinstance(existing, logging.StreamHandler)
        and not isinstance(existing, RingBufferHandler)
        for existing in root.handlers
    ):
        stream = logging.StreamHandler()
        stream.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        root.addHandler(stream)

    buffer.setLevel(level)
    root.addHandler(buffer)

    # Uvicorn keeps its own loggers with `propagate = False`; attach the buffer directly so the
    # console also shows startup, shutdown, tracebacks and access lines.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        if buffer not in logger.handlers:
            logger.addHandler(buffer)
