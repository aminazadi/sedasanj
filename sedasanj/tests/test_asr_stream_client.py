import asyncio
import json
from collections import deque
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from worker_asr import asr_stream, main
from worker_asr.main import asr_stream_lab


@pytest.mark.parametrize("asset", [None, ("f" * 64, 3), ("f" * 64, 2)])
async def test_shadow_only_submits_selected_lab_asset(monkeypatch, asset):
    tenant_id, call_id, upload_id = uuid4(), uuid4(), uuid4()
    payload = {"call_id": str(call_id), "upload_id": str(upload_id), "model": "fixture"}
    execute = AsyncMock(return_value=SimpleNamespace(one_or_none=lambda: asset))

    @asynccontextmanager
    async def session_scope(requested_tenant):
        assert requested_tenant == tenant_id
        yield SimpleNamespace(execute=execute)

    monkeypatch.setattr(main, "session_scope", session_scope)
    monkeypatch.setattr(
        main, "get_settings", lambda: SimpleNamespace(asr_stream_lab_tenant_id=tenant_id)
    )
    request = AsyncMock()
    ctx = {"asr_stream_lab": SimpleNamespace(request=request)}
    assert (await main.asr_stream_call_shadow({}, payload))["code"] == "asr_stream_disabled"
    reply = await main.asr_stream_call_shadow(ctx, payload)
    query = execute.call_args_list[0].args[0]
    assert set(query.compile().params.values()) == {tenant_id, call_id}
    assert "audio_objects.deleted_at IS NULL" in str(query)
    request.assert_not_called()
    if asset is None or asset[1] != 2:
        expected = "asr_stream_upload_unavailable" if asset is None else "asr_stream_invalid_audio"
        assert reply["code"] == expected
        ctx["asr_stream_lab"].request.assert_not_called()
    else:
        assert reply["type"] == "queued"
        statement = execute.call_args.args[0]
        assert statement.compile().params["asset_sha256"] == "f" * 64
        assert "ON CONFLICT" in str(statement)
        assert await main.asr_stream_call_shadow(ctx, payload) == reply


def test_client_resends_submit_on_disconnect(monkeypatch):
    seen = []

    class Connection:
        subprotocol = asr_stream.PROTOCOL

        def __init__(self, fail):
            self.first = True
            self.fail = fail

        async def send(self, raw):
            seen.append(json.loads(raw))

        async def recv(self):
            if self.first:
                self.first = False
                return json.dumps({"type": "hello", "protocol": self.subprotocol})
            if self.fail:
                raise TimeoutError
            return json.dumps({"type": "accepted", "request_id": seen[-1]["request_id"]})

        async def close(self):
            pass

    connections = deque([Connection(True), Connection(False)])

    async def dial(*args, **kwargs):
        assert kwargs["proxy"] is None
        return connections.popleft()

    monkeypatch.setattr(asr_stream, "_DirectConnect", dial)

    async def run():
        url = "wss://asr.test/internal/v1/asr/stream"
        with pytest.raises(ValueError):
            asr_stream.AsrStreamClient(url.replace("wss:", "ws:"), "fixture")
        client = asr_stream.AsrStreamClient(url, "fixture")
        payload = {
            "action": "submit",
            "fields": {"upload_id": "a" * 32, "idempotency_key": "b" * 32, "model": "fixture"},
        }
        assert (await asr_stream_lab({}, payload))["code"] == "asr_stream_disabled"
        assert (await asr_stream_lab({"asr_stream_lab": client}, payload))["type"] == "accepted"
        await client.close()

    asyncio.run(run())
    assert len(seen) == 2 and seen[0] == seen[1]
