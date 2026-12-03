"""Administrator access to the service's in-process log ring buffer."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response

from asr_service.infrastructure.log_buffer import handler

from ..dependencies import authorize_admin

router = APIRouter(
    prefix="/api", tags=["Usage analytics"], dependencies=[Depends(authorize_admin)]
)

_LEVEL_ALIASES = {
    "trace": "debug",
    "debug": "debug",
    "info": "info",
    "notice": "info",
    "warn": "warn",
    "warning": "warn",
    "error": "error",
    "critical": "fatal",
    "fatal": "fatal",
}


def _levels(value: str | None) -> list[str]:
    if not value:
        return []
    levels: list[str] = []
    for item in value.split(","):
        level = _LEVEL_ALIASES.get(item.strip().lower())
        if level and level not in levels:
            levels.append(level)
    return levels


def _item_text(item: dict[str, Any]) -> str:
    """One buffered record as a shell-style text block with its full timestamp."""

    logger = str(item.get("logger") or "asr_service")
    level = str(item.get("level") or "info").upper()
    lines = [f"{item.get('ts') or ''}  {level:<5}  {logger}  {item.get('message') or ''}"]
    fields = item.get("fields") or {}
    extra = "  ".join(
        f"{key}={value}" for key, value in fields.items() if key not in {"logger", "exception"}
    )
    if extra:
        lines.append(f"    {extra}")
    exception = item.get("exception")
    if exception:
        lines.extend(f"    {line}" for line in str(exception).splitlines())
    return "\n".join(lines)


@router.get("/logs/export")
def export_logs(
    level: Annotated[str | None, Query(description="Comma-separated levels")] = None,
    q: Annotated[str | None, Query(max_length=500)] = None,
    limit: Annotated[int, Query(ge=1, le=50000)] = 5000,
) -> Response:
    """Download the whole buffered window as a timestamped `.txt` file."""

    buffer = handler()
    items = buffer.snapshot(levels=_levels(level), query=q, limit=limit)
    generated = datetime.now(timezone.utc)
    header = [
        "# AI service log export",
        f"# generated_at: {generated.isoformat()}",
        f"# lines: {len(items)}",
        f"# retained: {buffer.retained}",
        f"# capacity: {buffer.capacity}",
        f"# levels: {level or 'all'}",
        f"# search: {q or '-'}",
    ]
    body = "\n\n".join(_item_text(item) for item in items)
    text = "\n".join(header) + "\n\n" + (f"{body}\n" if body else "")
    filename = f"aiservice-logs-{generated:%Y%m%d-%H%M%S}.txt"
    return Response(
        content=text,
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/logs")
def list_logs(
    level: Annotated[str | None, Query(description="Comma-separated levels")] = None,
    q: Annotated[str | None, Query(max_length=500)] = None,
    limit: Annotated[int, Query(ge=1, le=5000)] = 500,
) -> dict:
    """Return the newest buffered records, oldest first, for the admin console."""

    buffer = handler()
    items = buffer.snapshot(levels=_levels(level), query=q, limit=limit)
    return {
        "items": items,
        "count": len(items),
        "meta": buffer.meta(),
    }


@router.get("/logs/meta")
def logs_meta() -> dict:
    """Buffer capacity and per-level counts without transferring the records."""

    return handler().meta()


@router.delete("/logs")
def clear_logs() -> dict:
    """Empty the in-memory buffer. Container stdout/stderr is untouched."""

    buffer = handler()
    before = buffer.retained
    buffer.clear()
    return {"cleared": before}
