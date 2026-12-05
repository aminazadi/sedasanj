"""The `run_messenger_assistant` job: where a turn is allowed to happen, and what settles it.

The webhook answers 200 before this job ever runs, so every path here must end in a settled ledger
row and, when there is someone to talk to, a retired chat — never a raised exception. ARQ would
retry a raise, and the user would receive the same reply twice with no idempotency key to stop it.

The payload is also treated as a hint: the link and the user are re-read, so a chat unlinked while
the job sat in the queue is not answered.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from worker_llm import main as worker


def _payload(**overrides) -> dict:
    values = {
        "tenant_id": str(uuid4()),
        "user_id": str(uuid4()),
        "platform": "telegram",
        "bot_id": str(uuid4()),
        "chat_id": "1001",
        "chat_type": "private",
        "text": "چند تماس امروز داشتیم؟",
        "update_id": str(uuid4()),
    }
    values.update(overrides)
    return values


def _target():
    return SimpleNamespace(
        link=SimpleNamespace(chat_id="1001"),
        bot=SimpleNamespace(platform="telegram", external_id="42"),
        token="123:token",
        capabilities=SimpleNamespace(summary_text_chars=3800),
    )


class _Recorder:
    """Records the effects instead of reaching a database, a broker or a platform."""

    def __init__(self) -> None:
        self.opened: list[dict] = []
        self.settled: list[tuple[object, str]] = []
        self.delivered: list[tuple[object, list[str], list[object]]] = []
        self.turns: list[dict] = []
        # Filled from the payload by the test that calls the job, so the fake user row belongs to
        # the same tenant the job was handed — the check this fake would otherwise trip.
        self.tenant_id: object = None


@pytest.fixture
def recorder(monkeypatch):
    rec = _Recorder()

    async def open_chat(**kwargs):
        rec.opened.append(kwargs)
        return _target()

    async def settle(ledger_id, status):
        rec.settled.append((ledger_id, status))

    async def deliver(target, parts, files=None):
        rec.delivered.append((target, parts, list(files or [])))
        return True, "ok"

    monkeypatch.setattr(worker.messenger_ingress, "open_chat", open_chat)
    monkeypatch.setattr(worker.messenger_ingress, "settle", settle)
    monkeypatch.setattr(worker.messenger_ingress, "deliver", deliver)

    class _Session:
        async def get(self, model, key):
            return SimpleNamespace(
                id=key,
                tenant_id=rec.tenant_id,
                role="org_admin",
                mobile_number=None,
                extension=None,
            )

    class _Ctx:
        async def __aenter__(self):
            return _Session()

        async def __aexit__(self, *exc):
            return False

    monkeypatch.setattr(worker, "session_scope", lambda *_a, **_k: _Ctx())

    async def conversation_for(*_args, **kwargs):
        return SimpleNamespace(id=uuid4())

    async def run_turn(*_args, **kwargs):
        rec.turns.append(kwargs)
        from app.services.messenger.assistant import BotTurn

        return BotTurn(parts=["پاسخ"], status="succeeded")

    monkeypatch.setattr(worker.messenger_assistant, "conversation_for", conversation_for)
    monkeypatch.setattr(worker.messenger_assistant, "run_turn", run_turn)
    return rec


@pytest.mark.asyncio
async def test_an_unlinked_chat_is_settled_and_never_answered(monkeypatch, recorder) -> None:
    """The link is re-read at send time; the payload's ids are not proof the chat still exists."""

    async def no_chat(**_kwargs):
        return None

    monkeypatch.setattr(worker.messenger_ingress, "open_chat", no_chat)
    result = await worker.run_messenger_assistant({}, _payload())
    assert result == "unlinked"
    assert recorder.settled and recorder.settled[0][1] == "ignored"
    assert recorder.delivered == []
    assert recorder.turns == []


@pytest.mark.asyncio
async def test_a_linked_chat_gets_one_turn_and_a_settled_row(recorder) -> None:
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant({}, payload)
    assert result == "succeeded"
    assert len(recorder.turns) == 1
    assert recorder.turns[0]["question"] == payload["text"]
    assert recorder.settled[0][1] == "succeeded"
    assert len(recorder.delivered) == 2
    assert recorder.delivered[0][1] == ["در حال بررسی درخواست"]
    assert recorder.delivered[1][1] == ["پاسخ"]


@pytest.mark.asyncio
async def test_a_failed_delivery_settles_as_failed(monkeypatch, recorder) -> None:
    async def failed(*_args, **_kwargs):
        return False, "messenger_provider_unreachable"

    monkeypatch.setattr(worker.messenger_ingress, "deliver", failed)
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant({}, payload)
    assert result == "failed"
    assert recorder.settled[0][1] == "failed"


@pytest.mark.asyncio
async def test_the_job_is_registered_on_the_llm_queue() -> None:
    """The webhook stages to `q:llm`; a job missing from this list would sit there forever."""
    from app.services import queue

    assert worker.run_messenger_assistant in worker.WorkerSettings.functions
    assert worker.WorkerSettings.queue_name == queue.QUEUE_LLM
    assert worker.run_messenger_assistant.__name__ == queue.JOB_MESSENGER_ASSISTANT
