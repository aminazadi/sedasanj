from __future__ import annotations

from uuid import UUID, uuid4

import pytest

from app.logging import request_id_var
from app.services import outbox


async def _stage(session, **kwargs):
    _stage.payload = kwargs["payload"]
    return kwargs["job_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("kind", "extra"),
    [
        ("asr", {}),
        ("llm", {"analysis_run_id": uuid4()}),
        ("emotion", {"analysis_run_id": uuid4()}),
        ("notify", {"event": "call.complete"}),
        ("correction", {"correction_run_id": uuid4()}),
    ],
)
async def test_every_staged_job_carries_the_request_id(monkeypatch, kind, extra) -> None:
    monkeypatch.setattr(outbox, "stage", _stage)
    rid = uuid4()
    token = request_id_var.set(str(rid))
    try:
        job_id = uuid4()
        await outbox.stage_job(
            None,  # type: ignore[arg-type]
            job_id=job_id,
            tenant_id=uuid4(),
            call_id=uuid4(),
            kind=kind,
            **extra,
        )
    finally:
        request_id_var.reset(token)

    assert _stage.payload["request_id"] == str(rid)
    assert _stage.payload["tenant_id"]
    assert job_id


@pytest.mark.asyncio
async def test_a_missing_request_id_falls_back_to_the_call(monkeypatch) -> None:
    monkeypatch.setattr(outbox, "stage", _stage)
    token = request_id_var.set("")
    call_id = uuid4()
    try:
        await outbox.stage_job(
            None,  # type: ignore[arg-type]
            job_id=uuid4(),
            tenant_id=uuid4(),
            call_id=call_id,
            kind="llm",
        )
    finally:
        request_id_var.reset(token)

    assert UUID(_stage.payload["request_id"]) == call_id
