"""Validation helpers for the JSON filter payloads stored on export jobs."""

from __future__ import annotations

from typing import Any

from app.errors import ApiError


def invalid(message: str) -> ApiError:
    return ApiError("invalid_request", message)


def mapping(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise invalid("فیلترهای خروجی معتبر نیستند.")
    return value


def text(filters: dict[str, Any], key: str, *, max_length: int = 200) -> str | None:
    value = filters.get(key)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > max_length:
        raise invalid(f"مقدار «{key}» معتبر نیست.")
    return value.strip() or None


def date(filters: dict[str, Any], key: str) -> str | None:
    value = filters.get(key)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > 20:
        raise invalid(f"تاریخ «{key}» معتبر نیست.")
    return value


def flag(filters: dict[str, Any], key: str, *, default: bool = False) -> bool:
    value = filters.get(key, default)
    if not isinstance(value, bool):
        raise invalid(f"گزینه «{key}» معتبر نیست.")
    return value


def choice(filters: dict[str, Any], key: str, allowed: tuple[str, ...]) -> str | None:
    value = filters.get(key)
    if value is None or value == "":
        return allowed[0] if allowed else None
    if not isinstance(value, str) or value not in allowed:
        raise invalid(f"مقدار «{key}» معتبر نیست.")
    return value


def choices(filters: dict[str, Any], key: str, allowed: tuple[str, ...]) -> tuple[str, ...]:
    value = filters.get(key, list(allowed))
    if not isinstance(value, list) or not value:
        raise invalid(f"گزینه «{key}» معتبر نیست.")
    picked = tuple(str(item) for item in value)
    if any(item not in allowed for item in picked):
        raise invalid(f"گزینه «{key}» معتبر نیست.")
    return picked
