from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from starlette.requests import Request
from starlette.responses import Response

from app.errors import ApiError
from app.routers import calls
from app.services.storage import MemoryStorage


def scope_of(session):
    """Replace the short-lived session scope the endpoint uses for metadata reads."""

    @asynccontextmanager
    async def scope(_tenant_id):
        yield session

    return scope


def request(range_header: str | None = None) -> Request:
    headers = [(b"range", range_header.encode())] if range_header else []
    return Request({"type": "http", "method": "GET", "path": "/", "headers": headers})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "range_header,status,expected",
    [
        (None, 200, b"RIFFsample"),
        ("bytes=2-5", 206, b"FFsa"),
        ("bytes=-3", 206, b"ple"),
        ("bytes=100-", 416, b""),
    ],
)
async def test_call_audio_streams_ranges(monkeypatch, range_header, status, expected):
    call_id, tenant_id, audio_id = uuid4(), uuid4(), uuid4()
    audio = SimpleNamespace(
        id=audio_id, tenant_id=tenant_id, object_key="tenant/call.wav", deleted_at=None, bytes=10
    )
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: audio))
    )
    storage = MemoryStorage()
    await storage.put(audio.object_key, b"RIFFsample")
    monkeypatch.setattr(
        calls, "_load_call", AsyncMock(return_value=SimpleNamespace(audio_id=audio_id))
    )
    monkeypatch.setattr(calls, "get_storage", lambda: storage)
    monkeypatch.setattr(calls, "session_scope", scope_of(session))
    result = await calls.get_call_audio_content(
        call_id, request(range_header), SimpleNamespace(tenant_id=tenant_id)
    )
    assert result.status_code == status
    body = (
        b"".join([chunk async for chunk in result.body_iterator]) if status != 416 else result.body
    )
    assert body == expected
    assert result.headers["accept-ranges"] == "bytes"
    if status == 206:
        assert result.headers["content-range"].endswith("/10")
    if status == 416:
        assert result.headers["content-range"] == "bytes */10"


@pytest.mark.asyncio
@pytest.mark.parametrize("deleted", [False, True])
async def test_call_audio_content_rejects_missing_or_deleted_file(monkeypatch, deleted):
    call_id, tenant_id, audio_id = uuid4(), uuid4(), uuid4()
    audio = SimpleNamespace(
        object_key="tenant/missing.wav", deleted_at=object() if deleted else None
    )
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: audio))
    )
    monkeypatch.setattr(
        calls, "_load_call", AsyncMock(return_value=SimpleNamespace(audio_id=audio_id))
    )
    monkeypatch.setattr(calls, "get_storage", MemoryStorage)
    monkeypatch.setattr(calls, "session_scope", scope_of(session))
    with pytest.raises(ApiError) as exc_info:
        await calls.get_call_audio_content(call_id, request(), SimpleNamespace(tenant_id=tenant_id))
    assert exc_info.value.code == "not_found"


@pytest.mark.asyncio
@pytest.mark.parametrize("file_exists", [False, True])
async def test_call_audio_session_requires_the_recording_in_storage(monkeypatch, file_exists):
    call_id, tenant_id = uuid4(), uuid4()
    audio = SimpleNamespace(object_key="tenant/call.wav")
    storage = MemoryStorage()
    if file_exists:
        await storage.put(audio.object_key, b"RIFFsample")
    monkeypatch.setattr(calls, "_available_audio", AsyncMock(return_value=audio))
    monkeypatch.setattr(calls, "get_storage", lambda: storage)
    session_request = Request(
        {
            "type": "http",
            "method": "POST",
            "scheme": "https",
            "path": "/",
            "headers": [(b"authorization", b"Bearer test-token")],
        }
    )
    response = Response()
    principal = SimpleNamespace(tenant_id=tenant_id)

    if file_exists:
        await calls.create_call_audio_session(call_id, session_request, response, principal, None)
        assert f"Path=/v1/calls/{call_id}/audio/content" in response.headers["set-cookie"]
    else:
        with pytest.raises(ApiError) as exc_info:
            await calls.create_call_audio_session(
                call_id, session_request, response, principal, None
            )
        assert exc_info.value.code == "not_found"
        assert "set-cookie" not in response.headers
