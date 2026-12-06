"""Internal (service-to-service) log console endpoints.

These mirror `/v1/admin/logs/*` but authenticate with a long-lived shared secret
(`MCP_INTERNAL_TOKEN`) instead of a staff JWT. They exist so in-network services such
as the MCP log server can read logs/diagnostics without an expiring admin token.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, NoReturn

from fastapi import APIRouter, Query, Response

from app.config import Settings, get_settings
from app.db import session_scope
from app.deps import InternalLogsDep
from app.errors import ApiError
from app.services import logs_console
from app.services.logs_console import LogDirection, LogSource, LogsUnavailable, parse_bound

router = APIRouter(prefix="/internal/logs", tags=["internal"])


def _raise(exc: LogsUnavailable) -> NoReturn:
    raise ApiError(exc.code, exc.detail)


def _window(
    settings: Settings, *, minutes: int, start: str | None, end: str | None
) -> tuple[datetime, datetime]:
    now = datetime.now(UTC)
    end_at = parse_bound(end, now)
    start_at = parse_bound(start, end_at - timedelta(minutes=minutes))
    if start_at >= end_at:
        raise ApiError("logs_query_invalid", "start must be before end")
    if end_at - start_at > timedelta(hours=settings.logs_max_window_hours):
        raise ApiError(
            "logs_query_invalid",
            f"window exceeds {settings.logs_max_window_hours} hours",
        )
    return start_at, end_at


@router.get("/meta")
async def logs_meta(_: InternalLogsDep) -> dict[str, Any]:
    settings = get_settings()
    now = datetime.now(UTC)
    loki: dict[str, Any] = {
        "configured": bool(settings.loki_url),
        "url": settings.loki_url,
        "available": False,
        "containers": [],
        "services": [],
        "error": None,
        "max_lines": settings.logs_max_lines,
        "max_window_hours": settings.logs_max_window_hours,
        "retention_hours": 720,
    }
    if settings.loki_url:
        try:
            discovery = await logs_console.discover_loki(
                settings, start=now - timedelta(hours=6), end=now
            )
            loki.update(
                {
                    "available": True,
                    "containers": discovery["containers"],
                    "services": discovery["services"],
                }
            )
        except LogsUnavailable as exc:
            loki["error"] = exc.detail
    return {"generated_at": now.isoformat(), "loki": loki, "sources": []}


@router.get("/query")
async def logs_query(
    response: Response,
    _: InternalLogsDep,
    source: Annotated[LogSource, Query()] = "platform",
    container: Annotated[list[str] | None, Query()] = None,
    level: Annotated[list[str] | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=500)] = None,
    minutes: Annotated[int, Query(ge=1, le=1440)] = 15,
    start: Annotated[str | None, Query()] = None,
    end: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1)] = 500,
    direction: Annotated[LogDirection, Query()] = "backward",
) -> dict[str, Any]:
    settings = get_settings()
    response.headers["Cache-Control"] = "no-store"
    try:
        start_at, end_at = _window(settings, minutes=minutes, start=start, end=end)
        return await logs_console.query_loki(
            settings,
            source=source,
            containers=container or (),
            levels=level or (),
            search=q,
            start=start_at,
            end=end_at,
            limit=limit,
            direction=direction,
        )
    except LogsUnavailable as exc:
        _raise(exc)


@router.get("/diagnostics")
async def logs_diagnostics(
    response: Response,
    _: InternalLogsDep,
    source: Annotated[LogSource, Query()] = "platform",
    minutes: Annotated[int, Query(ge=1, le=1440)] = 15,
) -> dict[str, Any]:
    settings = get_settings()
    response.headers["Cache-Control"] = "no-store"
    try:
        async with session_scope(None, staff=True) as session:
            return await logs_console.diagnostics(session, settings, minutes=minutes, source=source)
    except LogsUnavailable as exc:
        _raise(exc)
