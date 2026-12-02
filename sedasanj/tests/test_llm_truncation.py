"""A model that runs out of output room must cost one retry, not the call.

The production symptom was «پاسخ هوش مصنوعی برنمی‌گردد»: an answer that reached the token
cap was raised as an unfixable provider error, the chain refused to fall back, and the
assistant replaced everything it had streamed with an error banner.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

import httpx
import pytest

from app.config import Settings
from app.services.provider_chat import ChatStream, chat_message
from app.services.provider_errors import ProviderError
from worker_llm.client import TRUNCATION_RETRY_CAP, LlamaClient, VoiceSanjChatClient


def _client(handler: object, **updates: object) -> LlamaClient:
    settings = Settings(environment="development").model_copy(
        update={
            "llama_server_urls": "http://llm.test",
            "llm_client": "llama",
            "active_ai_provider": "aiservice",
            "llm_max_tokens": 256,
            **updates,
        }
    )
    client = LlamaClient(settings)
    client._client = httpx.AsyncClient(  # type: ignore[assignment]
        transport=httpx.MockTransport(handler)  # type: ignore[arg-type]
    )
    return client


def _capped() -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": "نیمهٔ پاسخ"},
                }
            ]
        },
    )


def _complete(text: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={"choices": [{"finish_reason": "stop", "message": {"content": text}}]},
    )


@pytest.mark.asyncio
async def test_a_capped_answer_is_retried_with_more_room() -> None:
    budgets: list[int] = []

    async def _capped_or_complete(request: httpx.Request) -> httpx.Response:
        budgets.append(json.loads(request.content)["max_tokens"])
        return _capped() if len(budgets) == 1 else _complete("پاسخ کامل")

    client = _client(_capped_or_complete)
    try:
        assert await client.complete("system", "user", json_object=False) == "پاسخ کامل"
    finally:
        await client.close()
    assert budgets == [256, 512]


@pytest.mark.asyncio
async def test_a_second_cut_keeps_its_text_and_stops() -> None:
    client = _client(lambda _: _capped())
    try:
        with pytest.raises(ProviderError) as raised:
            await client.complete("system", "user", json_object=False)
    finally:
        await client.close()
    assert raised.value.stop_reason == "length"
    assert raised.value.partial == "نیمهٔ پاسخ"
    assert TRUNCATION_RETRY_CAP > 256


@pytest.mark.asyncio
async def test_a_tool_plan_cut_by_the_cap_is_retried() -> None:
    budgets: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        budgets.append(json.loads(request.content)["max_tokens"])
        if len(budgets) == 1:
            return _capped()
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "tool_calls",
                        "message": {
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call-1",
                                    "type": "function",
                                    "function": {"name": "search_calls", "arguments": "{}"},
                                }
                            ],
                        },
                    }
                ]
            },
        )

    client = _client(handler)
    try:
        message = await client.complete_with_tools("system", "user", [], model="m")
    finally:
        await client.close()
    assert budgets == [256, 512]
    assert message["tool_calls"][0]["function"]["name"] == "search_calls"


def test_a_capped_stream_keeps_the_text_it_already_sent() -> None:
    state = ChatStream()
    assert state.feed("", json.dumps({"choices": [{"delta": {"content": "سلام "}}]})) == "سلام "
    with pytest.raises(ProviderError) as raised:
        state.feed(
            "",
            json.dumps({"choices": [{"delta": {"content": "دنیا"}, "finish_reason": "length"}]}),
        )
    assert raised.value.stop_reason == "length"
    assert raised.value.partial == "سلام دنیا"


def test_a_capped_completion_keeps_the_text_it_returned() -> None:
    with pytest.raises(ProviderError) as raised:
        chat_message({"choices": [{"finish_reason": "length", "message": {"content": "نیمه"}}]})
    assert raised.value.partial == "نیمه"


def test_the_assistant_shows_a_cut_answer_instead_of_an_error() -> None:
    from app.routers.assistant import TRUNCATION_NOTICE, _assistant_error

    cut = ProviderError(
        "llm_provider_response", "cut", retryable=False, stop_reason="length", partial="نیمهٔ پاسخ"
    )
    assert _assistant_error(cut) == "نیمهٔ پاسخ" + TRUNCATION_NOTICE
    # Nothing arrived to keep: the generic, actionable message stays.
    empty = ProviderError(
        "llm_provider_response", "cut", retryable=False, stop_reason="length", partial="  "
    )
    assert "دوباره تلاش کنید" in _assistant_error(empty)
    # A cut that is *not* a length stop is still an outage and must say so.
    outage = ProviderError("llm_provider_unavailable", "down", retryable=True)
    assert "دوباره تلاش کنید" in _assistant_error(outage)


@pytest.mark.asyncio
async def test_a_single_server_still_gets_room_to_escalate() -> None:
    """One URL used to mean one try: a cut answer could never be retried wider."""
    budgets: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        budgets.append(json.loads(request.content)["max_tokens"])
        return _capped() if len(budgets) == 1 else _complete("پاسخ کامل")

    client = _client(handler)
    try:
        assert client._urls == ["http://llm.test"]
        assert await client.complete("system", "user", json_object=False) == "پاسخ کامل"
    finally:
        await client.close()
    assert budgets == [256, 512]


@pytest.mark.asyncio
async def test_the_synchronous_gateway_also_retries_a_cap() -> None:
    """VoiceSanj's sync route answers with a plain message body, not through ``chat_message``."""
    settings = Settings(environment="development").model_copy(
        update={
            "llm_client": "voicesanj",
            "voicesanj_base_url": "https://aiservice.test",
            "voicesanj_api_key": "arbitrary-test-key",
            "aiservice_chat_path": "/v1/chat/completions",
            "llm_max_tokens": 256,
        }
    )
    budgets: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        budgets.append(body["max_tokens"])
        if len(budgets) == 1:
            return _capped()
        return _complete("پاسخ کامل")

    client = VoiceSanjChatClient(settings, purpose="chat")
    client._client = httpx.AsyncClient(  # type: ignore[assignment]
        transport=httpx.MockTransport(handler)  # type: ignore[arg-type]
    )
    client._record_usage = AsyncMock()  # type: ignore[attr-defined]
    try:
        assert await client.complete("system", "user", json_object=False) == "پاسخ کامل"
    finally:
        await client.close()
    assert budgets == [256, 512]


def _durable_client(budgets: list[int], *, finish_reasons: list[str | None]) -> VoiceSanjChatClient:
    """A durable chat client whose provider caps the answer on the first task only.

    ``finish_reasons`` is consumed one entry per result fetch: a ``length`` entry answers the
    task as succeeded with a cut body (the production shape), ``None`` answers a full body.
    """
    state = {"task": 0, "seen": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/v1/chat/tasks":
            state["task"] += 1
            budgets.append(json.loads(request.content)["max_tokens"])
            return httpx.Response(202, json={"task_id": f"task-{state['task']}"})
        if path.startswith("/v1/tasks/") and path.endswith("/result"):
            index = state["seen"]
            reason = finish_reasons[index] if index < len(finish_reasons) else finish_reasons[-1]
            state["seen"] += 1
            return httpx.Response(
                200,
                json={
                    "model": "m",
                    "usage": {"completion_tokens": 3},
                    "choices": [
                        {
                            "finish_reason": reason or "stop",
                            "message": {
                                "content": "پاسخ ناقص" if reason == "length" else "پاسخ کامل"
                            },
                        }
                    ],
                },
            )
        return httpx.Response(200, json={"status": "succeeded"})

    settings = Settings(environment="development").model_copy(
        update={
            "llm_client": "voicesanj",
            "voicesanj_base_url": "https://aiservice.test",
            "voicesanj_api_key": "arbitrary-test-key",
            "aiservice_chat_path": "/v1/chat/tasks",
            "llm_max_tokens": 256,
            "voicesanj_poll_interval_seconds": 0.01,
        }
    )
    client = VoiceSanjChatClient(settings, purpose="analysis")
    client._client = httpx.AsyncClient(  # type: ignore[assignment]
        transport=httpx.MockTransport(handler)  # type: ignore[arg-type]
    )
    client._record_usage = AsyncMock()  # type: ignore[attr-defined]
    return client


@pytest.mark.asyncio
async def test_a_truncated_durable_task_is_resubmitted_with_more_room() -> None:
    """A durable task that answers ``finish_reason=length`` used to pass as a success."""
    budgets: list[int] = []
    client = _durable_client(budgets, finish_reasons=["length", None])
    try:
        assert await client.complete("system", "user") == "پاسخ کامل"
    finally:
        await client.close()
    assert budgets == [256, 512]


@pytest.mark.asyncio
async def test_a_durable_task_cut_at_the_ceiling_fails_with_the_rule() -> None:
    client = _durable_client([], finish_reasons=["length", "length", "length", "length"])
    try:
        with pytest.raises(ProviderError) as raised:
            await client.complete("system", "user")
    finally:
        await client.close()
    assert raised.value.stop_reason == "length"
    assert raised.value.partial == "پاسخ ناقص"
    assert "سقف توکن خروجی" in raised.value.detail


def test_a_long_waiter_outlives_every_policy() -> None:
    """The reconciler's grace window has to cover the longest wait any policy writes.

    ``MAX_RETRY_WAIT`` decides which waits are "the retry working as designed" and which
    are a schedule no code writes. If a policy's own longest delay could exceed it, a
    healthy retry would be re-armed by every sweep and counted as a stuck call.
    """
    from datetime import timedelta

    from app.services import maintenance, pipeline

    assert pipeline.longest_policy_wait() < maintenance.MAX_RETRY_WAIT
    # Every policy's last attempt must fit: a notify job can wait ~27 min at eight attempts.
    for attempts, base, factor in pipeline.RETRY_POLICY.values():
        furthest = timedelta(seconds=base * factor ** (attempts - 1) * pipeline.BACKOFF_JITTER[-1])
        assert furthest < maintenance.MAX_RETRY_WAIT
