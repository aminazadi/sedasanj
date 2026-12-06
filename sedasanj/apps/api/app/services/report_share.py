"""Signed read access to one completed report run."""

import base64
import hmac
import re
from uuid import UUID

from app.config import get_settings

_TOKEN = re.compile(r"[A-Za-z0-9_-]{64}")


def _signature(payload: bytes) -> bytes:
    key = get_settings().jwt_secret.encode()
    return hmac.digest(key, b"sedasanj-scheduled-report-share-v1\0" + payload, "sha256")[:16]


def parts(tenant_id: UUID, run_id: UUID) -> tuple[str, str, str]:
    payload = tenant_id.bytes + run_id.bytes
    token = base64.urlsafe_b64encode(payload + _signature(payload)).decode()
    # Each SMS.ir template parameter can hold up to 25 characters.
    return "#" + token[:24], token[24:44], token[44:]


def url(tenant_id: UUID, run_id: UUID) -> str:
    base = get_settings().public_app_url.rstrip("/")
    fragment = ".".join(parts(tenant_id, run_id))
    # Fragments stay out of HTTP request URLs and their access logs.
    return f"{base}/report{fragment}"


def verify(token: str) -> tuple[UUID, UUID] | None:
    if not _TOKEN.fullmatch(token):
        return None
    data = base64.urlsafe_b64decode(token)
    payload, signature = data[:32], data[32:]
    if not hmac.compare_digest(signature, _signature(payload)):
        return None
    return UUID(bytes=payload[:16]), UUID(bytes=payload[16:])
