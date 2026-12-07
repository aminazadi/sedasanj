from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError
from scripts.platform_backup_inventory import verify_objects

from app.config import get_settings
from app.services.platform_backup import (
    BackupPolicy,
    BackupSchedule,
    DestinationConfig,
    address_approved,
    scheduled_slot,
)
from app.services.platform_backup_transfer import TransferError, publish


def test_default_schedule_uses_tehran_and_limits_catch_up() -> None:
    matching = datetime(2026, 12, 6, 23, 45, tzinfo=UTC)
    assert scheduled_slot(matching, BackupSchedule()) == matching.replace(minute=30)
    assert scheduled_slot(datetime(2026, 12, 7, 0, 0, tzinfo=UTC), BackupSchedule()) is None


def test_destination_credentials_never_appear_in_output() -> None:
    value = BackupPolicy(encrypted_credentials="sensitive", installation_id=uuid4()).public()
    assert value["has_credentials"]
    assert "encrypted_credentials" not in value
    assert "installation_id" not in value


def test_ssh_requires_a_valid_key_fingerprint() -> None:
    fields = {
        "host": "backup.example.org",
        "port": 22,
        "directory": "/snapshots",
        "username": "backup",
    }
    with pytest.raises(ValidationError):
        DestinationConfig(protocol="sftp", **fields)
    with pytest.raises(ValidationError):
        DestinationConfig.model_validate(
            {**fields, "protocol": "ftps", "directory": "/other/../snapshots"}
        )
    fingerprint = "A" * 43
    destination = DestinationConfig.model_validate(
        {**fields, "protocol": "sftp", "host_fingerprint": "SHA256:" + fingerprint}
    )
    assert destination.host_fingerprint == fingerprint + "="


def test_plain_ftp_requires_narrow_network_approval(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLATFORM_BACKUP_ALLOW_PLAIN_FTP", "true")
    monkeypatch.setenv("PLATFORM_BACKUP_PRIVATE_NETWORKS", '["10.1.2.0/24"]')
    get_settings.cache_clear()
    try:
        assert address_approved("10.1.2.9", plain=True)
        assert not address_approved("10.1.3.9", plain=True)
        assert not address_approved("8.8.8.8", plain=True)
        assert not address_approved("::1", plain=False)
        assert not address_approved("169.254.169.254", plain=False)
        assert address_approved("8.8.8.8", plain=False)
    finally:
        get_settings.cache_clear()


class FakeRemote:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.corrupt = False
        self.uploads = 0

    def upload(self, path: Path, name: str) -> None:
        self.uploads += 1
        self.files[name] = b"corrupt" if self.corrupt else path.read_bytes()

    def download(self, name: str, target: Path, limit: int) -> None:
        if name not in self.files:
            raise FileNotFoundError(name)
        target.write_bytes(self.files[name])

    def rename(self, source: str, target: str) -> None:
        self.files[target] = self.files.pop(source)

    def delete(self, name: str, *, missing_ok: bool = False) -> None:
        if missing_ok:
            self.files.pop(name, None)
        else:
            del self.files[name]


def test_transfer_verifies_before_rename_and_can_retry(tmp_path: Path) -> None:
    remote = FakeRemote()
    payload = tmp_path / "payload"
    payload.write_bytes(b"payload")
    remote.corrupt = True
    with pytest.raises(TransferError):
        publish(remote, payload, "artifact", tmp_path)
    assert not remote.files
    remote.corrupt = False
    publish(remote, payload, "artifact", tmp_path)
    publish(remote, payload, "artifact", tmp_path)
    assert remote.files == {"artifact": b"payload"}
    assert remote.uploads == 2


def test_inventory_rejects_missing_live_object(tmp_path: Path) -> None:
    (tmp_path / "minio-inventory.jsonl").write_text(
        '{"status":"success","type":"file","key":"audio/found"}\n'
    )
    refs = tmp_path / "object-references"
    refs.write_text("audio/absent\n")
    with pytest.raises(ValueError, match="missing from MinIO"):
        verify_objects(tmp_path)
    refs.write_text("audio/found\n")
    verify_objects(tmp_path)


def test_deployment_budget_counts_replicated_workers() -> None:
    from scripts.deployment_database_budget import demand

    connection_policy = {
        "DATABASE_URL": "unused",
        "CONTROL_DATABASE_POOL_SIZE": "3",
        "CONTROL_DATABASE_POOL_OVERFLOW": "1",
        "TENANT_DATABASE_POOL_SIZE": "2",
    }
    config = {
        "services": {
            "postgres": {"command": ["postgres", "-c", "max_connections=60"]},
            "api": {"environment": connection_policy},
            "worker-asr": {"environment": connection_policy, "deploy": {"replicas": 4}},
        }
    }
    assert demand(config) == (30, 60)
