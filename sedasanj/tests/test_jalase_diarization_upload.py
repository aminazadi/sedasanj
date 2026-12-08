"""The app's pre-upload diarization routes and the provider they send the audio to.

Diarization used to read its credentials from the process environment only, so the operator's
choice in admin Settings never applied. Every entry point now takes the runtime resolved for
the ``diarization`` capability, and ``post_audio``/``task_payload`` branch on its provider.
"""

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

from app.config import Settings
from app.errors import ApiError
from app.routers import jalase_negar_app, meetings
from app.services import ai_gateways, diarization_proxy


def _upload(body: bytes) -> UploadFile:
    return UploadFile(file=BytesIO(body), filename="meeting.wav", size=len(body))


def _runtime(**updates: object) -> Settings:
    values: dict[str, object] = {
        "voicesanj_base_url": "http://aiservice",
        "voicesanj_api_key": "secret",
        "diarization_provider": "aiservice",
        "diarization_model": "sherpa-diarization-2speaker",
        "ninerouter_base_url": "http://ninerouter",
        "ninerouter_api_key": "nine-key",
        "ninerouter_diarization_model": "openai/whisper-diarization",
        "bifrost_base_url": "http://bifrost",
        "bifrost_api_key": "bifrost-key",
        "bifrost_diarization_model": "openai/diarize",
    }
    values.update(updates)
    return Settings(environment="development").model_copy(update=values)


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
    monkeypatch.setattr(diarization_proxy, "resolve_runtime", AsyncMock(return_value=_runtime()))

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
    # The route hands the proxy the runtime, so the admin's provider choice is honoured.
    assert seen["runtime"].diarization_provider == "aiservice"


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
    monkeypatch.setattr(diarization_proxy, "resolve_runtime", AsyncMock(return_value=_runtime()))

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
    monkeypatch.setattr(diarization_proxy, "resolve_runtime", AsyncMock(return_value=_runtime()))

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

    monkeypatch.setattr(diarization_proxy, "_json", fake_json)

    payload = await diarization_proxy.task_payload(
        meeting_id=meeting_id,
        task_id="task-1",
        status_prefix=f"/v1/meetings/{meeting_id}/diarize",
        runtime=_runtime(),
    )
    assert payload["segments"] == [{"start_ms": 0, "end_ms": 900, "speaker_id": 1}]
    assert payload["status_url"] == f"/v1/meetings/{meeting_id}/diarize/task-1"


async def test_missing_result_returns_a_retryable_diarization_error(monkeypatch):
    meeting_id = uuid4()

    async def fake_json(url: str, key: str) -> tuple[int, dict[str, object]]:
        if url.endswith("/result"):
            return 503, {}
        return 200, {"status": "succeeded", "filename": f"jalase-{meeting_id}.wav"}

    monkeypatch.setattr(diarization_proxy, "_json", fake_json)

    with pytest.raises(ApiError) as raised:
        await diarization_proxy.task_payload(
            meeting_id=meeting_id,
            task_id="task-1",
            status_prefix=f"/v1/meetings/{meeting_id}/diarize",
            runtime=_runtime(),
        )
    assert raised.value.code == "meeting_diarization_failed"
    assert raised.value.retryable is True


async def test_task_payload_rejects_a_task_of_another_meeting(monkeypatch):
    meeting_id = uuid4()

    async def fake_json(url: str, key: str) -> tuple[int, dict[str, object]]:
        return 200, {"status": "queued", "filename": "jalase-someone-else.wav"}

    monkeypatch.setattr(diarization_proxy, "_json", fake_json)

    with pytest.raises(ApiError) as raised:
        await diarization_proxy.task_payload(
            meeting_id=meeting_id,
            task_id="task-1",
            status_prefix=f"/v1/meetings/{meeting_id}/diarize",
            runtime=_runtime(),
        )
    assert raised.value.code == "meeting_diarization_failed"


async def test_post_audio_sends_the_admin_model_to_aiservice(monkeypatch):
    """The picker's model used to be dropped: aiservice always took its own default."""
    posted: dict[str, object] = {}

    class _Response:
        status_code = 202

        @staticmethod
        def json() -> dict[str, object]:
            return {"task_id": "task-1", "status": "queued"}

    class _Client:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

        async def __aenter__(self) -> _Client:
            return self

        async def __aexit__(self, *_exc: object) -> None:
            pass

        async def post(self, url: str, **kwargs: object) -> _Response:
            posted["url"] = url
            posted["data"] = kwargs.get("data")
            return _Response()

    import tempfile

    monkeypatch.setattr(diarization_proxy.httpx, "AsyncClient", _Client)
    with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
        path = Path(handle.name)
        path.write_bytes(b"RIFF")
        await diarization_proxy.post_audio(
            meeting_id=uuid4(),
            path=path,
            filename="m.wav",
            num_speakers=2,
            status_prefix="/v1/meetings/x/diarize",
            runtime=_runtime(diarization_model="sherpa-diarization-2speaker"),
        )

    assert posted["url"] == "http://aiservice/v1/audio/diarize"
    assert posted["data"] == {"model": "sherpa-diarization-2speaker", "num_speakers": "2"}


async def test_post_audio_routes_to_the_selected_gateway(monkeypatch):
    """A gateway choice sends the WAV to that gateway's diarization route, not to aiservice."""
    calls: list[tuple[str, str, str | None]] = []

    class _Gateway:
        flavor = ai_gateways.NINE_ROUTER

        async def diarize(
            self, path: Path, *, model: str, num_speakers: int | None = None
        ) -> dict[str, object]:
            calls.append(
                (self.flavor.name, model, None if num_speakers is None else str(num_speakers))
            )
            return {"status": "queued", "task_id": "nine-task"}

        async def close(self) -> None:
            pass

    monkeypatch.setattr(diarization_proxy, "_gateway_client", lambda _runtime: _Gateway())

    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
        path = Path(handle.name)
        path.write_bytes(b"RIFF")
        payload = await diarization_proxy.post_audio(
            meeting_id=uuid4(),
            path=path,
            filename="m.wav",
            num_speakers=2,
            status_prefix="/v1/meetings/x/diarize",
            runtime=_runtime(diarization_provider="ninerouter_direct"),
        )

    assert calls == [("nine_router", "openai/whisper-diarization", "2")]
    assert payload["task_id"] == "nine-task"
    assert payload["status_url"] == "/v1/meetings/x/diarize/nine-task"


async def test_a_gateway_without_a_model_refuses_before_spending_a_request():
    """Choosing a gateway and no model must fail with an action, not call the provider."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
        path = Path(handle.name)
        path.write_bytes(b"RIFF")
        with pytest.raises(ApiError) as raised:
            await diarization_proxy.post_audio(
                meeting_id=uuid4(),
                path=path,
                filename="m.wav",
                num_speakers=None,
                status_prefix="/v1/meetings/x/diarize",
                runtime=_runtime(
                    diarization_provider="bifrost_direct", bifrost_diarization_model=""
                ),
            )
    assert raised.value.code == "meeting_diarization_failed"
    assert "تنظیمات مدل" in raised.value.message


async def test_a_synchronous_gateway_answer_is_not_marked_pending():
    """When the gateway already returns segments there is no task to poll."""

    class _Gateway:
        flavor = ai_gateways.BIFROST

        async def diarize(
            self, path: Path, *, model: str, num_speakers: int | None = None
        ) -> dict[str, object]:
            return {"status": "succeeded", "segments": [{"start_ms": 0, "speaker_id": 1}]}

        async def close(self) -> None:
            pass

    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
        path = Path(handle.name)
        path.write_bytes(b"RIFF")
        # _gateway_client is module-level; patch it through the proxy's own helper path.
        original = diarization_proxy._gateway_client
        diarization_proxy._gateway_client = lambda _runtime: _Gateway()  # type: ignore[assignment]
        try:
            payload = await diarization_proxy.post_audio(
                meeting_id=uuid4(),
                path=path,
                filename="m.wav",
                num_speakers=None,
                status_prefix="/v1/meetings/x/diarize",
                runtime=_runtime(diarization_provider="bifrost_direct"),
            )
        finally:
            diarization_proxy._gateway_client = original  # type: ignore[assignment]

    assert "status_url" not in payload
    assert payload["segments"] == [{"start_ms": 0, "speaker_id": 1}]
