"""The `run_messenger_assistant` job: where a turn is allowed to happen, and what settles it.

The webhook answers 200 before this job ever runs, so every path here must end in a settled ledger
row and, when there is someone to talk to, a retired chat — never a raised exception. ARQ would
retry a raise, and the user would receive the same reply twice with no idempotency key to stop it.

The payload is also treated as a hint: the link and the user are re-read, so a chat unlinked while
the job sat in the queue is not answered.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from worker_llm import main as worker

_CTX = {"redis": object()}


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
        "received_at": datetime.now(UTC).isoformat(),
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
        self.progress = _Progress()
        # Filled from the payload by the test that calls the job, so the fake user row belongs to
        # the same tenant the job was handed — the check this fake would otherwise trip.
        self.tenant_id: object = None


class _Turns:
    """The Redis turn registry, reduced to one flag a test can flip."""

    superseded_value = False

    def __init__(self, *_args, **_kwargs) -> None:
        self.registered = 0

    async def register(self) -> None:
        self.registered += 1

    async def superseded(self) -> bool:
        return type(self).superseded_value


class _Progress:
    def __init__(self) -> None:
        self.started: list[str] = []
        self.updated: list[str] = []
        self.finished: list[str] = []
        self.replaced: list[str] = []
        self.replace_ok = False

    async def start(self, text: str) -> None:
        self.started.append(text)

    async def update(self, text: str) -> None:
        self.updated.append(text)

    async def finish(self, text: str) -> None:
        self.finished.append(text)

    async def try_replace(self, text: str) -> bool:
        self.replaced.append(text)
        return self.replace_ok


@pytest.fixture
def recorder(monkeypatch):
    rec = _Recorder()
    _Turns.superseded_value = False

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
    monkeypatch.setattr(worker, "ChatTurns", _Turns)
    monkeypatch.setattr(worker.messenger_progress, "progress_for", lambda *_a, **_k: rec.progress)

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
        if kwargs.get("on_progress") is not None:
            await kwargs["on_progress"]("در حال تحلیل سؤال…")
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
    result = await worker.run_messenger_assistant(_CTX, _payload())
    assert result == "unlinked"
    assert recorder.settled and recorder.settled[0][1] == "ignored"
    assert recorder.delivered == []
    assert recorder.turns == []


@pytest.mark.asyncio
async def test_an_older_message_yields_to_a_newer_one_without_working(recorder) -> None:
    """The newest message wins before any model call or status message, not after."""
    _Turns.superseded_value = True
    result = await worker.run_messenger_assistant(_CTX, _payload())
    assert result == "superseded"
    assert [status for _ledger, status in recorder.settled] == ["ignored"]
    assert recorder.turns == []
    assert recorder.progress.started == []
    assert recorder.delivered == []


@pytest.mark.asyncio
async def test_a_linked_chat_gets_one_turn_and_a_settled_row(recorder) -> None:
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant(_CTX, payload)
    assert result == "succeeded"
    assert len(recorder.turns) == 1
    assert recorder.turns[0]["question"] == payload["text"]
    # The ledger records the outcome of the update, not the model's word for it.
    assert recorder.settled[0][1] == "answered"
    assert recorder.progress.started == ["در حال بررسی درخواست…"]
    assert recorder.progress.updated == ["در حال تحلیل سؤال…"]
    assert recorder.progress.finished == ["پاسخ آماده شد؛ در ادامه ارسال می‌شود."]
    assert [parts for _target, parts, _files in recorder.delivered] == [["پاسخ"]]


@pytest.mark.asyncio
async def test_a_busy_tenant_database_is_answered_and_settled(recorder, monkeypatch) -> None:
    """A pool timeout must become a Persian reply, not an ARQ retry that answers twice."""
    from app.db import TenantDatabaseUnavailable

    class _Busy:
        async def __aenter__(self):
            raise TenantDatabaseUnavailable(uuid4(), "capacity")

        async def __aexit__(self, *exc):
            return False

    monkeypatch.setattr(worker, "session_scope", lambda *_a, **_k: _Busy())
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant(_CTX, payload)
    assert result == "busy"
    assert [status for _ledger, status in recorder.settled] == ["failed"]
    assert recorder.progress.finished and "دوباره بفرستید" in recorder.progress.finished[0]
    assert recorder.delivered == []


@pytest.mark.asyncio
async def test_a_short_answer_replaces_the_status_message(recorder) -> None:
    """One part and no file: the status bubble becomes the answer, so no second message."""
    recorder.progress.replace_ok = True
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant(_CTX, payload)
    assert result == "succeeded"
    assert recorder.progress.replaced == ["پاسخ"]
    assert recorder.delivered == []
    assert recorder.settled[0][1] == "answered"


@pytest.mark.asyncio
async def test_a_cancelled_turn_settles_as_cancelled_and_does_not_deliver(
    recorder, monkeypatch
) -> None:
    from app.services.messenger.assistant import BotTurn

    async def cancelled(*_args, **_kwargs):
        return BotTurn(parts=["پاسخ متوقف شد."], status="cancelled")

    monkeypatch.setattr(worker.messenger_assistant, "run_turn", cancelled)
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant(_CTX, payload)
    assert result == "cancelled"
    assert recorder.settled[0][1] == "cancelled"
    assert recorder.progress.finished == ["پاسخ قبلی متوقف شد؛ سؤال جدید در حال بررسی است."]
    assert recorder.delivered == []


@pytest.mark.asyncio
async def test_an_early_cancel_does_not_claim_an_answer_was_stopped(recorder, monkeypatch) -> None:
    from app.services.messenger.assistant import BotTurn

    async def cancelled(*_args, **_kwargs):
        return BotTurn(parts=[], status="cancelled")

    monkeypatch.setattr(worker.messenger_assistant, "run_turn", cancelled)
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant(_CTX, payload)
    assert result == "cancelled"
    assert recorder.progress.finished == ["پیام جدیدتری رسید؛ این درخواست کنار گذاشته شد."]


@pytest.mark.asyncio
async def test_a_failed_delivery_settles_as_failed(monkeypatch, recorder) -> None:
    async def failed(*_args, **_kwargs):
        return False, "messenger_provider_unreachable"

    monkeypatch.setattr(worker.messenger_ingress, "deliver", failed)
    payload = _payload()
    recorder.tenant_id = UUID(payload["tenant_id"])
    result = await worker.run_messenger_assistant(_CTX, payload)
    assert result == "failed"
    assert recorder.settled[0][1] == "failed"


@pytest.mark.asyncio
async def test_the_job_is_registered_on_the_llm_queue() -> None:
    """The webhook stages to `q:llm`; a job missing from this list would sit there forever."""
    from app.services import queue

    assert worker.run_messenger_assistant in worker.WorkerSettings.functions
    assert worker.WorkerSettings.queue_name == queue.QUEUE_LLM
    assert worker.run_messenger_assistant.__name__ == queue.JOB_MESSENGER_ASSISTANT
