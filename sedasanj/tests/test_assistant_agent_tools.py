import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.routers import assistant
from app.schemas import AssistantMessageAttachments
from app.services import assistant_agent, assistant_tools
from app.services.provider_errors import ProviderError
from worker_llm.client import LlmClient


class FakeClient(LlmClient):
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload

    async def complete(
        self,
        system: str,
        user: str,
        *,
        json_object: bool = True,
        model: str | None = None,
    ) -> str:
        assert system
        assert "ابزارهای در دسترس" in user
        assert json_object
        assert model == "chat-model"
        return json.dumps(self.payload, ensure_ascii=False)


class FakeTitleClient:
    async def complete(self, *args, **kwargs) -> str:
        return "«بررسی عملکرد اپراتور فروش»\nتوضیح اضافه"


@pytest.mark.asyncio
async def test_agent_can_answer_without_a_tool() -> None:
    plan = await assistant_agent.plan(
        FakeClient({"answer": "سلام، چطور می‌توانم کمک کنم؟", "tool_calls": []}),
        "system",
        "سلام",
        "",
        model="chat-model",
    )
    assert plan.answer == "سلام، چطور می‌توانم کمک کنم؟"
    assert plan.tool_calls == []


@pytest.mark.asyncio
async def test_conversation_title_is_generated_and_sanitized() -> None:
    title = await assistant._generate_conversation_title(
        FakeTitleClient(), "chat-model", "عملکرد اپراتور را بررسی کن", "پاسخ"
    )

    assert title == "بررسی عملکرد اپراتور فروش"


@pytest.mark.asyncio
async def test_agent_validates_tool_arguments() -> None:
    plan = await assistant_agent.plan(
        FakeClient(
            {
                "answer": None,
                "tool_calls": [{"name": "get_call_analytics", "arguments": {"status": "complete"}}],
            }
        ),
        "system",
        "چند تماس داشتم؟",
        "",
        model="chat-model",
    )
    assert plan.tool_calls[0].name == "get_call_analytics"


@pytest.mark.asyncio
async def test_agent_rejects_disabled_tool() -> None:
    with pytest.raises(ValueError, match="disabled"):
        await assistant_agent.plan(
            FakeClient(
                {
                    "answer": None,
                    "tool_calls": [{"name": "search_calls", "arguments": {}}],
                }
            ),
            "system",
            "تماس‌ها را پیدا کن",
            "",
            model="chat-model",
            enabled={"get_call_analytics"},
        )


def test_tool_schemas_never_expose_security_scope() -> None:
    schemas = assistant_tools.schemas()
    assert len(schemas) == 10
    assert "search_knowledge" in {item["function"]["name"] for item in schemas}
    serialized = json.dumps(schemas)
    assert "tenant_id" not in serialized
    assert "user_id" not in serialized
    assert all(item["type"] == "function" for item in schemas)
    assert "get_current_time" in {item["function"]["name"] for item in schemas}
    chart_schema = next(
        item for item in schemas if item["function"]["name"] == "visualize_statistics"
    )
    assert chart_schema["function"]["parameters"]["properties"]["view"]["enum"] == [
        "call_status",
        "call_trend",
        "operator_performance",
    ]
    assert chart_schema["function"]["parameters"]["properties"]["chart_types"]["maxItems"] == 4
    chart_types = chart_schema["function"]["parameters"]["properties"]["chart_types"]
    assert set(chart_types["items"]["enum"]) == {
        "bar",
        "horizontal_bar",
        "line",
        "area",
        "pie",
        "donut",
        "radar",
        "radial_bar",
        "scatter",
        "composed",
        "treemap",
        "funnel",
    }


def test_current_time_tool_returns_tenant_date_and_time() -> None:
    tool = assistant_tools.TOOL_BY_NAME["get_current_time"]

    class _Session:
        async def get(self, *_args: object) -> SimpleNamespace:
            return SimpleNamespace(timezone="UTC")

    ctx = SimpleNamespace(session=_Session(), principal=SimpleNamespace(tenant_id=uuid4()))
    result = asyncio.run(tool.executor(ctx, assistant_tools.CurrentTimeArguments()))
    instant = datetime.fromisoformat(result["datetime"])
    assert result["timezone"] == "UTC"
    assert instant.utcoffset() == timedelta(0)
    assert result["date"] == instant.date().isoformat()
    assert result["time"] == instant.time().replace(microsecond=0).isoformat()
    assert result["unix_timestamp"] == int(instant.timestamp())


def test_current_time_is_available_with_legacy_explicit_tool_settings() -> None:
    settings = {"assistant_enabled_tools": json.dumps(["get_call_analytics"])}
    assert assistant._enabled_assistant_tools(settings) == {
        "get_current_time",
        "export_data",
        "get_call_analytics",
    }


def test_tool_preview_preserves_chart_payload() -> None:
    charts = [{"id": "status", "type": "donut", "data": []}]
    result = assistant_tools.preview({"total_calls": 3, "charts": charts})
    assert result["charts"] == charts


def test_final_response_only_retains_explicit_tool_backed_sources() -> None:
    selected = uuid4()
    ignored = uuid4()

    answer, call_ids = assistant_agent.final_response(
        f'پاسخ نهایی\n<call-sources>["{selected}", "{ignored}", "{selected}"]</call-sources>',
        {str(selected)},
    )

    assert answer == "پاسخ نهایی"
    assert call_ids == [str(selected)]


def test_final_response_replaces_selected_call_ids_with_call_links() -> None:
    selected = uuid4()

    answer, call_ids = assistant_agent.final_response(
        f'جزئیات تماس {selected} را بررسی کردم.\n<call-sources>["{selected}"]</call-sources>',
        {str(selected)},
    )

    assert answer == f"جزئیات تماس [مشاهده تماس](/calls/{selected}) را بررسی کردم."
    assert call_ids == [str(selected)]


def test_final_response_hides_invalid_or_missing_source_markers() -> None:
    answer, call_ids = assistant_agent.final_response(
        "پاسخ نهایی\n<call-sources>not-json</call-sources>", set()
    )

    assert answer == "پاسخ نهایی"
    assert call_ids == []


def test_result_call_ids_excludes_non_call_items() -> None:
    call_id = uuid4()
    results = [
        (
            assistant_agent.PlannedToolCall("tool-1", "search_calls", {}),
            {"items": [{"call_id": str(call_id)}, {"label": "not a call"}]},
        )
    ]

    assert assistant_agent.result_call_ids(results) == {str(call_id)}


def test_selected_context_overrides_model_tool_scope() -> None:
    operator_id = uuid4()
    start = datetime(2026, 9, 1, tzinfo=UTC)
    end = datetime(2026, 10, 1, tzinfo=UTC)
    plan = assistant_agent.AgentPlan(
        None,
        [
            assistant_agent.PlannedToolCall(
                "tool-1",
                "get_call_analytics",
                {"operator_id": str(uuid4()), "from_date": "2020-01-01T00:00:00Z"},
            )
        ],
    )
    attachments = AssistantMessageAttachments(
        operator_id=operator_id,
        from_date=start,
        to_date=end,
    )

    constrained = assistant._apply_attachment_constraints(plan, attachments)

    assert constrained.tool_calls[0].arguments["operator_id"] == str(operator_id)
    assert constrained.tool_calls[0].arguments["from_date"] == start.isoformat()
    assert constrained.tool_calls[0].arguments["to_date"] == end.isoformat()


def test_attached_tool_names_never_narrow_automatic_selection() -> None:
    settings = {"assistant_enabled_tools": json.dumps(["search_calls", "get_call_analysis"])}
    attachments = AssistantMessageAttachments(tool_names=["get_call_analysis"])

    assert assistant._attachment_tools(settings, attachments) == assistant._enabled_assistant_tools(
        settings
    )


def test_chat_message_output_preserves_attachments() -> None:
    attachments = AssistantMessageAttachments(
        operator_id=uuid4(),
        conversation_ids=[uuid4()],
        from_date=datetime(2026, 9, 1, tzinfo=UTC),
        to_date=datetime(2026, 10, 1, tzinfo=UTC),
        tool_names=["get_call_analysis"],
    )
    payload = attachments.model_dump(mode="json")

    assert AssistantMessageAttachments.model_validate(payload) == attachments


@pytest.mark.asyncio
async def test_operator_mentions_are_rejected_for_non_admin_users() -> None:
    principal = SimpleNamespace(id=uuid4(), role="operator")
    attachments = AssistantMessageAttachments(operator_id=uuid4())

    with pytest.raises(ApiError):
        await assistant._attachment_context(object(), uuid4(), principal.id, principal, attachments)


class SequenceClient(LlmClient):
    def __init__(self, payloads: list[dict[str, object]]) -> None:
        self.payloads = payloads
        self.users: list[str] = []

    async def complete(
        self,
        system: str,
        user: str,
        *,
        json_object: bool = True,
        model: str | None = None,
    ) -> str:
        self.users.append(user)
        return json.dumps(self.payloads.pop(0), ensure_ascii=False)


@pytest.mark.asyncio
async def test_time_only_plan_is_replanned_with_a_data_tool() -> None:
    client = SequenceClient(
        [
            {"answer": None, "tool_calls": [{"name": "get_current_time", "arguments": {}}]},
            {
                "answer": None,
                "tool_calls": [
                    {
                        "name": "get_call_analytics",
                        "arguments": {
                            "from_date": "2026-10-31T00:00:00+03:30",
                            "to_date": "2026-10-31T12:00:00+03:30",
                        },
                    }
                ],
            },
        ]
    )
    plan = await assistant_agent.plan(
        client, "system", "امروز چه خبر؟", "", model="chat-model", mode="structured"
    )
    assert [call.name for call in plan.tool_calls] == ["get_call_analytics"]
    assert assistant_agent.TIME_ONLY_HINT in client.users[1]


def test_clock_uses_the_tenant_timezone_and_day_boundaries() -> None:
    info = assistant_tools.clock("Asia/Tehran", datetime(2026, 10, 31, 9, 0, tzinfo=UTC))
    assert info["timezone"] == "Asia/Tehran"
    assert info["today_from_date"] == "2026-10-31T00:00:00+03:30"
    assert info["yesterday_from_date"] == "2026-10-30T00:00:00+03:30"
    assert assistant_tools.clock("Nope/Zone")["timezone"] == "UTC"


def test_enabled_tools_without_a_data_tool_fall_back_to_all() -> None:
    every = set(assistant_tools.TOOL_BY_NAME)
    assert assistant._enabled_assistant_tools({"assistant_enabled_tools": '["bogus"]'}) == every
    assert assistant._enabled_assistant_tools({}) == every
    chosen = assistant._enabled_assistant_tools({"assistant_enabled_tools": '["search_calls"]'})
    assert chosen == {"search_calls"} | assistant_tools.ALWAYS_ENABLED


class ProseClient(LlmClient):
    """A small local model that ignores the JSON and tool contracts."""

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls = 0

    async def complete(
        self,
        system: str,
        user: str,
        *,
        json_object: bool = True,
        model: str | None = None,
    ) -> str:
        self.calls += 1
        return self.reply


@pytest.mark.asyncio
async def test_structured_plan_treats_plain_prose_as_the_answer() -> None:
    plan = await assistant_agent.plan(
        ProseClient("سلام، چطور کمک کنم؟"),
        "system",
        "سلام",
        "",
        model="chat-model",
        mode="structured",
    )
    assert plan.answer == "سلام، چطور کمک کنم؟"
    assert plan.tool_calls == []


@pytest.mark.asyncio
async def test_structured_plan_with_broken_tool_calls_is_a_clear_error() -> None:
    with pytest.raises(ApiError) as raised:
        await assistant_agent.plan(
            ProseClient('{"answer": null, "tool_calls": [{"name": '),
            "system",
            "آمار تماس‌ها",
            "",
            model="chat-model",
            mode="structured",
        )
    assert raised.value.code == "assistant_tool_plan_invalid"


@pytest.mark.asyncio
async def test_prose_that_claims_a_file_without_calling_the_tool_is_rejected() -> None:
    client = ProseClient("فایل اکسل خروجی تماس‌ها آماده است.")
    with pytest.raises(ApiError) as raised:
        await assistant_agent.plan(
            client,
            "system",
            "خروجی اکسل تماس‌های امروز را بده",
            "",
            model="chat-model",
            mode="structured",
        )
    assert raised.value.code == "assistant_model_no_tools"
    assert client.calls == 2  # one retry with the file-tool hint, then a clear error


class TimeoutNativeClient(LlmClient):
    def __init__(self) -> None:
        self.complete_calls = 0

    async def complete(
        self,
        system: str,
        user: str,
        *,
        json_object: bool = True,
        model: str | None = None,
    ) -> str:
        self.complete_calls += 1
        return "{}"

    async def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: list[dict[str, object]],
        *,
        model: str | None = None,
    ) -> dict[str, object]:
        raise ProviderError("llm_provider_timeout", "slow", retryable=True)


@pytest.mark.asyncio
async def test_native_timeout_is_not_retried_through_a_second_slow_call() -> None:
    client = TimeoutNativeClient()
    with pytest.raises(ProviderError) as raised:
        await assistant_agent.plan(client, "system", "سلام", "", model="chat-model", mode="auto")
    assert raised.value.code == "llm_provider_timeout"
    assert client.complete_calls == 0


def test_missed_day_counts_reuses_the_day_expression_for_grouping() -> None:
    import re

    from sqlalchemy import select
    from sqlalchemy.dialects import postgresql

    from app.models import Call

    sql = str(
        assistant_tools._missed_day_counts(select(Call)).compile(dialect=postgresql.dialect())
    )
    names = set(re.findall(r"date_trunc\(%\((\w+)\)s", sql))
    assert len(names) == 1
    name = names.pop()
    # SELECT, GROUP BY and ORDER BY must share one bind parameter; Postgres
    # rejects the grouping when they differ.
    assert sql.count(f"%({name})s") == 3
