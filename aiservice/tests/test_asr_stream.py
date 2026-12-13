import hashlib
import io
import json
import struct
import wave
from datetime import datetime, timedelta, timezone

import pytest
from asr_service.api.dependencies import hash_key
from asr_service.api.routers import asr_stream
from asr_service.infrastructure import storage
from asr_service.services import task_queue as queue
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

MODEL = "shenava-rizeh-v1-5-tinyasr"
UPLOAD = "a" * 32
REQUEST = "b" * 32
KEY = "c" * 32
PATH = "/internal/v1/asr/stream"


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "MODEL_DIR", tmp_path / "models")
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "asr.sqlite3")
    monkeypatch.setattr(asr_stream, "MODEL_DIR", tmp_path / "models")
    monkeypatch.setattr(queue.object_storage, "delete", lambda _: None)
    monkeypatch.setattr(queue, "TASK_DIR", tmp_path / "tasks")
    monkeypatch.setenv("ASR_STREAM_ENABLED", "1")
    monkeypatch.setenv("ASR_STREAM_KEY_IDS", "1,2")
    monkeypatch.setenv("ASR_API_KEY", "lab-master")
    storage.init_db()
    for key in ("lab-one", "lab-two"):
        storage.execute(
            "INSERT INTO api_keys(name,key_prefix,key_hash,created_at) VALUES(?,?,?,?)",
            (key, key, hash_key(key), storage.now()),
        )
    for model in (MODEL, "silero-vad"):
        directory = tmp_path / "models" / model
        directory.mkdir(parents=True, exist_ok=True)
        (directory / ".complete").touch()
    stamp = storage.now()
    expiry = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    storage.execute(
        "INSERT INTO uploads(upload_id,api_key_id,status,created_at,updated_at,expires_at,"
        "filename,expected_bytes,actual_bytes,sha256,object_key,backend_upload_id) "
        "VALUES(?,1,'completed',?,?,?,?,44,44,?,'test/input.wav','')",
        (UPLOAD, stamp, stamp, expiry, "audio.wav", "1" * 64),
    )
    app = FastAPI()
    app.include_router(asr_stream.router)
    return TestClient(app)


def connect(app, token="lab-one", scheme="wss", protocol=asr_stream.PROTOCOL):
    return app.websocket_connect(
        f"{scheme}://testserver{PATH}",
        headers={"Authorization": f"Bearer {token}"},
        subprotocols=[protocol],
    )


def rpc(ws, kind, **fields):
    ws.send_json(dict(type=kind, request_id=REQUEST, **fields))
    return ws.receive_json()


def submit(ws, **changes):
    return rpc(
        ws,
        "submit",
        **({"upload_id": UPLOAD, "idempotency_key": KEY, "model": MODEL} | changes),
    )


def test_private_storage_needs_no_browser_endpoint(monkeypatch):
    import boto3

    s3 = object()
    monkeypatch.setenv("ASR_S3_BUCKET", "private-test")
    monkeypatch.setenv("ASR_S3_ENDPOINT", "http://127.0.0.1:9000")
    monkeypatch.delenv("ASR_S3_PUBLIC_ENDPOINT", raising=False)

    def client(*, endpoint_url, **kwargs):
        assert endpoint_url == "http://127.0.0.1:9000"
        return s3

    monkeypatch.setattr(boto3, "client", client)
    assert not asr_stream.object_storage.enabled()
    assert asr_stream.object_storage._client() is s3
    with pytest.raises(RuntimeError, match="Object storage endpoint is not configured"):
        asr_stream.object_storage._client(public=True)


def test_private_stage_is_bounded_owned_and_replayable(app, monkeypatch):
    saved = {}
    monkeypatch.setattr(
        asr_stream, "ensure_spool_capacity", lambda path, _: path.mkdir(exist_ok=True)
    )

    def put(key, source, size):
        saved[key] = source.read()
        assert len(saved[key]) == size

    monkeypatch.setattr(asr_stream.object_storage, "put_audio", put)
    payload = b"synthetic stereo fixture"
    upload_id = "d" * 32
    url = f"https://testserver/internal/v1/asr/uploads/{upload_id}"
    headers = {
        "Authorization": "Bearer lab-one",
        "Content-Type": "audio/wav",
        "X-Audio-Sha256": hashlib.sha256(payload).hexdigest(),
    }
    assert (
        app.put(url.replace("https:", "http:"), content=payload, headers=headers).status_code == 404
    )
    assert app.put(url, content=b"x" * len(payload), headers=headers).status_code == 400
    assert not saved
    assert app.put(url, content=payload, headers=headers).status_code == 204
    assert app.put(url, content=payload, headers=headers).status_code == 204
    assert list(saved.values()) == [payload]
    assert (
        app.put(
            url, content=payload, headers={**headers, "Authorization": "Bearer lab-two"}
        ).status_code
        == 409
    )
    with connect(app) as ws:
        ws.receive_json()
        receipt = submit(ws, upload_id=upload_id, asset_sha256=headers["X-Audio-Sha256"])
        assert receipt["type"] == "accepted"
    assert app.put(url, content=payload, headers=headers).status_code == 204
    assert len(saved) == 1
    assert storage.row("SELECT count(*) n FROM tasks")["n"] == 1


def test_disconnect_after_commit_recovers_same_job(app):
    with connect(app) as ws:
        assert ws.receive_json()["type"] == "hello"
        ws.send_json(
            {
                "type": "submit",
                "request_id": REQUEST,
                "upload_id": UPLOAD,
                "idempotency_key": KEY,
                "model": MODEL,
            }
        )
        # Do not consume the ACK.
    committed = queue.get_by_key(f"socket-v1-{KEY}", 1)
    assert committed is not None
    with connect(app) as ws:
        ws.receive_json()
        accepted = submit(ws)
        assert accepted["type"] == "accepted"
        job = accepted["job_id"]
        assert queue.get_by_key(f"socket-v1-{KEY}", 1)["task_id"] == job
        assert (
            storage.row("SELECT task_id FROM uploads WHERE upload_id=?", (UPLOAD,))["task_id"]
            == job
        )
        assert storage.row("SELECT count(*) n FROM tasks")["n"] == 1
        assert submit(ws, model="whisper-large-v3")["code"] == "asr_stream_conflict"
        assert rpc(ws, "subscribe", job_id=job)["type"] == "progress"
        assert rpc(ws, "get_result", job_id=job)["code"] == "asr_stream_result_unavailable"
        storage.execute(
            "UPDATE tasks SET status='succeeded', result_json=? WHERE task_id=?",
            (json.dumps({"text": "نمونه"}), job),
        )
        assert rpc(ws, "subscribe", job_id=job)["type"] == "terminal"
        assert rpc(ws, "get_result", job_id=job)["result"] == {"text": "نمونه"}
        assert rpc(ws, "cancel", job_id=job)["status"] == "succeeded"
    with connect(app, "lab-two") as ws:
        ws.receive_json()
        assert submit(ws)["code"] == "asr_stream_upload_unavailable"
        for action in ("subscribe", "cancel", "get_result"):
            assert rpc(ws, action, job_id=job)["code"] == "asr_stream_job_not_found"


def test_legacy_receipt_survives_upload_cleanup(app):
    options = {
        "stream_pipeline": asr_stream.LEGACY_PIPELINE,
        "segmenter": "silero_vad",
        "sha256": "1" * 64,
    }
    task, _ = queue.enqueue(
        "asr",
        MODEL,
        input_data=options,
        api_key_id=1,
        idempotency_key=f"socket-v1-{KEY}",
        request_fingerprint=queue.fingerprint("asr", [MODEL], options, "verbose_json", UPLOAD),
    )
    storage.execute("DELETE FROM uploads WHERE upload_id=?", (UPLOAD,))
    with connect(app) as ws:
        ws.receive_json()
        receipt = submit(ws)
        assert receipt["job_id"] == task["task_id"]
        assert receipt["pipeline_version"] == asr_stream.LEGACY_PIPELINE
        assert submit(ws, mode="channelized_call")["code"] == "asr_stream_conflict"
        assert submit(ws, upload_id="d" * 32)["code"] == "asr_stream_conflict"
        assert submit(ws, asset_sha256="0" * 64)["code"] == "asr_stream_conflict"
        assert rpc(ws, "subscribe", job_id=receipt["job_id"])["type"] == "progress"


def test_reclaimed_run_rejects_stale_lease(app):
    with connect(app) as ws:
        ws.receive_json()
        job = submit(ws)["job_id"]
    manager = queue.TaskManager()
    stale = manager._claim("same-worker")
    assert stale is not None
    queue.TaskManager()._recover()
    current = manager._claim("same-worker")
    assert current is not None
    old_run, new_run = stale["run"], current["run"]
    assert old_run["id"] == new_run["id"]
    assert old_run["worker_id"] != new_run["worker_id"]
    assert manager._update_owned_run(old_run, "status=?", ("succeeded",)) == 0
    assert queue.get_runs(job)[0]["status"] == "processing"


def test_transport_and_revocation(app, monkeypatch):
    for options in ({"token": "lab-master"}, {"scheme": "ws"}, {"protocol": "wrong"}):
        with pytest.raises(WebSocketDisconnect), connect(app, **options):
            pass
    with connect(app) as ws:
        ws.receive_json()
        assert submit(ws, url="https://invalid.example")["code"] == "asr_stream_invalid_request"
        storage.execute("UPDATE api_keys SET enabled=0 WHERE id=1")
        assert submit(ws)["code"] == "asr_stream_forbidden"
    monkeypatch.delenv("ASR_STREAM_ENABLED")
    with pytest.raises(WebSocketDisconnect), connect(app, "lab-two"):
        pass


def test_single_claim_cancel_and_expiry(app):
    with connect(app) as ws:
        ws.receive_json()
        job = submit(ws)["job_id"]
        assert submit(ws, idempotency_key="d" * 32)["code"] == "asr_stream_upload_unavailable"
        assert rpc(ws, "cancel", job_id=job)["status"] == "cancelled"
        assert submit(ws)["job_id"] == job
        storage.execute(
            "UPDATE uploads SET status='completed', expires_at='2000' WHERE upload_id=?",
            (UPLOAD,),
        )
        assert submit(ws, idempotency_key="e" * 32)["code"] == "asr_stream_upload_unavailable"
        assert storage.row("SELECT count(*) n FROM tasks")["n"] == 1


def test_cancel_wins_after_parent_reads_run(app, monkeypatch):
    with connect(app) as ws:
        ws.receive_json()
        job = submit(ws)["job_id"]
        storage.execute("UPDATE tasks SET status='running' WHERE task_id=?", (job,))
        storage.execute(
            "UPDATE task_runs SET status='succeeded', result_json='{}' WHERE task_id=?",
            (job,),
        )
        get_runs = queue.get_runs

        def cancel_on_read(task_id):
            result = get_runs(task_id)
            queue.request_cancel(task_id)
            return result

        monkeypatch.setattr(queue, "get_runs", cancel_on_read)
        queue.TaskManager()._finish_parent(job)
        assert rpc(ws, "subscribe", job_id=job)["status"] == "cancelled"
        assert json.loads(queue.get_task(job)["result_json"]) is None


@pytest.mark.parametrize("outcome", ["overlap", "silence", "failure"])
def test_stereo_lifecycle_never_downmixes_or_publishes_partial(app, monkeypatch, tmp_path, outcome):
    sample = io.BytesIO()
    with wave.open(sample, "wb") as audio:
        audio.setparams((2, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(struct.pack("<hh", 1200, 0 if outcome == "silence" else -900) * 8000)
    audio_bytes = sample.getvalue()
    digest = hashlib.sha256(audio_bytes).hexdigest()
    storage.execute(
        "UPDATE uploads SET actual_bytes=?,expected_bytes=?,sha256=? WHERE upload_id=?",
        (len(audio_bytes), len(audio_bytes), digest, UPLOAD),
    )
    monkeypatch.setattr(queue, "TASK_DIR", tmp_path / "tasks")
    monkeypatch.setattr(queue, "MAX_ATTEMPTS", 1)
    monkeypatch.setattr(queue.object_storage, "open_object", lambda _: io.BytesIO(audio_bytes))
    monkeypatch.setattr(queue, "uses_ninerouter", lambda *a: pytest.fail("Unexpected cloud route"))
    decoded = []

    def decode(path, *args, **kwargs):
        with wave.open(str(path), "rb") as track:
            assert (track.getnchannels(), track.getframerate(), track.getnframes()) == (
                1,
                8000,
                8000,
            )
            decoded.append(struct.unpack("<h", track.readframes(1))[0])
        if decoded[-1] == -900 and outcome == "failure":
            raise RuntimeError("Decoder failed")
        return "نمونه", [{"start": 0.125, "end": 0.5, "text": "نمونه"}], 1.0, 0.375

    monkeypatch.setattr(queue, "transcribe", decode)
    with connect(app) as ws:
        ws.receive_json()
        assert submit(ws, asset_sha256="0" * 64)["code"] == "asr_stream_upload_unavailable"
        job = submit(ws, mode="channelized_call", asset_sha256=digest)["job_id"]
        manager = queue.TaskManager()
        claim = manager._claim("stereo-fixture")
        assert claim is not None
        manager._run(claim, admitted_slot=True)
        assert decoded == ([1200] if outcome == "silence" else [1200, -900])
        state = rpc(ws, "subscribe", job_id=job)
        reply = rpc(ws, "get_result", job_id=job)
        if outcome == "failure":
            assert state["status"] == "failed"
            assert state["code"] == "asr_stream_processing_failed"
            assert queue.get_runs(job)[0]["error"] == "asr_stream_processing_failed"
            assert reply["code"] == "asr_stream_result_unavailable"
        else:
            assert state["status"] == "succeeded"
            result = reply["result"]
            assert [track["role"] for track in result["tracks"]] == [
                "unknown",
                "unknown",
            ]
            assert result["source_duration_ms"] == 1000
            assert [(s["channel_id"], s["start_ms"], s["end_ms"]) for s in result["segments"]] == (
                [(1, 125, 500)] if outcome == "silence" else [(1, 125, 500), (2, 125, 500)]
            )
            assert len(result["warnings"]) == (outcome == "silence")
    assert not list(queue.TASK_DIR.iterdir())
