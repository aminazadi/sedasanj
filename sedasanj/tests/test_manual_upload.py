from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.errors import ApiError
from app.services.ingest import resolve_uniqueid, resolve_window


def test_resolve_uniqueid_keeps_an_explicit_value() -> None:
    assert resolve_uniqueid("  local-1  ") == "local-1"


def test_resolve_uniqueid_mints_a_manual_id_when_blank() -> None:
    value = resolve_uniqueid("  ")
    assert value.startswith("manual-")
    assert len(value) > 8


def test_resolve_window_defaults_to_now_minus_duration() -> None:
    before = datetime.now(UTC)
    started, ended = resolve_window(None, None, 135_000)
    after = datetime.now(UTC)
    assert ended - started == timedelta(milliseconds=135_000)
    assert before - timedelta(seconds=1) <= ended <= after + timedelta(seconds=1)


def test_resolve_window_fills_the_missing_end() -> None:
    started = datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
    start, end = resolve_window(started, None, 2_000)
    assert start == started
    assert end == started + timedelta(milliseconds=2_000)


def test_resolve_window_rejects_an_inverted_range() -> None:
    started = datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
    ended = started - timedelta(seconds=1)
    with pytest.raises(ApiError, match="ended_at"):
        resolve_window(started, ended, 1_000)


async def test_manual_upload_spools_to_disk_without_reading_everything_into_memory() -> None:
    from io import BytesIO

    from fastapi import UploadFile

    from app.routers.calls import _spool_upload

    body = b"RIFF" + b"\x00" * 4096
    path = await _spool_upload(UploadFile(filename="call.wav", file=BytesIO(body)), 1024 * 1024)
    try:
        assert path.read_bytes() == body
    finally:
        path.unlink(missing_ok=True)


async def test_manual_upload_rejects_an_oversized_file_while_copying() -> None:
    from io import BytesIO

    from fastapi import UploadFile

    from app.routers.calls import _spool_upload

    with pytest.raises(ApiError) as caught:
        await _spool_upload(UploadFile(filename="call.wav", file=BytesIO(b"\x00" * 2048)), 1024)
    assert caught.value.code == "unsupported_audio"
