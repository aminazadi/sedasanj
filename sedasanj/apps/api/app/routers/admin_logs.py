"""Super-admin log console endpoints.

Everything here reads *real* container output: platform containers through Loki (fed by promtail)
and the AI service through its in-process ring buffer. Nothing here can change or delete a log.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, NoReturn

from fastapi import APIRouter, Query, Response

from app.config import Settings, get_settings
from app.deps import StaffSession, SuperAdminDep
from app.errors import ApiError
from app.services import logs_console
from app.services.logs_console import LogDirection, LogSource, LogsUnavailable, parse_bound
from app.services.platform import resolve_provider_settings

router = APIRouter(prefix="/v1/admin/logs", tags=["admin"])


def _raise(exc: LogsUnavailable) -> NoReturn:
    raise ApiError(exc.code, exc.detail)


def _window(
    settings: Settings, *, minutes: int, start: str | None, end: str | None
) -> tuple[datetime, datetime]:
    now = datetime.now(UTC)
    end_at = parse_bound(end, now)
    start_at = parse_bound(start, end_at - timedelta(minutes=minutes))
    if start_at >= end_at:
        raise ApiError("logs_query_invalid", "زمان شروع باید پیش از زمان پایان باشد")
    if end_at - start_at > timedelta(hours=settings.logs_max_window_hours):
        raise ApiError(
            "logs_query_invalid",
            f"بازه انتخابی بیش از {settings.logs_max_window_hours} ساعت است؛ بازه را کوتاه‌تر کنید",
        )
    return start_at, end_at


@router.get("/meta")
async def logs_meta(staff: SuperAdminDep, session: StaffSession) -> dict[str, Any]:
    """What the console can read from this deployment: sources, containers and retention."""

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

    ai: dict[str, Any] = {"configured": False, "base_url": None, "console_url": None}
    try:
        runtime = await resolve_provider_settings(session)
        base = (runtime.asr_provider_base_url or runtime.voicesanj_base_url or "").rstrip("/")
        if base:
            ai = {
                "configured": bool(runtime.asr_provider_api_key or runtime.voicesanj_api_key),
                "base_url": base,
                "console_url": f"{base}/admin/logs",
            }
    except Exception:  # noqa: BLE001 - a broken setting must not break the console page
        pass

    return {
        "generated_at": now.isoformat(),
        "loki": loki,
        "aiservice": ai,
        "sources": [
            {"id": "platform", "label": "کانتینرهای صداسنج (Loki)"},
            {"id": "aiservice", "label": "سرویس هوش مصنوعی (ریموت)"},
            {"id": "aiservice_loki", "label": "سرویس هوش مصنوعی (Loki)"},
        ],
    }


@router.get("/query")
async def logs_query(
    response: Response,
    staff: SuperAdminDep,
    session: StaffSession,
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
    """Read a bounded slice of container logs. The response is never cached."""

    settings = get_settings()
    response.headers["Cache-Control"] = "no-store"
    try:
        start_at, end_at = _window(settings, minutes=minutes, start=start, end=end)
        if source == "aiservice":
            payload = await logs_console.fetch_aiservice_logs(
                session, levels=level or (), search=q, limit=limit
            )
            payload["start"] = start_at.isoformat()
            payload["end"] = end_at.isoformat()
            return payload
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


@router.get("/export")
async def logs_export(
    staff: SuperAdminDep,
    session: StaffSession,
    source: Annotated[LogSource, Query()] = "platform",
    container: Annotated[list[str] | None, Query()] = None,
    level: Annotated[list[str] | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=500)] = None,
    minutes: Annotated[int, Query(ge=1, le=1440)] = 15,
    start: Annotated[str | None, Query()] = None,
    end: Annotated[str | None, Query()] = None,
) -> Response:
    """Download a complete, timestamped `.txt` export of the selected window."""

    settings = get_settings()
    try:
        start_at, end_at = _window(settings, minutes=minutes, start=start, end=end)
        payload = await logs_console.export_logs(
            session,
            settings,
            source=source,
            containers=container or (),
            levels=level or (),
            search=q,
            start=start_at,
            end=end_at,
        )
    except LogsUnavailable as exc:
        _raise(exc)
    return Response(
        content=payload["text"],
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{payload["filename"]}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/diagnostics")
async def logs_diagnostics(
    response: Response,
    staff: SuperAdminDep,
    session: StaffSession,
    source: Annotated[LogSource, Query()] = "platform",
    minutes: Annotated[int, Query(ge=1, le=1440)] = 15,
) -> dict[str, Any]:
    """Queue/DB snapshot plus the most suspicious log findings, with a copyable report."""

    settings = get_settings()
    response.headers["Cache-Control"] = "no-store"
    try:
        return await logs_console.diagnostics(session, settings, minutes=minutes, source=source)
    except LogsUnavailable as exc:
        _raise(exc)
