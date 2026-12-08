import contextvars
import json
import logging
import re
import sys
from typing import Any

request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)
tenant_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "tenant_id", default=None
)
call_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("call_id", default=None)

# Header-free messenger platforms carry the webhook secret in `?s=`. Uvicorn's access line includes
# the query string, so the formatter redacts it before the line reaches stdout, Loki or a log file.
_MESSENGER_WEBHOOK_QUERY = re.compile(r"(/v1/messenger/webhook/[^\s?\"']+)\?[^\s\"']*")
_BAZAAR_PURCHASE_TOKEN = re.compile(r"(/devapi/v2/api/validate/[^\s]+?/purchases/)[^/\s?\"']+")

_SOCIAL_CALLBACK_QUERY = re.compile(r"(/v1/social-auth/callback/[^\s?\"']+)\?[^\s\"']*")
_SOCIAL_LAUNCH_STATE = re.compile(r"(/v1/social-auth/launch/)[^/\s?\"']+")
_BALE_BOT_TOKEN = re.compile(r"(https://tapi\.bale\.ai/bot)[^/\s?\"']+")


def _redact_log_secrets(value: str) -> str:
    value = _MESSENGER_WEBHOOK_QUERY.sub(r"\1?[redacted]", value)
    value = _BAZAAR_PURCHASE_TOKEN.sub(r"\1[redacted]", value)
    value = _SOCIAL_CALLBACK_QUERY.sub(r"\1?[redacted]", value)
    value = _SOCIAL_LAUNCH_STATE.sub(r"\1[redacted]", value)
    return _BALE_BOT_TOKEN.sub(r"\1[redacted]", value)


class _SkipSelfAccessFilter(logging.Filter):
    """Keep the log console's own polling out of the API access log.

    Without this, every refresh of `/logs` writes another `GET /v1/admin/logs/query` line, which
    then appears in the console itself and hides the traffic the operator is trying to inspect.
    """

    _PATHS = ("/v1/admin/logs",)

    def filter(self, record: logging.LogRecord) -> bool:
        if record.name != "uvicorn.access":
            return True
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - a malformed record must not break logging
            return True
        return not any(path in message for path in self._PATHS)


class JsonFormatter(logging.Formatter):
    def __init__(self, service: str) -> None:
        super().__init__()
        self.service = service

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname.lower(),
            "service": self.service,
            "request_id": request_id_var.get(),
            "tenant_id": tenant_id_var.get(),
            "call_id": call_id_var.get(),
            "message": _redact_log_secrets(record.getMessage()),
        }
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            payload.update(extra)
        if record.exc_info:
            payload["exception"] = _redact_log_secrets(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(service: str, level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(service))
    handler.addFilter(_SkipSelfAccessFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    for noisy in ("uvicorn.access", "uvicorn.error"):
        logging.getLogger(noisy).handlers = [handler]
        logging.getLogger(noisy).propagate = False


def log_context(**fields: str | None) -> None:
    if "request_id" in fields:
        request_id_var.set(fields["request_id"])
    if "tenant_id" in fields:
        tenant_id_var.set(fields["tenant_id"])
    if "call_id" in fields:
        call_id_var.set(fields["call_id"])
