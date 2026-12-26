import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from starlette.requests import Request

from app.db import TenantDatabaseUnavailable
from app.routers import assistant
from app.schemas import EphemeralChatMessageCreate
from app.services import assistant_socket, queue


class _Rows:
    def scalars(self):
        return self

    def all(self):
        return []


@pytest.mark.asyncio
async def test_join_subscribes_before_reading_conversation_snapshot(monkeypatch) -> None:
    tenant_id = uuid4()
    owner_id = uuid4()
    conversation_id = uuid4()
    sid = "socket-session"
    events = []
    conversation = SimpleNamespace(
        id=conversation_id,
        tenant_id=tenant_id,
        owner_id=owner_id,
        mode="standard",
        title="Existing chat",
    )

    class _Session:
        async def get(self, model, key):
            assert key == conversation_id
            return conversation

        async def execute(self, statement):
            events.append("snapshot-query")
            return _Rows()

    @asynccontextmanager
    async def fake_session_scope(_tenant_id):
        yield _Session()

    async def get_session(_sid):
        return {"tenant_id": tenant_id, "owner_id": owner_id, "role": "operator"}

    async def enter_room(_sid, room):
        assert room == assistant_socket.room_for(tenant_id, owner_id, conversation_id)
        events.append("room-joined")

    async def emit(event, state, to):
        assert event == "assistant:conversation:state"
        assert state["conversation_id"] == str(conversation_id)
        assert to == sid
        events.append("state-emitted")

    monkeypatch.setattr(assistant_socket, "session_scope", fake_session_scope)
    monkeypatch.setattr(assistant_socket.sio, "get_session", get_session)
    monkeypatch.setattr(assistant_socket.sio, "enter_room", enter_room)
    monkeypatch.setattr(assistant_socket.sio, "emit", emit)

    result = await assistant_socket.join_conversation(
        sid, {"conversation_id": str(conversation_id), "after_sequence": 0}
    )

    assert result == {"ok": True, "sequence": 0}
    assert events == ["room-joined", *(["snapshot-query"] * 3), "state-emitted"]


@pytest.mark.asyncio
async def test_terminal_run_does_not_publish_late_stream_events(monkeypatch) -> None:
    tenant_id, run_id = uuid4(), uuid4()
    run = SimpleNamespace(id=run_id, status="failed")

    class _Session:
        async def scalar(self, statement):
            assert "FOR UPDATE" in str(statement)
            return run

    @asynccontextmanager
    async def fake_session_scope(_tenant_id):
        yield _Session()

    monkeypatch.setattr(assistant_socket, "session_scope", fake_session_scope)
    assert await assistant_socket.publish(tenant_id, run_id, "delta", {"content": "late"}) == {}


@pytest.mark.asyncio
async def test_running_assistant_job_cannot_start_twice(monkeypatch) -> None:
    from worker_llm.main import run_assistant_chat

    tenant_id, run_id = uuid4(), uuid4()

    class _Session:
        async def scalar(self, statement):
            assert "FOR UPDATE" in str(statement)
            return SimpleNamespace(status="running")

    @asynccontextmanager
    async def fake_session_scope(_tenant_id):
        yield _Session()

    monkeypatch.setattr("worker_llm.main.session_scope", fake_session_scope)
    assert (
        await run_assistant_chat({}, {"tenant_id": str(tenant_id), "run_id": str(run_id)})
        == "already finished"
    )


@pytest.mark.parametrize(("dedicated", "canary"), [(False, False), (False, True), (True, False)])
async def test_assistant_job_contains_only_durable_ids(monkeypatch, dedicated, canary) -> None:
    tenant_id, run_id = uuid4(), uuid4()
    enqueued = []

    async def enqueue(*args, **kwargs):
        enqueued.append((args, kwargs))

    monkeypatch.setattr(
        queue,
        "get_settings",
        lambda: SimpleNamespace(
            assistant_dedicated_queue=dedicated,
            assistant_dedicated_tenants=(tenant_id,) if canary else (),
        ),
    )
    monkeypatch.setattr(queue, "get_queue", lambda: SimpleNamespace(enqueue=enqueue))
    await queue.enqueue_assistant(tenant_id, run_id)

    assert enqueued == [
        (
            (
                queue.QUEUE_ASSISTANT if dedicated or canary else queue.QUEUE_LLM,
                "run_assistant_chat",
                {"run_id": str(run_id), "tenant_id": str(tenant_id)},
            ),
            {"job_id": f"assistant:{run_id}"},
        )
    ]


def test_assistant_worker_uses_json_and_only_consumes_its_own_queue() -> None:
    from arq.worker import get_kwargs

    from worker_llm.main import AssistantWorkerSettings, run_assistant_chat

    settings = get_kwargs(AssistantWorkerSettings)
    assert settings["queue_name"] == queue.QUEUE_ASSISTANT
    assert settings["functions"] == [run_assistant_chat]
    assert settings["job_serializer"] is queue.job_serializer
    assert settings["job_deserializer"] is queue.job_deserializer


async def test_dispatch_cleanup_visits_every_tenant_after_one_fails(monkeypatch) -> None:
    tenant_ids = [uuid4(), uuid4(), uuid4()]
    visited = []

    @asynccontextmanager
    async def session_scope(_tenant_id, *, staff):
        class _Session:
            async def execute(self, _statement):
                return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: tenant_ids))

        assert staff
        yield _Session()

    async def dispatch(tenant_id, cutoff):
        visited.append((tenant_id, cutoff))
        if tenant_id == tenant_ids[0]:
            raise RuntimeError("tenant offline")

    async def stop(_seconds):
        raise asyncio.CancelledError()

    monkeypatch.setattr(assistant_socket, "session_scope", session_scope)
    monkeypatch.setattr(assistant_socket, "_dispatch_tenant_pending", dispatch)
    monkeypatch.setattr(assistant_socket.asyncio, "sleep", stop)
    with pytest.raises(asyncio.CancelledError):
        await assistant_socket._dispatch_pending()

    assert [tenant_id for tenant_id, _cutoff in visited] == tenant_ids
    assert visited[0][1] is not None
    assert all(cutoff == visited[0][1] for _tenant_id, cutoff in visited)


async def test_dispatch_retries_busy_tenant_without_repeating_other_cleanup(monkeypatch) -> None:
    busy, ready = uuid4(), uuid4()
    visited = []

    @asynccontextmanager
    async def session_scope(_tenant_id, *, staff):
        async def execute(_statement):
            return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: [busy, ready]))

        assert staff
        yield SimpleNamespace(execute=execute)

    async def dispatch(tenant_id, cutoff):
        visited.append((tenant_id, cutoff is not None))
        if len(visited) == 1:
            raise TenantDatabaseUnavailable(tenant_id, "capacity")

    async def stop(_seconds):
        if len(visited) == 4:
            raise asyncio.CancelledError()

    monkeypatch.setattr(assistant_socket, "session_scope", session_scope)
    monkeypatch.setattr(assistant_socket, "_dispatch_tenant_pending", dispatch)
    monkeypatch.setattr(assistant_socket.asyncio, "sleep", stop)
    with pytest.raises(asyncio.CancelledError):
        await assistant_socket._dispatch_pending()

    assert visited == [(busy, True), (ready, True), (busy, True), (ready, False)]


async def test_ephemeral_provider_runs_without_a_tenant_session(monkeypatch) -> None:
    principal = SimpleNamespace(tenant_id=uuid4(), id=uuid4(), role="operator")
    usage = SimpleNamespace(id=uuid4(), status="reserved")
    session_open = False

    async def get(_model, usage_id):
        assert usage_id == usage.id
        return usage

    @asynccontextmanager
    async def session_scope(tenant_id):
        nonlocal session_open
        assert tenant_id == principal.tenant_id
        assert not session_open
        session_open = True
        try:
            yield SimpleNamespace(get=get)
        finally:
            session_open = False

    async def plan(*_args, **_kwargs):
        assert not session_open
        return assistant.assistant_agent.AgentPlan("پاسخ", [])

    async def settings(*_args, **_kwargs):
        return {"assistant_provider": "openai", "assistant_model": "model"}

    async def reserve(*_args):
        assert session_open
        return SimpleNamespace(assistant_model="model"), usage

    async def no_op(*_args, **_kwargs):
        return None

    monkeypatch.setattr(assistant, "session_scope", session_scope)
    monkeypatch.setattr(assistant.ratelimit, "enforce", no_op)
    monkeypatch.setattr(assistant, "_assistant_system_prompt", no_op)
    monkeypatch.setattr(assistant, "_attachment_context", no_op)
    monkeypatch.setattr(assistant, "effective_models", settings)
    monkeypatch.setattr(assistant, "resolve_provider_settings", settings)
    monkeypatch.setattr(assistant.assistant_quota, "reserve_message", reserve)
    monkeypatch.setattr(assistant.assistant_agent, "plan", plan)
    monkeypatch.setattr(assistant.audit, "record", no_op)
    monkeypatch.setattr(
        assistant, "build_client", lambda *_args, **_kwargs: SimpleNamespace(close=no_op)
    )
    response = await assistant.stream_ephemeral_message(
        EphemeralChatMessageCreate(content="سلام"),
        Request({"type": "http", "headers": []}),
        principal,
    )
    frames = [chunk async for chunk in response.body_iterator]
    assert any(b"event: done" in frame for frame in frames)
    assert usage.status == "succeeded"
    assert not session_open


async def test_deltas_flush_while_provider_is_waiting_and_close_cleanly() -> None:
    release_provider = asyncio.Event()
    closed = asyncio.Event()

    async def chunks():
        yield "پاسخ"
        yield " فارسی"
        yield " دقیق"
        try:
            await release_provider.wait()
        finally:
            closed.set()

    batches = assistant._coalesced_deltas(chunks())
    assert await anext(batches) == "پاسخ"
    assert await asyncio.wait_for(anext(batches), timeout=2) == " فارسی دقیق"
    await batches.aclose()
    assert closed.is_set()


async def test_deltas_flush_on_end_without_losing_text() -> None:
    async def chunks():
        for value in ("اول", "دوم", "سوم"):
            yield value

    assert [batch async for batch in assistant._coalesced_deltas(chunks())] == ["اول", "دومسوم"]


async def test_stopping_after_first_delta_closes_the_provider_stream() -> None:
    closed = asyncio.Event()

    async def chunks():
        try:
            yield "پاسخ"
            yield "ادامه"
        finally:
            closed.set()

    batches = assistant._coalesced_deltas(chunks())
    assert await anext(batches) == "پاسخ"
    await batches.aclose()
    assert closed.is_set()


@pytest.mark.asyncio
async def test_socket_message_send_shares_the_http_rate_limit_bucket(monkeypatch) -> None:
    from app.errors import ApiError

    owner_id = uuid4()
    sid = "socket-session"
    opened = []

    @asynccontextmanager
    async def fake_session_scope(_tenant_id):
        opened.append(_tenant_id)
        yield SimpleNamespace()

    async def get_session(_sid):
        return {"tenant_id": uuid4(), "owner_id": owner_id, "role": "operator"}

    async def limited(bucket, limit, window_seconds=60):
        assert (bucket, limit) == (f"assistant:{owner_id}", 20)
        raise ApiError("rate_limited", "limit exceeded")

    monkeypatch.setattr(assistant_socket.sio, "get_session", get_session)
    monkeypatch.setattr(assistant_socket.ratelimit, "enforce", limited)
    monkeypatch.setattr(assistant_socket, "session_scope", fake_session_scope)

    result = await assistant_socket.send_message(
        sid,
        {"conversation_id": str(uuid4()), "idempotency_key": "k", "content": "salam"},
    )

    assert result == {"ok": False, "code": "rate_limited", "message": "limit exceeded"}
    assert opened == []


@pytest.mark.asyncio
async def test_socket_message_send_reserves_quota_before_creating_a_run(monkeypatch) -> None:
    from app.errors import ApiError

    tenant_id, owner_id = uuid4(), uuid4()
    conversation_id = uuid4()
    sid = "socket-session"
    conversation = SimpleNamespace(
        id=conversation_id, tenant_id=tenant_id, owner_id=owner_id, mode="standard"
    )
    reserved = []

    class _Session:
        async def get(self, model, key):
            assert key == conversation_id
            return conversation

        async def execute(self, statement, params=None):
            return SimpleNamespace(scalar_one_or_none=lambda: None)

    @asynccontextmanager
    async def fake_session_scope(_tenant_id):
        yield _Session()

    async def get_session(_sid):
        return {"tenant_id": tenant_id, "owner_id": owner_id, "role": "operator"}

    async def no_limit(bucket, limit, window_seconds=60):
        assert bucket == f"assistant:{owner_id}"

    async def exhausted(session, tenant, user):
        reserved.append((tenant, user))
        raise ApiError("quota_exceeded", "assistant monthly message quota is exhausted")

    monkeypatch.setattr(assistant_socket.sio, "get_session", get_session)
    monkeypatch.setattr(assistant_socket.ratelimit, "enforce", no_limit)
    monkeypatch.setattr(assistant_socket.assistant_quota, "reserve_message", exhausted)
    monkeypatch.setattr(assistant_socket, "session_scope", fake_session_scope)

    result = await assistant_socket.send_message(
        sid,
        {"conversation_id": str(conversation_id), "idempotency_key": "k", "content": "salam"},
    )

    assert result == {
        "ok": False,
        "code": "quota_exceeded",
        "message": "assistant monthly message quota is exhausted",
    }
    assert reserved == [(tenant_id, owner_id)]
