"""The app's pre-upload diarization route: spool the WAV and hand it to aiservice."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from starlette.datastructures import UploadFile

from app.errors import ApiError
from app.routers import jalase_negar_app, meetings
from app.services import diarization_proxy


def _upload(body: bytes) -> UploadFile:
    return UploadFile(file=BytesIO(body), filename="meeting.wav", size=len(body))


@asynccontextmanager
async def _fake_scope(*_args: Any, **_kwargs: Any) -> AsyncIterator[None]:
    yield None


async def test_audio_route_spools_upload_and_forwards_canonical_name(monkeypatch):
    meeting_id = uuid4()
    tenant_id, user_id = uuid4(), uuid4()
    seen: dict[str, object] = {}

    async def fake_post(**kwargs: object) -> dict[str, object]:
        seen.update(kwargs)
        seen["body"] = Path(str(kwargs["path"])).read_bytes()
        return {"task_id": "task-1", "status": "queued"}

    monkeypatch.setattr(jalase_negar_app, "_personal", AsyncMock(return_value=(tenant_id, user_id)))
    monkeypatch.setattr(jalase_negar_app, "_owned_meeting", AsyncMock(return_value=None))
    monkeypatch.setattr(jalase_negar_app, "session_scope", _fake_scope)
    monkeypatch.setattr(diarization_proxy, "post_audio", fake_post)

    payload = await jalase_negar_app.diarize_my_meeting_audio(
        meeting_id=meeting_id,
        principal=SimpleNamespace(tenant_id=tenant_id, user_id=user_id),
        file=_upload(b"RIFFdata"),
        num_speakers=3,
    )

    assert payload == {"task_id": "task-1", "status": "queued"}
    assert seen["body"] == b"RIFFdata"
    assert seen["filename"] == f"jalase-{meeting_id}.wav"
    assert seen["num_speakers"] == 3
    assert seen["status_prefix"] == f"/v1/jalase-negar/meetings/{meeting_id}/diarize"


async def test_audio_route_removes_the_temp_file_on_failure(monkeypatch):
    meeting_id = uuid4()
    removed: list[Path] = []

    async def failing_post(**kwargs: object) -> dict[str, object]:
        removed.append(Path(str(kwargs["path"])))
        raise RuntimeError("aiservice down")

    monkeypatch.setattr(jalase_negar_app, "_personal", AsyncMock(return_value=(uuid4(), uuid4())))
    monkeypatch.setattr(jalase_negar_app, "_owned_meeting", AsyncMock(return_value=None))
    monkeypatch.setattr(jalase_negar_app, "session_scope", _fake_scope)
    monkeypatch.setattr(diarization_proxy, "post_audio", failing_post)

    try:
        await jalase_negar_app.diarize_my_meeting_audio(
            meeting_id=meeting_id,
            principal=SimpleNamespace(tenant_id=uuid4(), user_id=uuid4()),
            file=_upload(b"RIFFdata"),
            num_speakers=None,
        )
    except RuntimeError:
        pass
    else:  # pragma: no cover - the stub always raises
        raise AssertionError("expected the aiservice failure to propagate")

    assert removed and not removed[0].exists()


async def test_org_audio_route_uses_the_org_status_prefix(monkeypatch):
    meeting_id = uuid4()
    seen: dict[str, object] = {}

    async def fake_post(**kwargs: object) -> dict[str, object]:
        seen.update(kwargs)
        seen["body"] = Path(str(kwargs["path"])).read_bytes()
        return {"task_id": "task-org"}

    monkeypatch.setattr(meetings, "_visible_meeting", AsyncMock(return_value=None))
    monkeypatch.setattr(meetings, "session_scope", _fake_scope)
    monkeypatch.setattr(diarization_proxy, "post_audio", fake_post)

    payload = await meetings.diarize_org_meeting_audio(
        meeting_id=meeting_id,
        principal=SimpleNamespace(tenant_id=uuid4(), user_id=uuid4()),
        file=_upload(b"RIFForg"),
        num_speakers=2,
    )

    assert payload == {"task_id": "task-org"}
    assert seen["body"] == b"RIFForg"
    assert seen["filename"] == f"jalase-{meeting_id}.wav"
    assert seen["num_speakers"] == 2
    assert seen["status_prefix"] == f"/v1/meetings/{meeting_id}/diarize"


async def test_task_payload_merges_segments_and_checks_the_filename(monkeypatch):
    meeting_id = uuid4()

    async def fake_json(url: str, key: str) -> tuple[int, dict[str, object]]:
        if url.endswith("/result"):
            return 200, {"segments": [{"start_ms": 0, "end_ms": 900, "speaker_id": 1}]}
        return 200, {"status": "succeeded", "filename": f"jalase-{meeting_id}.wav"}

    monkeypatch.setattr(diarization_proxy, "credentials", lambda: ("http://aiservice", "secret"))
    monkeypatch.setattr(diarization_proxy, "_json", fake_json)

    payload = await diarization_proxy.task_payload(
        meeting_id=meeting_id,
        task_id="task-1",
        status_prefix=f"/v1/meetings/{meeting_id}/diarize",
    )
    assert payload["segments"] == [{"start_ms": 0, "end_ms": 900, "speaker_id": 1}]
    assert payload["status_url"] == f"/v1/meetings/{meeting_id}/diarize/task-1"


async def test_task_payload_rejects_a_task_of_another_meeting(monkeypatch):
    meeting_id = uuid4()

    async def fake_json(url: str, key: str) -> tuple[int, dict[str, object]]:
        return 200, {"status": "queued", "filename": "jalase-someone-else.wav"}

    monkeypatch.setattr(diarization_proxy, "credentials", lambda: ("http://aiservice", "secret"))
    monkeypatch.setattr(diarization_proxy, "_json", fake_json)

    with pytest.raises(ApiError) as raised:
        await diarization_proxy.task_payload(
            meeting_id=meeting_id,
            task_id="task-1",
            status_prefix=f"/v1/meetings/{meeting_id}/diarize",
        )
    assert raised.value.code == "meeting_diarization_failed"
