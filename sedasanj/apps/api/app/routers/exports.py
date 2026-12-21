"""Panel data extraction: durable export jobs for calls, meetings and reports."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Query, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.config import get_settings
from app.deps import TenantSession, UserDep
from app.errors import ApiError
from app.models import ExportJob
from app.services import audit, ratelimit
from app.services.export_center import calls, jobs, meetings, reports
from app.services.storage import get_storage

router = APIRouter(prefix="/v1", tags=["exports"])

ExportKind = Literal["calls", "meetings", "reports"]
KINDS: dict[str, Any] = {"calls": calls, "meetings": meetings, "reports": reports}


class ExportIn(BaseModel):
    kind: ExportKind
    filters: dict[str, Any] = Field(default_factory=dict)
    options: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, max_length=64)


class ExportOut(BaseModel):
    id: UUID
    kind: str
    format: str
    status: str
    progress_done: int
    progress_total: int
    item_count: int
    size_bytes: int | None
    filename: str | None
    error_code: str | None
    error_detail: str | None
    issues: dict[str, int]
    can_download: bool
    can_cancel: bool
    can_retry: bool
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    expires_at: datetime | None


class ExportList(BaseModel):
    items: list[ExportOut]
    total: int
    page: int
    page_size: int


class EstimateOut(BaseModel):
    items: int
    bytes: int
    truncated: bool
    max_items: int
    max_bytes: int


class OptionsOut(BaseModel):
    kinds: list[str]
    formats: list[str]
    max_calls: int
    max_meetings: int
    max_report_runs: int
    max_bytes: int
    ttl_days: int
    daily_jobs: int
    active_jobs: int


def _tenant(principal: UserDep) -> UUID:
    assert principal.tenant_id is not None
    return principal.tenant_id


def _is_admin(principal: UserDep) -> bool:
    return principal.role == "org_admin"


def _require_kind(principal: UserDep, kind: str) -> None:
    if kind not in KINDS:
        raise ApiError("export_unsupported_format", "نوع خروجی پشتیبانی نمی‌شود.")
    if kind == "reports" and not _is_admin(principal):
        raise ApiError("panel_access_denied", "خروجی گزارش‌ها فقط برای مدیر سازمان است.")


def _visible(principal: UserDep, job: ExportJob) -> bool:
    if job.tenant_id != principal.tenant_id:
        return False
    return _is_admin(principal) or job.requested_by == principal.id


async def _job(session: TenantSession, principal: UserDep, export_id: UUID) -> ExportJob:
    job = await session.get(ExportJob, export_id)
    if job is None or not _visible(principal, job):
        raise jobs.not_found()
    return job


@router.get("/exports/options", response_model=OptionsOut)
async def export_options(principal: UserDep) -> OptionsOut:
    settings = get_settings()
    return OptionsOut(
        kinds=list(KINDS),
        formats=["zip"],
        max_calls=settings.export_max_calls,
        max_meetings=settings.export_max_meetings,
        max_report_runs=settings.export_max_report_runs,
        max_bytes=settings.export_max_bytes,
        ttl_days=settings.export_artifact_ttl_days,
        daily_jobs=settings.export_daily_jobs_per_user,
        active_jobs=settings.export_active_jobs_per_tenant,
    )


@router.get("/exports/report-runs")
async def report_runs(
    principal: UserDep,
    session: TenantSession,
    from_: Annotated[str, Query(alias="from", max_length=20)],
    to: Annotated[str, Query(max_length=20)],
    q: Annotated[str, Query(max_length=200)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[dict[str, Any]]:
    _require_kind(principal, "reports")
    probe = ExportJob(
        tenant_id=_tenant(principal),
        options={"requester_role": principal.role},
        filters={"from": from_, "to": to, "q": q},
    )
    return await reports.search_runs(probe, session, offset)


@router.post("/exports/estimate", response_model=EstimateOut)
async def estimate_export(
    body: ExportIn, principal: UserDep, session: TenantSession
) -> EstimateOut:
    _require_kind(principal, body.kind)
    await ratelimit.enforce(f"export-estimate:{principal.id}", 60)
    tenant_id = _tenant(principal)
    probe = ExportJob(
        tenant_id=tenant_id,
        requested_by=principal.id,
        kind=body.kind,
        format="zip",
        filters=body.filters,
        options={
            **body.options,
            "requester_role": principal.role,
            "requester_kind": principal.kind,
        },
    )
    kind = KINDS[body.kind]
    items, size = await kind.estimate(probe, session)
    settings = get_settings()
    cap = {
        "calls": settings.export_max_calls,
        "meetings": settings.export_max_meetings,
        "reports": settings.export_max_report_runs,
    }[body.kind]
    return EstimateOut(
        items=items,
        bytes=size,
        truncated=items > cap or size > settings.export_max_bytes,
        max_items=cap,
        max_bytes=settings.export_max_bytes,
    )


@router.post("/exports", response_model=ExportOut, status_code=status.HTTP_202_ACCEPTED)
async def create_export(
    body: ExportIn,
    principal: UserDep,
    session: TenantSession,
) -> ExportOut:
    _require_kind(principal, body.kind)
    await ratelimit.enforce(f"export-create:{principal.id}", 30)
    job = await jobs.create(
        session,
        principal,
        kind=body.kind,
        filters=body.filters,
        options={
            **body.options,
            "requester_role": principal.role,
            "requester_kind": principal.kind,
        },
        idempotency_key=body.idempotency_key,
    )
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=_tenant(principal),
        action="exports.create",
        payload={"export_id": str(job.id), "kind": job.kind},
    )
    await session.commit()
    return ExportOut(**jobs.view(job))


@router.get("/exports", response_model=ExportList)
async def list_exports(
    principal: UserDep,
    session: TenantSession,
    kind: Annotated[str | None, Query()] = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    from_: Annotated[str | None, Query(alias="from")] = None,
    to: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ExportList:
    from app.routers.calls import _parse_date_boundary

    conditions = [ExportJob.tenant_id == _tenant(principal)]
    if start := _parse_date_boundary(from_, end=False):
        conditions.append(ExportJob.created_at >= start)
    if end := _parse_date_boundary(to, end=True):
        conditions.append(ExportJob.created_at <= end)
    if not _is_admin(principal):
        conditions.append(ExportJob.requested_by == principal.id)
    if kind:
        conditions.append(ExportJob.kind == kind)
    if status_filter:
        conditions.append(ExportJob.status == status_filter)
    total = int(
        await session.scalar(select(func.count()).select_from(ExportJob).where(*conditions)) or 0
    )
    rows = (
        await session.scalars(
            select(ExportJob)
            .where(*conditions)
            .order_by(ExportJob.created_at.desc(), ExportJob.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return ExportList(
        items=[ExportOut(**jobs.view(row)) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/exports/{export_id}", response_model=ExportOut)
async def get_export(export_id: UUID, principal: UserDep, session: TenantSession) -> ExportOut:
    return ExportOut(**jobs.view(await _job(session, principal, export_id)))


@router.get("/exports/{export_id}/download", response_class=StreamingResponse)
async def download_export(
    export_id: UUID,
    principal: UserDep,
    session: TenantSession,
) -> StreamingResponse:
    job = await _job(session, principal, export_id)
    if job.status != "succeeded" or job.object_key is None:
        raise jobs.not_ready()
    if job.expires_at is not None and job.expires_at <= datetime.now(UTC):
        raise jobs.expired()
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=_tenant(principal),
        action="exports.download",
        payload={"export_id": str(job.id), "kind": job.kind},
    )
    await session.commit()
    filename = job.filename or f"sedasanj-{job.kind}.zip"
    storage = get_storage()
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
        "Cache-Control": "private, no-store",
    }
    if job.size_bytes is not None:
        headers["Content-Length"] = str(job.size_bytes)
    return StreamingResponse(
        storage.iter_chunks(job.object_key),
        media_type="application/zip",
        headers=headers,
    )


@router.post("/exports/{export_id}/cancel", response_model=ExportOut)
async def cancel_export(export_id: UUID, principal: UserDep, session: TenantSession) -> ExportOut:
    job = await _job(session, principal, export_id)
    await jobs.request_cancel(session, job)
    await session.commit()
    return ExportOut(**jobs.view(job))


@router.post("/exports/{export_id}/retry", response_model=ExportOut)
async def retry_export(export_id: UUID, principal: UserDep, session: TenantSession) -> ExportOut:
    job = await _job(session, principal, export_id)
    await jobs.retry(session, job)
    await session.commit()
    return ExportOut(**jobs.view(job))


@router.delete("/exports/{export_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_export(export_id: UUID, principal: UserDep, session: TenantSession) -> Response:
    job = await _job(session, principal, export_id)
    await jobs.delete(session, job)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
