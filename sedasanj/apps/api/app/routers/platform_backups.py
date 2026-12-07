from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.deps import StaffSession, SuperAdminDep, client_ip
from app.errors import ApiError
from app.models import PlatformBackupRun
from app.routers.admin import _verify_sensitive_staff_action
from app.services import audit, platform_backup, ratelimit

router = APIRouter(prefix="/v1/admin/platform-backups", tags=["admin"])


class Confirmation(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    totp_code: str | None = Field(default=None, pattern=r"^[0-9]{6}$")


class SettingsChange(Confirmation):
    schedule: platform_backup.BackupSchedule
    destination: platform_backup.DestinationConfig | None = None
    credentials: platform_backup.DestinationSecret | None = None


class CaptureRequest(Confirmation):
    confirm_maintenance: Literal[True]


class DrillResult(Confirmation):
    succeeded: bool
    archive_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    duration_seconds: int = Field(ge=1, le=604800)


async def _confirm(
    session: StaffSession,
    staff: SuperAdminDep,
    payload: Confirmation,
    request: Request,
    action: str,
    run_id: UUID | None = None,
) -> None:
    await ratelimit.enforce(f"platform-backup:{staff.id}", 12)
    await _verify_sensitive_staff_action(
        session, staff, payload.current_password, payload.totp_code
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        tenant_id=None,
        action=f"platform_backup.{action}",
        payload={"run_id": str(run_id)} if run_id else {},
        ip=client_ip(request),
    )


async def _get_run(session: StaffSession, run_id: UUID) -> PlatformBackupRun:
    row = await session.get(PlatformBackupRun, run_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "درخواست بک‌آپ پیدا نشد.")
    return row


@router.get("/settings")
async def get_settings(staff: SuperAdminDep, session: StaffSession) -> dict[str, Any]:
    return (await platform_backup.policy(session)).public()


@router.put("/settings")
async def save_settings(
    payload: SettingsChange,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await _confirm(session, staff, payload, request, "settings_changed")
    current = await platform_backup.update_policy(
        session,
        payload.schedule,
        payload.destination,
        payload.credentials,
    )
    return current.public()


@router.get("/status")
async def status(staff: SuperAdminDep, session: StaffSession) -> dict[str, Any]:
    current = await platform_backup.policy(session)
    host = await platform_backup.setting(session, platform_backup.HOST_KEY)
    latest: dict[str, Any] = {}
    for kind, statuses in (
        ("backup", ("local_verified", "transferring", "succeeded", "failed")),
        ("probe", ("succeeded", "failed")),
        ("drill", ("succeeded", "failed")),
    ):
        row = await session.scalar(
            select(PlatformBackupRun)
            .where(
                PlatformBackupRun.kind == kind,
                PlatformBackupRun.status.in_(statuses),
            )
            .order_by(PlatformBackupRun.updated_at.desc())
            .limit(1)
        )
        latest[kind] = platform_backup.run_out(row) if row else None
    remote = await session.scalar(
        select(PlatformBackupRun)
        .where(
            PlatformBackupRun.kind == "backup",
            PlatformBackupRun.status == "succeeded",
            PlatformBackupRun.policy_revision == current.revision,
            ~PlatformBackupRun.details.has_key("retired_at"),
        )
        .order_by(PlatformBackupRun.completed_at.desc())
        .limit(1)
    )
    local = await session.scalar(
        select(PlatformBackupRun)
        .where(
            PlatformBackupRun.kind == "backup",
            PlatformBackupRun.details.has_key("sha256"),
            ~PlatformBackupRun.details.has_key("local_pruned"),
        )
        .order_by(PlatformBackupRun.created_at.desc())
        .limit(1)
    )
    return {
        "destination_verified": current.verified,
        "enabled": current.enabled,
        "last_host_contact": host.updated_at if host else None,
        "last_local_backup": platform_backup.run_out(local) if local else None,
        "last_remote_backup": platform_backup.run_out(remote) if remote else None,
        "latest": latest,
    }


@router.get("/runs")
async def runs(
    staff: SuperAdminDep,
    session: StaffSession,
    kind: Literal["backup", "probe", "drill"] | None = None,
    status: Literal["queued", "capturing", "local_verified", "transferring", "succeeded", "failed"]
    | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict[str, Any]:
    query = select(PlatformBackupRun)
    if kind:
        query = query.where(PlatformBackupRun.kind == kind)
    if status:
        query = query.where(PlatformBackupRun.status == status)
    rows = (
        await session.scalars(
            query.order_by(
                PlatformBackupRun.created_at.desc(),
                PlatformBackupRun.id.desc(),
            )
            .offset(offset)
            .limit(limit + 1)
        )
    ).all()
    return {
        "items": [platform_backup.run_out(row) for row in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit else None,
    }


@router.post("/test", status_code=202)
async def test_destination(
    payload: Confirmation,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await platform_backup.serialize(session)
    current = await platform_backup.policy(session)
    if current.destination is None:
        raise platform_backup.not_ready("ابتدا مقصد و اعتبارنامه را ذخیره کنید.")
    existing = await session.scalar(
        select(PlatformBackupRun)
        .where(
            PlatformBackupRun.kind == "probe",
            PlatformBackupRun.status.in_(platform_backup.ACTIVE),
        )
        .limit(1)
    )
    if existing is not None:
        await _confirm(session, staff, payload, request, "test_requested", existing.id)
        return platform_backup.run_out(existing)
    row = platform_backup.add_run(session, "probe", current, request_id=request.state.request_id)
    await _confirm(session, staff, payload, request, "test_requested", row.id)
    await session.flush()
    return platform_backup.run_out(row)


@router.post("/runs", status_code=202)
async def capture(
    payload: CaptureRequest,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await platform_backup.serialize(session)
    current = await platform_backup.policy(session)
    host = await platform_backup.setting(session, platform_backup.HOST_KEY)
    if (
        not current.verified
        or not host
        or host.updated_at < datetime.now(UTC) - timedelta(minutes=5)
    ):
        raise platform_backup.not_ready()
    row = await session.scalar(
        select(PlatformBackupRun)
        .where(
            PlatformBackupRun.kind == "backup",
            PlatformBackupRun.status.in_(platform_backup.ACTIVE),
        )
        .limit(1)
    )
    if row is None:
        row = platform_backup.add_run(
            session, "backup", current, request_id=request.state.request_id
        )
    await _confirm(session, staff, payload, request, "capture_requested", row.id)
    await session.flush()
    return platform_backup.run_out(row)


@router.post("/runs/{run_id}/retry", status_code=202)
async def retry(
    run_id: UUID,
    payload: Confirmation,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    await platform_backup.serialize(session)
    row = await _get_run(session, run_id)
    current = await platform_backup.policy(session)
    if (
        row.kind != "backup"
        or row.status != "failed"
        or not row.details.get("sha256")
        or row.details.get("local_pruned")
        or row.policy_revision != current.revision
        or not current.verified
    ):
        raise platform_backup.not_ready("نسخهٔ محلی یا مقصد همین اجرا را بررسی کنید.")
    await _confirm(session, staff, payload, request, "transfer_retried", row.id)
    platform_backup.finish(row, "local_verified")
    return platform_backup.run_out(row)


@router.post("/runs/{run_id}/drills", status_code=201)
async def record_drill(
    run_id: UUID,
    payload: DrillResult,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    source = await _get_run(session, run_id)
    if (
        source.kind != "backup"
        or source.status != "succeeded"
        or (source.details.get("sha256") != payload.archive_sha256)
    ):
        raise platform_backup.not_ready("هش گزارش با نسخهٔ تأییدشدهٔ مقصد مطابقت ندارد.")
    current = await platform_backup.policy(session)
    row = platform_backup.add_run(session, "drill", current, source_id=source.id)
    await _confirm(session, staff, payload, request, "drill_recorded", row.id)
    row.details = {"sha256": payload.archive_sha256, "duration_seconds": payload.duration_seconds}
    platform_backup.finish(
        row,
        "succeeded" if payload.succeeded else "failed",
        None if payload.succeeded else "platform_backup_drill_failed",
    )
    await session.flush()
    return platform_backup.run_out(row)
