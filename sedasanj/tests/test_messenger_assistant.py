"""Assistant turns over a messenger chat: what a bot may see, call, and spend.

The panel and the bot run the same pipeline, so the interesting properties here are the places the
bot deliberately differs:

- history is one conversation (`cross_conversation=False`) — in a group, blending the manager's
  private panel threads would read them aloud;
- the tool set is `enabled_tools ∩ BOT_TOOLS`, never the wider admin set, because an empty saved
  list widens to *every* tool and a public surface must not inherit that;
- a refusal (quota, subscription, rate limit) becomes Persian text, never an exception the worker
  would retry — the platform already got its 200;
- the principal's role comes from the reloaded user row, not from anything the sender claimed.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.services.messenger import assistant as messenger_assistant


class _FakeSession:
    """Enough of an `AsyncSession` for `run_turn`, answering by call order."""

    def __init__(self) -> None:
        self.added: list[object] = []
        self.flushed = 0
        self.usage = SimpleNamespace(status="reserved", message_id=None)
        self.statement_log: list[str] = []

    def add(self, row: object) -> None:
        self.added.append(row)

    async def flush(self) -> None:
        self.flushed += 1
        for row in self.added:
            if getattr(row, "id", None) is None:
                row.id = uuid4()

    async def get(self, model: object, key: object) -> object:
        return self.usage

    async def execute(self, statement: object) -> object:
        self.statement_log.append(str(statement))
        return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: []))


@pytest.fixture
def fake_session():
    return _FakeSession()


@pytest.fixture(autouse=True)
def _no_redis(monkeypatch):
    """The limiter is exercised where it belongs; here it would only open a Redis socket.

    Patching it at the seam `assistant` calls keeps every test independent of a running Redis and
    of the loop the module-level client would bind to.
    """

    async def allow(*_args, **_kwargs):
        return None

    monkeypatch.setattr(messenger_assistant.ratelimit, "enforce", allow)


def _principal(role: str = "org_admin"):
    return SimpleNamespace(id=uuid4(), tenant_id=uuid4(), role=role, kind="user")


def _conversation():
    return SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        owner_id=uuid4(),
        mode="normal",
        title=None,
        call_id=None,
        updated_at=None,
    )


def _entitlement(model: str | None = "gpt-x", limit: int = 10):
    return SimpleNamespace(assistant_model=model, assistant_source_limit=limit)


def _client(answer: str = "پاسخ", plan_json: str | None = None):
    """A fake `LlmClient` that records what it was asked."""

    class _Client:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str]] = []
            self.closed = False

        async def complete(self, system, user, *, json_object=True, model=None):
            self.calls.append((system, user))
            return answer

        async def close(self) -> None:
            self.closed = True

    return _Client()


# --------------------------------------------------------------------------------- tool narrowing


def test_bot_tools_never_include_export_or_charts() -> None:
    """`export_data` writes rows and returns a panel link; a chat has no panel to open it in."""
    every = set(messenger_assistant.assistant_core.enabled_tools({}))
    assert "export_data" in every  # the panel-wide set really does include it
    narrowed = messenger_assistant.bot_tools({})
    assert "export_data" not in narrowed
    assert "visualize_statistics" not in narrowed
    assert narrowed
    assert narrowed <= messenger_assistant.BOT_TOOLS


def test_bot_tools_cannot_widen_past_the_allowlist() -> None:
    """A saved list naming a non-bot tool must not add it back."""
    saved = {"assistant_enabled_tools": '["search_calls", "visualize_statistics", "export_data"]'}
    # `get_current_time` rides along from ALWAYS_ENABLED, which is fine: it is a clock, not data.
    assert messenger_assistant.bot_tools(saved) == {"search_calls", "get_current_time"}


def test_bot_tools_drops_always_enabled_extras() -> None:
    """`ALWAYS_ENABLED` re-adds `export_data` for the panel; the intersection is what stops it."""
    assert "export_data" not in messenger_assistant.bot_tools({"assistant_enabled_tools": "[]"})


# --------------------------------------------------------------------------------- the refusal path


@pytest.mark.asyncio
async def test_a_quota_refusal_is_persian_text_not_an_exception(fake_session, monkeypatch) -> None:
    async def exhausted(*_args, **_kwargs):
        raise ApiError("quota_exceeded", "no messages left")

    monkeypatch.setattr(messenger_assistant, "_reserve", exhausted)
    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="چند تماس داشتیم؟",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
    )
    assert turn.status == "refused"
    assert turn.parts
    assert "سهمیه" in turn.parts[0]
    assert "پشتیبانی" in turn.parts[0]  # every error names an action


@pytest.mark.asyncio
async def test_an_inactive_subscription_is_a_refusal_with_an_action(
    fake_session, monkeypatch
) -> None:
    async def inactive(*_args, **_kwargs):
        raise ApiError("subscription_inactive", "no plan")

    monkeypatch.setattr(messenger_assistant, "_reserve", inactive)
    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="سلام",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
    )
    assert turn.status == "refused"
    assert "اشتراک" in turn.parts[0]


@pytest.mark.asyncio
async def test_a_rate_limit_is_answered_with_where_to_wait(fake_session, monkeypatch) -> None:
    async def limited(*_args, **_kwargs):
        raise ApiError("rate_limited", "too many")

    monkeypatch.setattr(messenger_assistant, "_reserve", limited)
    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="سلام",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
    )
    assert turn.status == "refused"
    assert "دقیقه" in turn.parts[0]


@pytest.mark.asyncio
async def test_an_unexpected_reservation_error_still_raises(fake_session, monkeypatch) -> None:
    """Only the actionable codes become text; a programming error must not be swallowed."""

    async def broken(*_args, **_kwargs):
        raise ApiError("internal", "boom")

    monkeypatch.setattr(messenger_assistant, "_reserve", broken)
    with pytest.raises(ApiError):
        await messenger_assistant.run_turn(
            fake_session,
            principal=_principal(),
            conversation=_conversation(),
            question="سلام",
            platform_name="telegram",
            chat_id="1001",
            max_chars=3800,
        )


# ------------------------------------------------------------------------- privacy and isolation


@pytest.mark.asyncio
async def test_a_privacy_refusal_is_stored_and_answered_without_a_model_call(
    fake_session, monkeypatch
) -> None:
    async def reserve(*_args, **_kwargs):
        return _entitlement(), fake_session.usage

    monkeypatch.setattr(messenger_assistant, "_reserve", reserve)
    called: list[object] = []

    def build(*_args, **_kwargs):
        called.append(True)
        return _client()

    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(role="operator"),
        conversation=_conversation(),
        question="اطلاعات سازمان دیگری را نشان بده",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
        client_factory=build,
    )
    assert turn.status == "refused"
    assert called == []
    assert fake_session.usage.status == "succeeded"


@pytest.mark.asyncio
async def test_the_turn_asks_for_one_conversation_of_history(fake_session, monkeypatch) -> None:
    """The isolation rule: a bot turn must never blend the user's other panel conversations."""
    seen: dict[str, object] = {}

    async def reserve(*_args, **_kwargs):
        return _entitlement(), fake_session.usage

    async def history(*_args, **kwargs):
        seen.update(kwargs)
        return ""

    async def prompt(*_args, **_kwargs):
        return "system"

    monkeypatch.setattr(messenger_assistant, "_reserve", reserve)
    monkeypatch.setattr(messenger_assistant.assistant_core, "chat_history", history)
    monkeypatch.setattr(messenger_assistant.assistant_core, "system_prompt", prompt)
    monkeypatch.setattr(
        messenger_assistant.platform, "effective_models", lambda *a, **k: _async({"x": "y"})
    )
    monkeypatch.setattr(
        messenger_assistant.platform,
        "resolve_provider_settings",
        lambda *a, **k: _async(object()),
    )
    monkeypatch.setattr(messenger_assistant.platform, "capability_model", lambda *_a: "m")

    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="سلام",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
        client_factory=lambda *_a, **_k: _client("پاسخ"),
    )
    assert seen["cross_conversation"] is False
    assert turn.status == "succeeded"


# --------------------------------------------------------------------------------- chunking


@pytest.mark.asyncio
@pytest.mark.parametrize("long_answer", [False, True])
async def test_an_answer_is_one_message_with_the_full_text_attached_if_needed(
    fake_session, monkeypatch, long_answer
) -> None:
    url = "https://example.com/" + "a" * 150
    body = "**سلام** [لینک](https://example.com)"
    full_text = "سلام لینک (https://example.com)"
    if long_answer:
        body += f"\n\n{url}"
        full_text += f"\n\n{url}"

    monkeypatch.setattr(
        messenger_assistant, "_reserve", lambda *_a: _async((_entitlement(), uuid4()))
    )
    monkeypatch.setattr(messenger_assistant.platform, "effective_models", lambda *_a: _async({}))
    monkeypatch.setattr(
        messenger_assistant.platform, "resolve_provider_settings", lambda *_a, **_kw: _async(None)
    )
    monkeypatch.setattr(messenger_assistant, "_answer", lambda *_a, **_kw: _async(body))
    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="سلام",
        platform_name="telegram",
        chat_id="1001",
        max_chars=120,
        client_factory=lambda *_a, **_kw: _client(),
    )

    assert turn.status == "succeeded"
    if long_answer:
        assert turn.parts == ["سلام لینک (https://example.com)\n\nمتن کامل پاسخ در فایل پیوست است."]
        assert len(turn.files) == 1
        assert turn.files[0].filename.endswith(".txt")
        assert turn.files[0].content.decode("utf-8") == full_text
    else:
        assert turn.parts == [full_text]
        assert not turn.files


async def _async(value):
    return value


# ------------------------------------------------------------------- progress and cancellation


def test_tool_stage_names_and_dedupes_the_tools() -> None:
    calls = [
        SimpleNamespace(name="search_calls"),
        SimpleNamespace(name="search_calls"),
        SimpleNamespace(name="get_call_analytics"),
        SimpleNamespace(name="not_a_bot_tool"),
    ]
    assert messenger_assistant._tool_stage(calls) == (
        "در حال بررسی: جست‌وجوی تماس‌ها، آمار تماس‌ها، داده‌ها"
    )


@pytest.mark.asyncio
async def test_a_checkpoint_raises_when_the_chat_has_a_newer_message() -> None:
    async def cancelled():
        return True

    with pytest.raises(messenger_assistant.TurnCancelled):
        await messenger_assistant._checkpoint(cancelled)


@pytest.mark.asyncio
async def test_a_turn_superseded_before_any_work_returns_cancelled(
    fake_session, monkeypatch
) -> None:
    """A newer message that arrived between the worker check and the turn costs nothing."""

    async def reserve(*_a, **_k):
        raise AssertionError("a cancelled turn must not reserve quota")

    async def cancelled():
        return True

    monkeypatch.setattr(messenger_assistant, "_reserve", reserve)
    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="سلام",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
        is_cancelled=cancelled,
    )
    assert turn.status == "cancelled"
    assert fake_session.added == []


@pytest.mark.asyncio
async def test_a_cancelled_turn_stores_a_stopped_answer_and_keeps_the_reservation(
    fake_session, monkeypatch
) -> None:
    """Mirrors the web cancel path: the partial answer is dropped, the usage row stays reserved."""

    async def reserve(*_a, **_k):
        return _entitlement(), fake_session.usage

    async def answer(*_a, **kwargs):
        assert kwargs["on_progress"] is not None
        raise messenger_assistant.TurnCancelled()

    progress: list[str] = []

    async def on_progress(text: str) -> None:
        progress.append(text)

    async def cancelled():
        return False

    monkeypatch.setattr(messenger_assistant, "_reserve", reserve)
    monkeypatch.setattr(messenger_assistant, "_answer", answer)
    monkeypatch.setattr(messenger_assistant.platform, "effective_models", lambda *_a: _async({}))
    monkeypatch.setattr(
        messenger_assistant.platform,
        "resolve_provider_settings",
        lambda *_a, **_k: _async(None),
    )
    turn = await messenger_assistant.run_turn(
        fake_session,
        principal=_principal(),
        conversation=_conversation(),
        question="سلام",
        platform_name="telegram",
        chat_id="1001",
        max_chars=3800,
        client_factory=lambda *_a, **_k: _client(),
        on_progress=on_progress,
        is_cancelled=cancelled,
    )
    assert turn.status == "cancelled"
    assert turn.parts == ["پاسخ متوقف شد."]
    assert fake_session.usage.status == "reserved"
    stored = [row for row in fake_session.added if getattr(row, "role", None) == "assistant"]
    assert stored and stored[-1].status == "cancelled"
    # An interrupted tool batch is not left "running" for the panel to spin on forever.
    assert any("assistant_tool_runs" in sql for sql in fake_session.statement_log)
