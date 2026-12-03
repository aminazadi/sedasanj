"""Administrator access to the service's in-process log ring buffer."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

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
