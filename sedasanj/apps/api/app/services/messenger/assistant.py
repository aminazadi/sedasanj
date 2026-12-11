"""One assistant turn, answering a messenger chat instead of the panel.

The panel's `send_message` and this module run the same pipeline — plan, tools, final answer — but
they are not the same request. A panel message is authenticated, typed at a keyboard and drawn in a
window that can render a chart; a bot message is none of those. What changes, and why:

- **Identity comes from the DNS row, not the message.** A sender can claim anything in the text.
  The `Principal` is built by the worker from `messenger_links`, and the link's `user_id` is the
  only user this turn may act as.
- **History is one conversation.** `cross_conversation=False`: in a group chat, blending the
  manager's private panel threads into the answer would read them aloud to bystanders.
- **The tool set is narrowed, never widened.** `enabled_tools` returns *every* tool when the admin's
  saved list is empty, which is right for the panel and wrong for a public surface. So the result is
  intersected with `BOT_TOOLS`, a read-only subset — `export_data` creates rows and its answer is a
  JWT-gated panel link that is useless in a chat, and `visualize_statistics` returns a chart payload
  nothing here can draw.
- **Quota is reserved here.** `assistant_quota.reserve_message` promises both transports go through
  it; this is the second transport, so a bot cannot spend an org's month from a path that forgot.
- **The answer is text.** A reply fits in one chat message. Longer answers include an excerpt
  and the full text as a UTF-8 attachment.

Nothing in this module sends anything. It returns a `BotTurn`; `ingress.deliver` puts it on the
wire, so the send path and its failure handling stay in one place.
"""

from __future__ import annotations

import contextlib
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy import update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import session_scope
from app.errors import ApiError
from app.models import (
    AssistantExport,
    AssistantToolRun,
    AssistantUsage,
    ChatConversation,
    ChatMessage,
)
from app.services import (
    assistant_agent,
    assistant_core,
    assistant_policy,
    assistant_quota,
    entitlements,
    platform,
    ratelimit,
)
from app.services.messenger import chunking
from app.services.messenger.base import OutboundFile
from app.services.messenger.links import masked_chat_id
from app.services.ninerouter import is_direct
from worker_llm.client import LlmClient, build_client

logger = logging.getLogger(__name__)


# Read-only tools a bot may use. Deliberately absent: `export_data` (a write, whose answer is a
# panel link) and `visualize_statistics` (a chart payload a chat cannot render). The planner never
# promises what it cannot draw, because it is never told the tool exists.
BOT_TOOLS: frozenset[str] = frozenset(
    {
        "get_current_time",
        "search_calls",
        "get_call_details",
        "search_transcripts",
        "search_knowledge",
        "get_call_analysis",
        "get_call_analytics",
        "get_operator_performance",
    }
)

# A chat interface is chattier than the panel, but not twenty-messages-a-minute chattier.
BOT_RATE_LIMIT = 6
BOT_RATE_WINDOW_SECONDS = 60
# How many attachments one turn may carry. An export is a deliberate answer, not a data dump, and
# every extra file is a second upload against the platform's per-chat limits.
BOT_MAX_FILES = 3

_QUOTA_EXHAUSTED = (
    "سهمیهٔ پیام‌های دستیار برای این دوره تمام شده است؛ برای افزایش سهمیه با پشتیبانی صداسنج "
    "تماس بگیرید."
)
_SUBSCRIPTION_INACTIVE = (
    "دسترسی به دستیار روی این سازمان فعال نیست؛ اشتراک سازمان را در پنل صداسنج بررسی کنید."
)
_RATE_LIMITED = "تعداد پیام‌ها زیاد بود؛ یک دقیقه صبر کنید و دوباره بپرسید."
_FAILED = "پاسخ سرویس هوش مصنوعی آماده نشد؛ لطفاً دوباره تلاش کنید."
_FULL_ANSWER = "متن کامل پاسخ در فایل پیوست است."
_STOPPED = "پاسخ متوقف شد."

# Stage lines the progress reporter shows while a turn runs. They are user-visible Persian, short
# enough to fit one status bubble, and they name what is happening rather than "working".
_STAGE_PLANNING = "در حال تحلیل سؤال…"
_STAGE_THINKING = "در حال آماده‌سازی پاسخ…"
_STAGE_TOOLS = "در حال بررسی: "
_TOOL_STAGE = {
    "get_current_time": "زمان جاری",
    "search_calls": "جست‌وجوی تماس‌ها",
    "get_call_details": "جزئیات تماس",
    "search_transcripts": "جست‌وجوی مکالمات",
    "search_knowledge": "جست‌وجوی دانش",
    "get_call_analysis": "تحلیل تماس",
    "get_call_analytics": "آمار تماس‌ها",
    "get_operator_performance": "عملکرد اپراتورها",
}

ProgressCallback = Callable[[str], Awaitable[None]]
CancelCheck = Callable[[], Awaitable[bool]]


class TurnCancelled(Exception):
    """A newer message arrived in this chat; this turn stops without an answer."""


async def _notify(on_progress: ProgressCallback | None, text: str) -> None:
    if on_progress is None:
        return
    with contextlib.suppress(Exception):
        await on_progress(text)


async def _checkpoint(is_cancelled: CancelCheck | None) -> None:
    if is_cancelled is not None and await is_cancelled():
        raise TurnCancelled()


def _tool_stage(batch: list[assistant_agent.PlannedToolCall]) -> str:
    labels = [_TOOL_STAGE.get(call.name, "داده‌ها") for call in batch]
    return _STAGE_TOOLS + "، ".join(dict.fromkeys(labels))


@dataclass(frozen=True)
class BotTurn:
    """What to send back: text parts in order, then documents, plus the outcome for the ledger."""

    parts: list[str]
    files: list[OutboundFile] = field(default_factory=list)
    status: str = "succeeded"


def bot_tools(settings: dict[str, str]) -> set[str]:
    """The admin's enabled tools, minus everything a bot must not run.

    The intersection is the whole guard: `enabled_tools` widens to every tool when the saved list
    is empty or stale, and `ALWAYS_ENABLED` puts `export_data` back even then. Neither may widen
    what a public surface can call.
    """
    return assistant_core.enabled_tools(settings) & BOT_TOOLS


async def conversation_for(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    owner_id: UUID,
    platform_name: str,
    bot_id: UUID,
    chat_id: str,
    title: str | None = None,
) -> ChatConversation:
    """The one conversation bound to this chat, created on first message.

    Keyed on `(platform, bot_id, chat_id)` inside `messenger_channel`, not on the owner: the owner
    can be re-linked to a different chat, and the panel may show the bot thread next to normal ones.

    The advisory lock is what stops two messages arriving together from creating two conversations —
    `SELECT` cannot lock a row that does not exist yet, and a unique index would need a fourth
    migration for one writer. The lock is per-chat, so it never serialises unrelated work.
    """
    await session.execute(
        # hashtextextended returns a bigint, which is exactly what the single-argument advisory
        # lock takes: two workers on one chat queue, workers on different chats do not.
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": f"messenger-chat:{platform_name}:{bot_id}:{chat_id}"},
    )
    existing = (
        await session.execute(
            select(ChatConversation).where(
                ChatConversation.tenant_id == tenant_id,
                ChatConversation.owner_id == owner_id,
                ChatConversation.messenger_channel["platform"].astext == platform_name,
                ChatConversation.messenger_channel["bot_id"].astext == str(bot_id),
                ChatConversation.messenger_channel["chat_id"].astext == chat_id,
                ChatConversation.archived_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    row = ChatConversation(
        tenant_id=tenant_id,
        owner_id=owner_id,
        mode="normal",
        title=(title or f"گفتگوی {platform_name}")[:120],
        messenger_channel={
            "platform": platform_name,
            "bot_id": str(bot_id),
            "chat_id": chat_id,
        },
    )
    session.add(row)
    await session.flush()
    return row


async def _reserve(tenant_id: UUID, user_id: UUID) -> tuple[entitlements.Entitlements, UUID]:
    """Reserve one message in its own short transaction, so the plan lock is never held across a
    model call. Returns the entitlement plus the usage row id; the caller attaches the message."""
    async with session_scope(tenant_id) as short:
        entitlement, reserved = await assistant_quota.reserve_message(short, tenant_id, user_id)
        return entitlement, reserved.id


def _friendly(exc: Exception) -> str | None:
    """The Persian line for a refusal a user can act on, or None if it is a real failure."""
    code = getattr(exc, "code", "")
    if code == "quota_exceeded" or code == "token_quota_exceeded":
        return _QUOTA_EXHAUSTED
    if code == "subscription_inactive":
        return _SUBSCRIPTION_INACTIVE
    if code == "rate_limited":
        return _RATE_LIMITED
    return None


async def _exports_since(
    session: AsyncSession, *, tenant_id: UUID, conversation_id: UUID, since: datetime
) -> list[AssistantExport]:
    rows = (
        (
            await session.execute(
                select(AssistantExport)
                .where(
                    AssistantExport.tenant_id == tenant_id,
                    AssistantExport.conversation_id == conversation_id,
                    AssistantExport.created_at >= since,
                    AssistantExport.deleted_at.is_(None),
                    AssistantExport.expires_at > datetime.now(UTC),
                )
                .order_by(AssistantExport.created_at)
                .limit(BOT_MAX_FILES)
            )
        )
        .scalars()
        .all()
    )
    return list(rows)


async def run_turn(
    session: AsyncSession,
    *,
    principal: Any,
    conversation: ChatConversation,
    question: str,
    platform_name: str,
    chat_id: str,
    max_chars: int,
    client_factory: Any = build_client,
    on_progress: ProgressCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> BotTurn:
    """Ask the assistant one question and return the sendable answer.

    Every refusal — quota, inactive subscription, rate limit, a privacy rule — becomes Persian text
    with an action, never an exception the worker would retry: the platform is waiting on a webhook
    that already answered 200, and there is no idempotency key to make a retry safe.

    `on_progress` receives user-visible stage lines and `is_cancelled` is checked at stage
    boundaries. A cancelled turn returns status `cancelled`: `parts` is empty when nothing was
    started, and `_STOPPED` when work was interrupted. The caller rewrites the status bubble
    instead of delivering either as a fresh message.
    """
    assert principal.tenant_id is not None
    if is_cancelled is not None and await is_cancelled():
        # Nothing has been spent yet: no reservation, no message, no status to rewrite.
        return BotTurn(parts=[], status="cancelled")
    try:
        await ratelimit.enforce(
            f"messenger-assistant:{principal.id}", BOT_RATE_LIMIT, BOT_RATE_WINDOW_SECONDS
        )
        entitlement, usage_id = await _reserve(principal.tenant_id, principal.id)
    except ApiError as exc:
        message = _friendly(exc)
        if message is None:
            raise
        return BotTurn(parts=[message], status="refused")

    user_message = ChatMessage(
        conversation_id=conversation.id,
        tenant_id=principal.tenant_id,
        role="user",
        content=question,
    )
    session.add(user_message)
    await session.flush()

    usage = await session.get(AssistantUsage, usage_id)
    if usage is None:  # pragma: no cover - the row was just committed in `_reserve`
        raise ApiError("internal", "reserved assistant usage row disappeared")

    if assistant_policy.must_refuse(question, principal.role):
        answer = ChatMessage(
            conversation_id=conversation.id,
            tenant_id=principal.tenant_id,
            role="assistant",
            content=assistant_policy.PRIVACY_REFUSAL,
            status="insufficient_evidence",
            sources=[],
        )
        session.add(answer)
        usage.status = "succeeded"
        usage.message_id = answer.id
        await session.flush()
        return BotTurn(parts=[answer.content], status="refused")

    models = await platform.effective_models(session)
    runtime = await platform.resolve_provider_settings(session, capability="assistant")
    model = _choose_model(models, entitlement)
    cutoff = datetime.now(UTC)
    client: LlmClient | None = None
    status_value = "succeeded"
    try:
        client = client_factory(runtime, request_namespace=str(user_message.id), purpose="chat")
        answer_text = await _answer(
            session,
            client=client,
            principal=principal,
            conversation=conversation,
            user_message=user_message,
            question=question,
            models=models,
            model=model,
            entitlement=entitlement,
            on_progress=on_progress,
            is_cancelled=is_cancelled,
        )
        # The final model call is not interruptible, so the answer it produced is discarded here
        # if a newer message arrived while it was generating.
        await _checkpoint(is_cancelled)
    except TurnCancelled:
        stopped = ChatMessage(
            conversation_id=conversation.id,
            tenant_id=principal.tenant_id,
            role="assistant",
            content=_STOPPED,
            status="cancelled",
            sources=[],
        )
        conversation.updated_at = datetime.now(UTC)
        session.add(stopped)
        await session.flush()
        # A batch interrupted between its insert and its dispatch leaves rows stuck in
        # `running`; the panel would draw a spinner that never ends. The status column has no
        # `cancelled` value, so a failed run with an explicit cause is the honest record.
        await session.execute(
            sa_update(AssistantToolRun)
            .where(
                AssistantToolRun.user_message_id == user_message.id,
                AssistantToolRun.status == "running",
            )
            .values(
                status="failed",
                error_code="turn_cancelled",
                completed_at=datetime.now(UTC),
            )
        )
        # The usage row stays reserved on purpose: the model calls already happened, and the web
        # assistant's cancel path leaves it in exactly the same state.
        return BotTurn(parts=[_STOPPED], status="cancelled")
    except Exception as exc:
        logger.warning(
            "messenger assistant turn failed",
            extra={
                "extra_fields": {
                    "code": getattr(exc, "code", type(exc).__name__),
                    "platform": platform_name,
                    "chat_id": _mask(chat_id),
                }
            },
        )
        answer_text = _FAILED
        status_value = "failed"
    finally:
        if client is not None:
            await client.close()

    rendered = chunking.to_plain_text(answer_text, base_url=get_settings().public_app_url)
    if not rendered:
        answer_text = rendered = _FAILED
        status_value = "failed"

    answer = ChatMessage(
        conversation_id=conversation.id,
        tenant_id=principal.tenant_id,
        role="assistant",
        content=answer_text.strip(),
        status=status_value,
        model=model,
    )
    conversation.updated_at = datetime.now(UTC)
    session.add(answer)
    await session.flush()
    usage.status = "succeeded" if status_value == "succeeded" else "failed"
    usage.message_id = answer.id
    files = []
    if status_value == "succeeded":
        files = await _attachments(session, principal.tenant_id, conversation.id, cutoff)
    if chunking.text_length(rendered) > max_chars:
        files.insert(
            0,
            OutboundFile(
                filename="پاسخ کامل صداسنج.txt",
                content=rendered.encode("utf-8"),
                mime_type="text/plain; charset=utf-8",
            ),
        )
        rendered = chunking.with_footer(rendered, _FULL_ANSWER, max_chars)
    return BotTurn(parts=[rendered], files=files, status=status_value)


async def _answer(
    session: AsyncSession,
    *,
    client: LlmClient,
    principal: Any,
    conversation: ChatConversation,
    user_message: ChatMessage,
    question: str,
    models: dict[str, str],
    model: str,
    entitlement: entitlements.Entitlements,
    on_progress: ProgressCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> str:
    """Plan, run the tools, then ask for the final answer. The panel's sequence, narrowed."""
    system_prompt = await assistant_core.system_prompt(session, principal, conversation.mode)
    history = await assistant_core.chat_history(
        session,
        principal.tenant_id,
        principal.id,
        conversation.id,
        question,
        # The one place the bot differs from the panel on purpose: no other conversation's text.
        cross_conversation=False,
    )
    await _checkpoint(is_cancelled)
    await _notify(on_progress, _STAGE_PLANNING)
    plan = await assistant_agent.plan(
        client,
        system_prompt,
        question,
        history,
        model=model,
        enabled=bot_tools(models),
        mode=models.get("assistant_tool_mode", "auto"),
        discovery_rounds=int(models.get("assistant_max_discovery_rounds", "2")),
    )
    plan = assistant_agent.AgentPlan(
        plan.answer,
        plan.tool_calls[: int(models.get("assistant_max_tool_calls", "4"))],
    )
    if not plan.tool_calls:
        return plan.answer or ""
    await _checkpoint(is_cancelled)

    async def _run_batch(
        batch: list[assistant_agent.PlannedToolCall],
        batch_principal: Any,
        bound_call_id: UUID | None,
        conversation_id: UUID | None,
    ) -> list[tuple[dict[str, Any], int] | BaseException]:
        # Checked once per batch, before any tool runs: a cancelled turn must not start new work
        # even though the batch already dispatched in parallel inside `execute_plan`.
        await _checkpoint(is_cancelled)
        await _notify(on_progress, _tool_stage(batch))
        return await assistant_core.run_tool_batch(
            batch, batch_principal, bound_call_id, conversation_id
        )

    results, _stored = await assistant_core.execute_plan(
        session,
        principal,
        conversation,
        user_message,
        plan.tool_calls,
        models,
        run_batch=_run_batch,
    )
    await _checkpoint(is_cancelled)
    await _notify(on_progress, _STAGE_THINKING)
    raw = await client.complete(
        system_prompt,
        assistant_agent.final_input(question, history, results),
        json_object=False,
        model=model,
    )
    answer, _selected = assistant_agent.final_response(
        raw, assistant_agent.result_call_ids(results), results
    )
    return answer


async def _attachments(
    session: AsyncSession, tenant_id: UUID, conversation_id: UUID, since: datetime
) -> list[OutboundFile]:
    """Files an export tool produced during this turn, read at send time.

    `ingress.deliver` enforces the platform's size cap: a file that is too large for the chat is
    reported as a failed delivery, not silently dropped. `export_data` is not in `BOT_TOOLS` today,
    so this is the seam for the day it is: keep the bytes, not a panel link, because the recipient
    has no session to open one with.
    """
    from app.services.storage import get_storage

    files: list[OutboundFile] = []
    for row in await _exports_since(
        session, tenant_id=tenant_id, conversation_id=conversation_id, since=since
    ):
        try:
            content = await get_storage().get(row.storage_key)
        except Exception:  # noqa: BLE001 - a missing artifact must not fail the answer
            logger.warning(
                "messenger assistant attachment unreadable",
                extra={
                    "extra_fields": {
                        "code": "export_file_unavailable",
                        "export_id": str(row.id),
                    }
                },
            )
            continue
        files.append(
            OutboundFile(
                filename=row.filename,
                content=content,
                mime_type=_mime(row.format),
            )
        )
    return files


def _mime(fmt: str) -> str:
    return {
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "csv": "text/csv",
        "pdf": "application/pdf",
    }.get(fmt, "application/octet-stream")


def _choose_model(models: dict[str, str], entitlement: entitlements.Entitlements) -> str:
    """The plan's model when the provider is metered, the gateway's own when it is direct.

    Mirrors `send_message`: a direct gateway already holds the model choice, so substituting the
    tenant's plan model there would send a model name the gateway does not serve.
    """
    if is_direct(models.get("assistant_provider", "")):
        return platform.capability_model(models, "assistant")
    return entitlement.assistant_model or platform.capability_model(models, "assistant")


def _mask(chat_id: str) -> str:
    return masked_chat_id(chat_id)


def payload_summary(payload: dict[str, Any]) -> str:
    """A short, log-safe description of a job payload — never the message text."""
    return json.dumps(
        {"platform": payload.get("platform"), "chat_type": payload.get("chat_type")},
        ensure_ascii=False,
    )


__all__ = [
    "BOT_MAX_FILES",
    "BOT_RATE_LIMIT",
    "BOT_RATE_WINDOW_SECONDS",
    "BOT_TOOLS",
    "BotTurn",
    "TurnCancelled",
    "bot_tools",
    "conversation_for",
    "payload_summary",
    "run_turn",
]
