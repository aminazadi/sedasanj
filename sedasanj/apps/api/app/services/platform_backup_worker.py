from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from prometheus_client import Counter, Gauge
from scripts.platform_backup_artifact import prefix, read_index
from sqlalchemy import func, select, text, update

from app.config import get_settings
from app.db import control_session_scope, dispose_engine, get_sessionmaker
from app.logging import configure_logging, log_context
from app.metrics import start_metrics_server
from app.models import PlatformBackupRun
from app.services import platform_backup as backup
from app.services.platform_backup_transfer import connect, digest, publish

logger = logging.getLogger(__name__)
last_error = Gauge(
    "cbi_platform_backup_last_error_timestamp", "Last platform backup failure", ["code"]
)
active_capture = Gauge("cbi_platform_backup_capturing", "The host is capturing or sealing a backup")
failures = Counter("cbi_platform_backup_failures_total", "Platform backup failures", ["code"])
host_heartbeat = Gauge("cbi_platform_backup_host_timestamp", "Last capture runner contact")
remote_timestamp = Gauge("cbi_platform_backup_remote_timestamp", "Last verified remote archive")
drill_timestamp = Gauge("cbi_platform_backup_drill_timestamp", "Last successful restore drill")
enabled = Gauge("cbi_platform_backup_enabled", "Scheduled platform backups enabled")


def spool() -> Path:
    return Path(get_settings().platform_backup_spool)


async def claim_capture() -> str:
    now = datetime.now(UTC)
    async with control_session_scope() as session:
        await backup.serialize(session)
        await backup.save_setting(session, backup.HOST_KEY, "ready")
        current = await backup.policy(session)
        await session.execute(
            update(PlatformBackupRun)
            .where(
                PlatformBackupRun.kind == "backup",
                PlatformBackupRun.status == "capturing",
                PlatformBackupRun.updated_at < now - timedelta(hours=12),
            )
            .values(
                status="failed",
                error_code="platform_backup_capture_failed",
                completed_at=now,
                updated_at=now,
            )
        )
        if not current.verified or current.installation_id is None:
            return ""
        active = await session.scalar(
            select(PlatformBackupRun.id)
            .where(
                PlatformBackupRun.kind == "backup",
                PlatformBackupRun.status.in_(("capturing", "local_verified", "transferring")),
            )
            .limit(1)
        )
        if active is not None:
            return ""
        row = await session.scalar(
            select(PlatformBackupRun)
            .where(
                PlatformBackupRun.kind == "backup",
                PlatformBackupRun.status == "queued",
                PlatformBackupRun.policy_revision == current.revision,
            )
            .order_by(PlatformBackupRun.created_at)
            .limit(1)
            .with_for_update()
        )
        if row is None:
            due = backup.scheduled_slot(now, current)
            if not current.enabled or due is None:
                return ""
            existing = await session.scalar(
                select(PlatformBackupRun.id).where(
                    PlatformBackupRun.scheduled_at == due,
                )
            )
            if existing is not None:
                return ""
            row = backup.add_run(session, "backup", current, scheduled_at=due)
        backup.finish(row, "capturing")
        return f"{row.id} {current.installation_id} {row.details['pause_minutes']}"


async def mark_capture(run_id: UUID, success: bool) -> None:
    async with control_session_scope() as session:
        row = await session.get(PlatformBackupRun, run_id, with_for_update=True)
        if row is None or row.kind != "backup" or row.status != "capturing":
            return
        current = await backup.policy(session)
        if success and current.installation_id is not None:
            name = prefix(current.installation_id, row.id)
            path = spool() / row.id.hex / "artifact" / f"{name}.json"
            index = read_index(path, verify=False)
            metadata = json.loads((path.parent / "inventory.json").read_bytes())
            row.details = {
                **row.details,
                "sha256": index["sha256"],
                "size_bytes": index["size_bytes"],
                "parts": len(index["parts"]),
                "captured_at": index["captured_at"],
                "remote_index": path.name,
                "tenant_databases": metadata["tenant_databases"],
                "components": metadata["components"],
            }
            backup.finish(row, "local_verified")
        else:
            backup.finish(row, "failed", "platform_backup_capture_failed")


def probe(current: backup.BackupPolicy) -> None:
    with tempfile.TemporaryDirectory(prefix=".probe-") as directory:
        root = Path(directory)
        name = f"sedasanj-test-{uuid4().hex}"
        sample = root / "probe"
        sample.write_bytes(os.urandom(256))
        with connect(current) as remote:
            publish(remote, sample, name, root)
            remote.delete(name)


def transfer(current: backup.BackupPolicy, run: UUID) -> None:
    assert current.installation_id is not None
    marker = spool() / run.hex / "artifact" / f"{prefix(current.installation_id, run)}.json"
    index = read_index(marker, verify=False)
    for part in index["parts"]:
        path = marker.parent / part["name"]
        if (
            path.is_symlink()
            or path.stat().st_size != part["bytes"]
            or digest(path) != part["sha256"]
        ):
            raise ValueError("local backup part failed verification")
    with tempfile.TemporaryDirectory(prefix=".readback-") as temporary:
        scratch = Path(temporary)
        with connect(current) as remote:
            for part in index["parts"]:
                publish(remote, marker.parent / part["name"], part["name"], scratch)
            publish(remote, marker, marker.name, scratch)


async def run_once() -> bool:
    # The lock is tied to this dedicated SQL transaction, separate from status writes.
    async with get_sessionmaker()() as lock, lock.begin():
        acquired = await lock.scalar(
            text("SELECT pg_try_advisory_xact_lock(hashtext('platform-backup-transfer'))")
        )
        if not acquired:
            return False
        async with control_session_scope() as session:
            await backup.serialize(session)
            current = await backup.policy(session)
            row = await session.scalar(
                select(PlatformBackupRun)
                .where(
                    (
                        (PlatformBackupRun.kind == "probe")
                        & PlatformBackupRun.status.in_(("queued", "transferring"))
                    )
                    | (
                        (PlatformBackupRun.kind == "backup")
                        & PlatformBackupRun.status.in_(("local_verified", "transferring"))
                    ),
                )
                .order_by(PlatformBackupRun.created_at)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if row is None:
                return False
            run_id, kind, request_id = row.id, row.kind, row.request_id
            if row.policy_revision != current.revision or (
                kind == "backup" and not current.verified
            ):
                backup.finish(row, "failed", "platform_backup_not_ready")
                return True
            backup.finish(row, "transferring")
        if request_id:
            log_context(request_id=request_id)
        code = None
        try:
            if kind == "probe":
                await asyncio.to_thread(probe, current)
            else:
                await asyncio.to_thread(transfer, current, run_id)
        except Exception as exc:
            code = (
                "platform_backup_destination"
                if kind == "probe"
                else "platform_backup_transfer_failed"
            )
            failures.labels(code=code).inc()
            logger.warning(
                "Platform backup failed code=%s run=%s reason=%s", code, run_id, type(exc).__name__
            )
        async with control_session_scope() as session:
            await backup.serialize(session)
            row = await session.get(PlatformBackupRun, run_id, with_for_update=True)
            if row is not None:
                backup.finish(row, "failed" if code else "succeeded", code)
                if kind == "probe" and code is None:
                    current = await backup.policy(session)
                    if current.revision == row.policy_revision:
                        current.verified_revision = current.revision
                        await backup.save_setting(
                            session, backup.POLICY_KEY, current.model_dump_json()
                        )
        return True


def remove_remote(current: backup.BackupPolicy, run_id: UUID, count: int) -> None:
    if current.installation_id is None or not 1 <= count <= 4096:
        raise ValueError("invalid retained backup")
    name = prefix(current.installation_id, run_id)
    with connect(current) as remote:
        remote.delete(f"{name}.json", missing_ok=True)
        for part in range(1, count + 1):
            remote.delete(f"{name}-{part:04d}.part", missing_ok=True)


async def maintain() -> None:
    now = datetime.now(UTC)
    async with control_session_scope() as session:
        current = await backup.policy(session)
        host = await backup.setting(session, backup.HOST_KEY)
        host_heartbeat.set(host.updated_at.timestamp() if host else 0)
        enabled.set(int(current.enabled))
        for code, occurred_at in (
            (
                await session.execute(
                    select(PlatformBackupRun.error_code, func.max(PlatformBackupRun.updated_at))
                    .where(
                        PlatformBackupRun.error_code.is_not(None),
                        PlatformBackupRun.status == "failed",
                    )
                    .group_by(PlatformBackupRun.error_code)
                )
            )
            .tuples()
            .all()
        ):
            last_error.labels(code=code or "unknown").set(occurred_at.timestamp())
        active_capture.set(
            int(
                bool(
                    await session.scalar(
                        select(PlatformBackupRun.id)
                        .where(
                            PlatformBackupRun.kind == "backup",
                            PlatformBackupRun.status == "capturing",
                        )
                        .limit(1)
                    )
                )
            )
        )
        drilled = await session.scalar(
            select(func.max(PlatformBackupRun.completed_at)).where(
                PlatformBackupRun.kind == "drill",
                PlatformBackupRun.status == "succeeded",
            )
        )
        drill_timestamp.set(drilled.timestamp() if drilled else 0)
        rows = (
            await session.scalars(
                select(PlatformBackupRun)
                .where(
                    PlatformBackupRun.kind == "backup",
                    PlatformBackupRun.status == "succeeded",
                )
                .order_by(PlatformBackupRun.created_at.desc())
            )
        ).all()
        remote = [
            row
            for row in rows
            if row.policy_revision == current.revision and not row.details.get("retired_at")
        ]
        latest = remote[0].details.get("captured_at") if remote else None
        remote_timestamp.set(datetime.fromisoformat(latest).timestamp() if latest else 0)
        for row in remote[current.remote_keep_last :]:
            if row.created_at < now - timedelta(days=current.remote_retention_days):
                await asyncio.to_thread(remove_remote, current, row.id, int(row.details["parts"]))
                row.details = {**row.details, "retired_at": now.isoformat()}
                break


async def prune_plan() -> str:
    async with control_session_scope() as session:
        current = await backup.policy(session)
        rows = (
            await session.scalars(
                select(PlatformBackupRun)
                .where(
                    PlatformBackupRun.kind == "backup",
                    PlatformBackupRun.status == "succeeded",
                    ~PlatformBackupRun.details.has_key("local_pruned"),
                )
                .order_by(PlatformBackupRun.created_at.desc())
            )
        ).all()
        cutoff = datetime.now(UTC) - timedelta(days=current.local_retention_days)
        return "\n".join(
            str(row.id) for row in rows[current.local_keep_last :] if row.created_at < cutoff
        )


async def local_pruned(run_id: UUID) -> None:
    async with control_session_scope() as session:
        row = await session.get(PlatformBackupRun, run_id, with_for_update=True)
        if row and row.kind == "backup" and row.status == "succeeded":
            row.details = {**row.details, "local_pruned": True}


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command", choices=["worker", "claim", "record", "fail", "prune-plan", "pruned"]
    )
    parser.add_argument("run", nargs="?", type=UUID)
    args = parser.parse_args()
    settings = get_settings()
    try:
        if args.command == "claim":
            print(await claim_capture())
        elif args.command == "prune-plan":
            print(await prune_plan())
        elif args.command != "worker":
            if args.run is None:
                parser.error("supply the backup run ID")
            if args.command == "pruned":
                await local_pruned(args.run)
            else:
                await mark_capture(args.run, args.command == "record")
        else:
            configure_logging("platform-backup-worker", settings.log_level)
            start_metrics_server(settings)
            next_maintenance = 0.0
            loop = asyncio.get_running_loop()
            while True:
                try:
                    await run_once()
                    if loop.time() >= next_maintenance:
                        next_maintenance = loop.time() + 60
                        await maintain()
                except Exception as exc:
                    logger.error(
                        "Platform backup worker failed code=platform_backup_transfer_failed "
                        "reason=%s",
                        type(exc).__name__,
                    )
                    failures.labels(code="platform_backup_transfer_failed").inc()
                await asyncio.sleep(10)
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
