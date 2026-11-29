"""History scoping: the panel blends conversations, a bot must not.

`_chat_history` deliberately reads a user's *other* conversations so the panel feels continuous. In
a group chat that would surface a manager's private panel conversations to bystanders, so the bot
path passes `cross_conversation=False` and must see exactly one thread.

The two tests below run the same fake session through both settings, so a regression that quietly
ignores the flag fails here rather than in production.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.services import assistant_agent, assistant_core

ACTIVE_LABEL = "گفتگوی فعال"
OTHER_LABEL = "گفتگوی پیشین"


class _Result:
    """Stands in for SQLAlchemy's `Result`, for one query at a time.

    The real code consumes different shapes in turn — `.scalars()` for ORM or column queries and
    `.mappings()` for the joined history query. A `_Result` hands back whatever rows it was built
    with, so the fake never has to guess.
    """

    def __init__(self, rows: list) -> None:
        self._rows = rows

    def scalars(self):
        return self

    def mappings(self):
        return self

    def all(self):
        return self._rows


class _Session:
    """Replays a fixed, ordered list of results.

    Query *count* and *order* are part of what is under test: the bot path must issue exactly two
    reads (conversation, messages) and must never run the conversation-listing query at all. An
    unexpected extra query raises `AssertionError` instead of quietly returning the wrong shape.
    """

    def __init__(self, conversation, results: list[_Result] | None = None) -> None:
        self.conversation = conversation
        self._results = list(results or [])
        self.statements: list[str] = []

    async def get(self, model, key):
        self.statements.append("get")
        return self.conversation

    async def execute(self, statement):
        self.statements.append(str(statement))
        if not self._results:
            raise AssertionError(f"unexpected extra query: {self.statements[-1][:200]}")
        return self._results.pop(0)

    @property
    def exhausted(self) -> bool:
        return not self._results


def _conversation(**overrides):
    defaults = {
        "tenant_id": None,
        "owner_id": None,
        "mode": "normal",
        "title": "گفتگوی تلگرام",
    }
    defaults.update(overrides)
    return SimpleNamespace(id=uuid4(), **defaults)


@pytest.mark.asyncio
async def test_the_bot_sees_only_its_own_conversation() -> None:
    """`cross_conversation=False` must issue no conversation-listing query at all."""
    tenant_id, owner_id = uuid4(), uuid4()
    chat = _conversation(tenant_id=tenant_id, owner_id=owner_id)
    messages = [
        SimpleNamespace(role="user", content="پرسش قبلی"),
        SimpleNamespace(role="assistant", content="پاسخ قبلی"),
    ]
    session = _Session(chat, [_Result(messages)])

    history = await assistant_core.chat_history(
        session, tenant_id, owner_id, chat.id, "پرسش تازه", cross_conversation=False
    )

    assert "پرسش قبلی" in history and "پاسخ قبلی" in history
    assert OTHER_LABEL not in history
    assert history.startswith(f"[{ACTIVE_LABEL}: گفتگوی تلگرام]")
    # Exactly one query past the conversation lookup, and it was the message read.
    assert len(session.statements) == 2 and session.exhausted


@pytest.mark.asyncio
async def test_the_panel_still_blends_previous_conversations() -> None:
    """The default is unchanged: the panel's continuity behaviour must survive this refactor.

    The blended path is four queries — list conversations, full-text related ids, a second lookup
    for ids it had not seen, then one joined history read. Replaying all four proves the default
    still takes that path.
    """
    tenant_id, owner_id = uuid4(), uuid4()
    active = _conversation(tenant_id=tenant_id, owner_id=owner_id, title="گفتگوی امروز")
    previous = _conversation(tenant_id=tenant_id, owner_id=owner_id, title="گفتگوی دیروز")
    session = _Session(
        active,
        [
            _Result([active, previous]),  # conversations for this owner
            _Result([]),  # full-text matches beyond that list: none
            _Result(  # the joined history read
                [
                    {
                        "conversation_id": active.id,
                        "role": "user",
                        "content": "امروز",
                        "created_at": None,
                        "ordinal": 2,
                    },
                    {
                        "conversation_id": previous.id,
                        "role": "user",
                        "content": "دیروز",
                        "created_at": None,
                        "ordinal": 1,
                    },
                ]
            ),
        ],
    )

    history = await assistant_core.chat_history(
        session, tenant_id, owner_id, active.id, "پرسش", cross_conversation=True
    )

    assert "امروز" in history and "دیروز" in history
    assert f"[{ACTIVE_LABEL}: گفتگوی امروز]" in history
    assert f"[{OTHER_LABEL}: گفتگوی دیروز]" in history
    assert session.exhausted


@pytest.mark.asyncio
async def test_a_conversation_belonging_to_someone_else_is_not_found() -> None:
    tenant_id, owner_id = uuid4(), uuid4()
    foreign = _conversation(tenant_id=tenant_id, owner_id=uuid4())
    session = _Session(foreign)

    with pytest.raises(ApiError) as caught:
        await assistant_core.conversation(session, foreign.id, tenant_id, owner_id)
    assert caught.value.code == "not_found"
    # The rejection happens before any message is read.
    assert session.statements == ["get"]


def test_tool_grouping_puts_every_write_in_its_own_batch() -> None:
    """A read can share a batch; a write never can, so an export cannot race a search."""
    calls = [
        assistant_agent.PlannedToolCall(str(index), name, {})
        for index, name in enumerate(
            ("search_calls", "get_call_analysis", "export_data", "search_knowledge")
        )
    ]
    batches = assistant_core.planned_tool_batches(calls, {"assistant_parallel_tools": "2"})

    assert [[call.id for call in batch] for batch in batches] == [["0", "1"], ["2"], ["3"]]


def test_duplicate_tool_calls_collapse() -> None:
    same = {"query": "سلام"}
    calls = [
        assistant_agent.PlannedToolCall("a", "search_calls", dict(same)),
        assistant_agent.PlannedToolCall("b", "search_calls", dict(same)),
    ]
    batches = assistant_core.planned_tool_batches(calls, {"assistant_parallel_tools": "2"})

    assert [[call.id for call in batch] for batch in batches] == [["a"]]
