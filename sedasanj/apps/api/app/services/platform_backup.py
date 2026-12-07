from __future__ import annotations

import base64
import ipaddress
from datetime import UTC, datetime, time, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import PlatformBackupRun, PlatformSetting
from app.services.platform_secrets import decrypt_secret, encrypt_secret

POLICY_KEY = "platform_backup_policy"
HOST_KEY = "platform_backup_host"
TEHRAN = ZoneInfo("Asia/Tehran")
ACTIVE = ("queued", "capturing", "local_verified", "transferring")
BACKUP_ERRORS = {
    "platform_backup_destination": "میزبان، مسیر، اعتبارنامه و هویت سرور را بررسی کنید.",
    "platform_backup_not_ready": "آخرین نتیجهٔ آزمون مقصد و وضعیت اجراکننده را بررسی کنید.",
    "platform_backup_capture_failed": "فضا و گزارش ثبت نسخه را روی میزبان بررسی کنید.",
    "platform_backup_transfer_failed": (
        "دسترسی و فضای مقصد را بررسی و همان نسخه را دوباره ارسال کنید."
    ),
    "platform_backup_drill_failed": "گزارش محیط ایزوله و کلید بازیابی را بررسی کنید.",
}


class DestinationConfig(BaseModel):
    protocol: Literal["ftps", "sftp", "ftp"] = "ftps"
    host: str = Field(pattern=r"^[a-zA-Z0-9:.\-]{1,253}$")
    port: int = Field(ge=1, le=65535)
    directory: str = Field(pattern=r"^/[a-zA-Z0-9_./-]{0,250}$")
    username: str = Field(pattern=r"^[^:\x00-\x1f\x7f]{1,128}$")
    host_fingerprint: str = Field(default="", max_length=64)

    @model_validator(mode="after")
    def check_destination(self) -> DestinationConfig:
        if self.host.startswith("-") or self.host.endswith("-"):
            raise ValueError("invalid backup host")
        self.directory = self.directory.rstrip("/") or "/"
        if any(part in {"", ".", ".."} for part in self.directory.split("/")[1:]) and (
            self.directory != "/"
        ):
            raise ValueError("invalid backup directory")
        if self.protocol == "sftp":
            value = self.host_fingerprint.removeprefix("SHA256:")
            try:
                raw = base64.b64decode(value + "=" * (-len(value) % 4), validate=True)
            except ValueError:
                raise ValueError("invalid SSH host fingerprint") from None
            if len(raw) != 32:
                raise ValueError("invalid SSH host fingerprint")
            self.host_fingerprint = base64.b64encode(raw).decode("ascii")
        else:
            self.host_fingerprint = ""
        return self


class DestinationSecret(BaseModel):
    password: str = Field(default="", max_length=2048, pattern=r"^[^\x00-\x1f\x7f]*$")
    private_key: str = Field(default="", max_length=32768, pattern=r"^[^\x00]*$")
    passphrase: str = Field(default="", max_length=2048, pattern=r"^[^\x00-\x1f\x7f]*$")


class BackupSchedule(BaseModel):
    enabled: bool = False
    hour: int = Field(default=3, ge=0, le=23)
    minute: int = Field(default=0, ge=0, le=59)
    pause_minutes: int = Field(default=30, ge=5, le=120)
    local_retention_days: int = Field(default=7, ge=1, le=365)
    local_keep_last: int = Field(default=2, ge=2, le=100)
    remote_retention_days: int = Field(default=30, ge=1, le=3650)
    remote_keep_last: int = Field(default=7, ge=2, le=1000)


class BackupPolicy(BackupSchedule):
    destination: DestinationConfig | None = None
    encrypted_credentials: str = ""
    installation_id: UUID | None = None
    revision: int = 0
    verified_revision: int | None = None

    @property
    def verified(self) -> bool:
        return bool(self.destination and self.verified_revision == self.revision)

    def credentials(self) -> DestinationSecret:
        return DestinationSecret.model_validate_json(decrypt_secret(self.encrypted_credentials))

    def public(self) -> dict[str, Any]:
        return {
            **self.model_dump(exclude={"encrypted_credentials", "installation_id"}),
            "has_credentials": bool(self.encrypted_credentials),
            "destination_verified": self.verified,
            "plain_ftp_allowed": get_settings().platform_backup_allow_plain_ftp,
            "timezone": TEHRAN.key,
        }


def not_ready(message: str | None = None) -> ApiError:
    return ApiError(
        "platform_backup_not_ready", message or BACKUP_ERRORS["platform_backup_not_ready"]
    )


async def serialize(session: AsyncSession) -> None:
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtext('platform-backup-policy'))"))


async def setting(session: AsyncSession, key: str) -> PlatformSetting | None:
    return await session.get(PlatformSetting, key, populate_existing=True)


async def policy(session: AsyncSession) -> BackupPolicy:
    row = await setting(session, POLICY_KEY)
    return BackupPolicy.model_validate_json(row.value) if row else BackupPolicy()


async def save_setting(session: AsyncSession, key: str, value: str) -> None:
    statement = insert(PlatformSetting).values(key=key, value=value, updated_at=datetime.now(UTC))
    await session.execute(
        statement.on_conflict_do_update(
            index_elements=[PlatformSetting.key],
            set_={"value": statement.excluded.value, "updated_at": statement.excluded.updated_at},
        )
    )


async def update_policy(
    session: AsyncSession,
    schedule: BackupSchedule,
    destination: DestinationConfig | None,
    credentials: DestinationSecret | None,
) -> BackupPolicy:
    await serialize(session)
    current = await policy(session)
    changed = current.destination != destination or credentials is not None
    if changed:
        running = await session.scalar(
            select(PlatformBackupRun.id)
            .where(
                PlatformBackupRun.status.in_(ACTIVE),
                PlatformBackupRun.kind.in_(("backup", "probe")),
            )
            .limit(1)
        )
        if running:
            raise not_ready("پس از پایان اجرای جاری، مقصد را تغییر دهید.")
    if (
        destination
        and destination.protocol == "ftp"
        and not (
            get_settings().platform_backup_allow_plain_ftp
            and get_settings().platform_backup_private_networks
        )
    ):
        raise ApiError("platform_backup_destination", "FTP عادی به مجوز و شبکهٔ خصوصی نیاز دارد.")
    encrypted = current.encrypted_credentials if destination == current.destination else ""
    if credentials is not None and destination is not None:
        if destination.protocol == "sftp":
            if bool(credentials.private_key) == bool(credentials.password):
                raise ApiError(
                    "platform_backup_destination", "برای SFTP رمز یا کلید خصوصی وارد کنید."
                )
            if credentials.passphrase and not credentials.private_key:
                raise ApiError(
                    "platform_backup_destination", "عبارت عبور فقط با کلید خصوصی مجاز است."
                )
        elif not credentials.password or credentials.private_key or credentials.passphrase:
            raise ApiError("platform_backup_destination", "برای مقصد FTP رمز حساب را وارد کنید.")
        encrypted = encrypt_secret(credentials.model_dump_json())
    if destination is not None and not encrypted:
        raise ApiError("platform_backup_destination", "اعتبارنامهٔ مقصد را وارد کنید.")
    updated = BackupPolicy(
        **schedule.model_dump(),
        destination=destination,
        encrypted_credentials=encrypted,
        installation_id=current.installation_id or uuid4(),
        revision=current.revision + int(changed),
        verified_revision=None if changed else current.verified_revision,
    )
    if updated.enabled and not updated.verified:
        # Saving new credentials is a separate step from arming the maintenance schedule.
        updated.enabled = False
    await save_setting(session, POLICY_KEY, updated.model_dump_json())
    return updated


def scheduled_slot(now: datetime, current: BackupSchedule) -> datetime | None:
    local = now.astimezone(TEHRAN)
    due = datetime.combine(local.date(), time(current.hour, current.minute), TEHRAN)
    if due <= local < due + timedelta(minutes=30):
        return due.astimezone(UTC)
    return None


def add_run(
    session: AsyncSession,
    kind: str,
    current: BackupPolicy,
    *,
    request_id: str | None = None,
    scheduled_at: datetime | None = None,
    source_id: UUID | None = None,
) -> PlatformBackupRun:
    row = PlatformBackupRun(
        id=uuid4(),
        kind=kind,
        status="queued",
        policy_revision=current.revision,
        scheduled_at=scheduled_at,
        source_id=source_id,
        request_id=request_id,
        details={"pause_minutes": current.pause_minutes},
    )
    session.add(row)
    return row


def run_out(row: PlatformBackupRun) -> dict[str, Any]:
    permitted = {
        "pause_minutes",
        "size_bytes",
        "sha256",
        "parts",
        "tenant_databases",
        "components",
        "duration_seconds",
        "captured_at",
        "retired_at",
        "local_pruned",
        "recovered_at",
        "remote_index",
    }
    return {
        "id": str(row.id),
        "kind": row.kind,
        "status": row.status,
        "error_code": row.error_code,
        "action": BACKUP_ERRORS.get(row.error_code or ""),
        "details": {key: value for key, value in row.details.items() if key in permitted},
        "source_id": str(row.source_id) if row.source_id else None,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "completed_at": row.completed_at,
        "scheduled_at": row.scheduled_at,
    }


def finish(row: PlatformBackupRun, status: str, error: str | None = None) -> None:
    row.status = status
    row.error_code = error
    row.updated_at = datetime.now(UTC)
    row.completed_at = row.updated_at if status in {"succeeded", "failed"} else None


def address_approved(value: str, plain: bool) -> bool:
    address = ipaddress.ip_address(value)
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    if (
        address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_unspecified
    ):
        return False
    if not plain and address.is_global and not address.is_reserved:
        return True
    settings = get_settings()
    if plain and (not settings.platform_backup_allow_plain_ftp or address.is_global):
        return False
    return any(
        address in ipaddress.ip_network(network)
        for network in (settings.platform_backup_private_networks)
    )
