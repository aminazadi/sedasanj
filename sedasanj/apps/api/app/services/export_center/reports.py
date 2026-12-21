"""Scheduled report export: the rendered runs of one report or a whole range."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import ExportJob, ScheduledReportRun
from app.services import document_pdf, report_export
from app.services.call_export import TEHRAN, to_jalali
from app.services.export_center import params
from app.services.export_center.bundle import BundleWriter, too_large
from app.services.storage import Storage

REPORT_FORMATS = ("pdf", "xlsx", "md")
APPROX_BYTES_PER_RUN = 60_000


@dataclass
class BuildResult:
    items: int = 0
    issues: dict[str, int] = field(default_factory=dict)


def _require_admin(job: ExportJob) -> None:
    if str(job.options.get("requester_role") or "") != "org_admin":
        raise ApiError("panel_access_denied", "این خروجی فقط برای مدیر سازمان است.")


def _statement(job: ExportJob) -> Select[tuple[ScheduledReportRun]]:
    from app.routers.calls import _parse_date_boundary

    _require_admin(job)
    filters = params.mapping(job.filters)
    stmt = select(ScheduledReportRun).where(
        ScheduledReportRun.tenant_id == job.tenant_id,
        ScheduledReportRun.status == "succeeded",
        ScheduledReportRun.content.is_not(None),
    )
    if "run_ids" in filters:
        ids = filters["run_ids"]
        if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
            raise params.invalid("گزارش‌ها را دوباره از فهرست انتخاب کنید.")
        if len(ids) > get_settings().export_max_report_runs:
            raise too_large()
        try:
            stmt = stmt.where(ScheduledReportRun.id.in_([UUID(i) for i in ids]))
        except ValueError as exc:
            raise params.invalid("گزارش‌ها را دوباره از فهرست انتخاب کنید.") from exc
    if (report_id := params.text(filters, "report_id", max_length=40)) is not None:
        try:
            stmt = stmt.where(ScheduledReportRun.report_id == UUID(report_id))
        except ValueError as exc:
            raise params.invalid("شناسه گزارش معتبر نیست.") from exc
    if (from_ := params.date(filters, "from")) is not None:
        boundary = _parse_date_boundary(from_, end=False)
        if boundary is not None:
            stmt = stmt.where(ScheduledReportRun.created_at >= boundary)
    if (to := params.date(filters, "to")) is not None:
        boundary = _parse_date_boundary(to, end=True)
        if boundary is not None:
            stmt = stmt.where(ScheduledReportRun.created_at <= boundary)
    if (q := params.text(filters, "q")) is not None:
        stmt = stmt.where(
            or_(
                ScheduledReportRun.title.ilike(f"%{q}%"),
                ScheduledReportRun.name.ilike(f"%{q}%"),
            )
        )
    return stmt.order_by(ScheduledReportRun.created_at.desc(), ScheduledReportRun.id.desc())


async def search_runs(job: ExportJob, session: AsyncSession, offset: int) -> list[dict[str, Any]]:
    run = ScheduledReportRun
    stmt = _statement(job).with_only_columns(run.id, run.title, run.name, run.created_at)
    rows = await session.execute(stmt.offset(offset).limit(21))
    return [dict(row) for row in rows.mappings()]


def _window(run: ScheduledReportRun) -> tuple[str, str]:
    try:
        zone = ZoneInfo(run.timezone)
    except (ValueError, ZoneInfoNotFoundError):
        zone = TEHRAN
    return f"{to_jalali(run.from_date, zone)} تا {to_jalali(run.to_date, zone)}", zone.key


async def estimate(job: ExportJob, session: AsyncSession) -> tuple[int, int]:
    stmt = _statement(job)
    ids = stmt.with_only_columns(ScheduledReportRun.id).order_by(None).subquery()
    items = int(await session.scalar(select(func.count()).select_from(ids)) or 0)
    return items, items * APPROX_BYTES_PER_RUN


def _render(run: ScheduledReportRun, fmt: str) -> bytes:
    window, zone_key = _window(run)
    title = run.title or run.name
    content = run.content or ""
    if fmt == "pdf":
        charts = run.charts if isinstance(run.charts, list) else None
        document = report_export.document_for(
            title=title,
            run_name=run.name,
            window=window,
            zone_key=zone_key,
            content=content,
            charts=charts,
        )
        return document_pdf.render(document)
    if fmt == "xlsx":
        return report_export.xlsx(title=title, window=window, content=content)
    return content.encode("utf-8")


async def build(
    job: ExportJob,
    *,
    storage: Storage,
    session: AsyncSession,
    path: Path,
    on_item: Callable[[int, int], Awaitable[None]] | None = None,
) -> BuildResult:
    settings = get_settings()
    filters = params.mapping(job.filters)
    fmt = params.choice(filters, "format", REPORT_FORMATS) or "pdf"
    runs = (await session.scalars(_statement(job).limit(settings.export_max_report_runs + 1))).all()
    if len(runs) > settings.export_max_report_runs:
        raise too_large()
    if not runs:
        raise ApiError(
            "export_empty", "هیچ گزارش آماده‌ای با این فیلترها پیدا نشد؛ بازه را تغییر دهید."
        )
    result = BuildResult()
    now = datetime.now(UTC)
    index: list[tuple[str, str, str]] = []
    with BundleWriter(path, byte_limit=settings.export_max_bytes) as bundle:
        for position, run in enumerate(runs, start=1):
            title = run.title or run.name
            data = await asyncio.to_thread(_render, run, fmt)
            name = report_export.filename(title, run.id, fmt)
            bundle.add_bytes(f"reports/{name}", data)
            index.append((str(run.id), title, name))
            if on_item is not None:
                await on_item(position, len(runs))
        result.items = len(runs)
        bundle.add_text(
            "reports.csv",
            "run_id,title,file\n"
            + "\n".join(f"{rid},{title.replace(',', ' ')},{name}" for rid, title, name in index)
            + "\n",
        )
        bundle.add_manifest(
            {
                "kind": "reports",
                "format": fmt,
                "generated_at": now.isoformat(),
                "count": result.items,
                "filters": filters,
            }
        )
    return result
