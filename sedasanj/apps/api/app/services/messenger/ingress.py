"""Inbound webhook handling: the one place a messenger platform talks to us unprompted.

Everything about this module is shaped by one fact — **the caller is not our user**. A webhook
arrives with no session, no tenant and no proof of identity beyond a secret we put in the webhook
URL when we registered it. So, in order:

1. The bot is resolved from the path by `(platform, external_id)` in the control database. An
   unknown or disabled bot is answered **200** and logged, never 404: a 404 would tell a stranger
   which bots exist, and both Telegram and Bale redeliver any non-2xx.
2. The secret is compared in constant time *before* anything is read from the body. A bad secret is
   the one case that earns a 401 — it must be loud, and repeated failures eventually make Telegram
   disable the webhook, which is exactly what should happen during a misconfiguration.
3. The update is claimed in `messenger_updates` with an insert-on-conflict. The claim is the
   dedupe: the platform redelivers until it gets a 200, and a second delivery of the same
   `update_id` must not run a second assistant turn.
4. Only then is the adapter asked to parse it. Commands (`/start`, `/help`, `/unlink`, `کد`) are
   answered here; anything else from a linked chat is staged for the assistant worker.

The response contract is part of the design, not an afterthought: **every** case except a bad
secret answers 200. A malformed update, an unlinked chat and a duplicate are all legitimate
outcomes, and none of them may turn into a retry storm.

Replies are sent *after* the database transaction commits, never inside it: a network call to the
platform must not hold a control-plane transaction open, and a reply that fails must not roll back
a link that was genuinely created.

The second half of the module belongs to the worker, not the route. `resolve_chat` re-asks the
routing question at send time — a chat can be unlinked between the webhook's 200 and the worker's
turn — and `deliver` sends a chunked answer and settles the ledger row. Both are here rather than in
`worker_llm` so the control-plane lookups, the token unseal and the ledger statuses live in one
place: the route and the worker must never disagree about what "linked" means.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy import update as sa_update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import control_session_scope, session_scope
from app.errors import ApiError
from app.metrics import messenger_updates_total
from app.models import MessengerBot, MessengerLink, MessengerUpdate, Tenant
from app.security import constant_time_equals
from app.services import audit, outbox, queue
from app.services.messenger import bots as bot_service
from app.services.messenger import links as link_service
from app.services.messenger import onboarding, registry
from app.services.messenger.base import (
    SEND_FAILED,
    SEND_PLATFORM_UNSUPPORTED,
    Capabilities,
    InboundUpdate,
    MessengerSendError,
    OutboundFile,
    SendResult,
)
from app.services.messenger.chunking import clean_text

logger = logging.getLogger(__name__)

# Telegram documents this header for `setWebhook(secret_token=...)`. Bale is Telegram-shaped but
# documents no `secret_token` and sends no header; its secret rides in `?s=` like Rubika and
# Soroush.
SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"
# Platforms with no documented `secret_token` carry the secret in the query string of the
# registered webhook URL, compared in constant time like the header.
SECRET_QUERY_KEY = registry.WEBHOOK_SECRET_QUERY_KEY

# A command is `/start`, `کد <code>`, `/help` or `/unlink`. The separator is permissive on purpose:
# a phone keyboard inserts every kind of space, and a code forwarded from the panel usually brings
# a line break with it.
_COMMAND_SEPARATOR = re.compile(r"[\s‌‏:،]+")

# Mobile clients—and Bale in particular—wrap mixed-direction text in invisible controls. A command
# that looks ordinary in the chat window can arrive as `‏/start`; the marks are removed before
# anything is compared, never treated as part of the command.
_INVISIBLE = str.maketrans(
    "",
    "",
    "​‎‏؜‪‫‬‭‮⁦⁧⁨⁩﻿",
)
# A Persian keyboard produces Persian or Arabic-Indic digits. The pairing alphabet uses Latin
# digits, so a code retyped on such a keyboard is otherwise rejected for the wrong reason.
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Codes issued by `links.issue_code` come from this alphabet and are exactly this long. Only that
# shape is redeemed, so `/start hello there` is a start attempt with no code — answered with the
# instructions rather than by burning a guess against the limiter.
_CODE_SHAPE = re.compile(
    rf"^[{link_service.PAIRING_ALPHABET}]{{{link_service.PAIRING_CODE_LENGTH}}}$"
)

_WELCOME = (
    "سلام، هوشیار هستم و در خدمت شما.\n"
    "لطفاً کد اتصال خود را که در پنل صداسنج ایجاد کرده‌اید برایم بفرستید تا شما را به پنل "
    "سازمان متصل کنم."
)
_HELP = (
    "برای اتصال این گفتگو به حساب سازمانی، کد اتصال را از پنل صداسنج بسازید و همین‌جا بفرستید.\n"
    "برای دیدن همین راهنما: /help\n"
    "برای قطع اتصال این گفتگو: /unlink"
)
_PAIRING_FAILED = "کد اتصال نامعتبر یا منقضی است؛ در پنل صداسنج کد تازه بسازید و دوباره بفرستید."
_NOT_LINKED = "این گفتگو هنوز به هیچ سازمانی متصل نشده است."
_PAIRING_ACTION = "کد اتصال را از پنل صداسنج بسازید و همین‌جا برایم بفرستید."
_TUTORIAL_LABEL = "راهنمای اتصال:"
_UNLINK_DONE = "اتصال این گفتگو به سازمان قطع شد."
_PRIVATE_ONLY = "کد اتصال فقط در گفتگوی خصوصی با ربات کار می‌کند؛ ابتدا در گفتگوی خصوصی متصل شوید."
_PROCESSING_FAILED = (
    "پردازش این پیام ممکن نشد؛ چند لحظه بعد دوباره بفرستید. "
    "اگر باز هم پاسخی نگرفتید با پشتیبانی صداسنج تماس بگیرید."
)


def _with_tutorial(text: str, tutorial: str | None) -> str:
    """Append the operator's tutorial link only when one is configured."""
    return f"{text}\n{_TUTORIAL_LABEL} {tutorial}" if tutorial else text


def welcome_message(tutorial: str | None = None) -> str:
    return _with_tutorial(_WELCOME, tutorial)


def not_linked_message(tutorial: str | None = None) -> str:
    return _with_tutorial(f"{_NOT_LINKED}\n{_PAIRING_ACTION}", tutorial)


def help_message(*, linked: bool, tutorial: str | None = None) -> str:
    if linked:
        return _with_tutorial(_HELP, tutorial)
    return "\n\n".join([not_linked_message(tutorial), _HELP])


def _clean(text: str) -> str:
    """Strip invisible direction controls and map non-Latin digits to the pairing alphabet."""
    return text.translate(_INVISIBLE).translate(_DIGITS)


def _code_token(tokens: list[str]) -> str | None:
    """The first token shaped like a pairing code, normalized the way redemption does."""
    for token in tokens:
        candidate = link_service.normalize_code(token)
        if _CODE_SHAPE.match(candidate):
            return candidate
    return None


@dataclass(frozen=True)
class IngressOutcome:
    """What to answer the platform, plus a status a test or a log line may assert on."""

    status_code: int
    content: dict[str, Any]
    status: str

    @classmethod
    def accepted(cls, status: str) -> IngressOutcome:
        return cls(200, {"ok": True, "status": status}, status)


@dataclass(frozen=True)
class _Reply:
    """A decision taken inside the transaction, sent once it has committed."""

    chat_id: str
    text: str


def presented_secret(platform: str, *, header: str | None, query: str | None) -> str | None:
    """Which of the two carriers counts for this platform.

    The header is preferred everywhere it exists. The query value is honoured only for a platform
    whose registration cannot send a header: reading it for Telegram too would be harmless, but it
    would suggest the header is optional, and a Telegram webhook that silently lacks one is a
    misconfiguration worth seeing in the logs rather than papering over.
    """
    spec = registry.get_platform(platform)
    header_free = spec is not None and not spec.documented_webhook_secret
    if header_free and not header:
        return query
    return header


def verify_secret(bot: MessengerBot, presented: str | None) -> bool:
    """Constant-time comparison against the secret stored when the webhook was registered.

    A bot with no stored secret has no verified webhook, so every request is refused: the platform
    lets anyone who knows the path point an endpoint at it, and only our own registration proves
    the caller is the platform.
    """
    expected = bot.webhook_secret or ""
    if not expected or not presented:
        return False
    return constant_time_equals(expected, presented)


def parse_command(text: str | None) -> tuple[str, str | None]:
    """`("/start", "ABC12345")`, `("/help", None)` … or `("", None)` for ordinary chat.

    The command may sit anywhere in the message: a user who copies a code from the panel often
    pastes it first and types `/start` after it. The argument of `/start` is only ever a
    well-shaped code, so `/start hello there` describes itself as a start attempt with *no* usable
    code.
    """
    if not text or not text.strip():
        return "", None
    parts = [part for part in _COMMAND_SEPARATOR.split(_clean(text).strip()) if part]
    # Telegram clients append `@BotName` to a command; the bot name is not part of it.
    heads = [part.split("@", 1)[0].lower() for part in parts]
    for command in ("/start", "/help", "/unlink"):
        if command not in heads:
            continue
        index = heads.index(command)
        if command == "/start":
            return command, _code_token(parts[:index] + parts[index + 1 :])
        return command, None
    if "کد" in parts:
        return "/start", _code_token([part for part in parts if part != "کد"])
    return "", None


def bare_pairing_code(text: str | None) -> str | None:
    """A message that is *only* a pairing code.

    A user told to "send the code" usually sends the code, without the `/start` prefix. Only a
    whole message counts: an 8-digit word inside a question must never be redeemed.
    """
    if not text or not text.strip():
        return None
    parts = [part for part in _COMMAND_SEPARATOR.split(_clean(text).strip()) if part]
    if len(parts) != 1:
        return None
    return _code_token(parts)


async def find_bot(control: AsyncSession, platform: str, bot_key: str) -> MessengerBot | None:
    """Resolve the bot by the platform's own id — the only webhook lookup key."""
    return (
        await control.execute(
            select(MessengerBot).where(
                MessengerBot.platform == platform,
                MessengerBot.external_id == bot_key,
            )
        )
    ).scalar_one_or_none()


async def claim_update(
    control: AsyncSession,
    *,
    platform: str,
    bot_key: str,
    update_id: str,
    tenant_id: UUID | None,
) -> tuple[UUID, datetime] | None:
    """Insert the ledger row and return `(id, received_at)`; None means already processed.

    `ON CONFLICT DO NOTHING` on the unique key is the whole dedupe. The platform retries until it
    sees a 200, so a second delivery must find the row already there — never compare message text,
    which an edited or forwarded message would defeat.

    `received_at` travels with the id because the worker orders back-to-back messages by arrival,
    not by job start: ARQ may run a later message's job first, and the later message must still
    win.
    """
    row = (
        await control.execute(
            pg_insert(MessengerUpdate)
            .values(
                tenant_id=tenant_id,
                platform=platform,
                bot_key=bot_key,
                update_id=update_id,
                status="processing",
            )
            .on_conflict_do_nothing(
                index_elements=[
                    MessengerUpdate.platform,
                    MessengerUpdate.bot_key,
                    MessengerUpdate.update_id,
                ]
            )
            .returning(MessengerUpdate.id, MessengerUpdate.received_at)
        )
    ).one_or_none()
    if row is None:
        return None
    return row.id, row.received_at


async def finish_update(control: AsyncSession, ledger_id: UUID, status: str) -> None:
    """Mark the outcome on the ledger. Public because the worker settles the row it was given."""
    await control.execute(
        sa_update(MessengerUpdate).where(MessengerUpdate.id == ledger_id).values(status=status)
    )


def _failed(reason: str) -> SendResult:
    return SendResult(False, reason)


async def deliver_file(
    target: ChatTarget,
    file: OutboundFile,
    *,
    file_id: str | None = None,
    caption: str | None = None,
) -> SendResult:
    """Send one document to a linked chat, recording the platform's own id when it gives one.

    Reports go through this rather than `deliver`: a report is one document per row, and the
    platform's `file_id` (Rubika) is worth keeping so a retry after a timeout does not re-upload a
    two-megabyte PDF. `deliver` is for an assistant reply, where a failure just ends the turn.
    """
    adapter = registry.build_bot(target.bot.platform, target.token)
    if adapter is None:
        return SendResult(False, SEND_PLATFORM_UNSUPPORTED)
    try:
        result = await adapter.send_document(
            target.link.chat_id, file, file_id=file_id, caption=caption
        )
        if result.ok and caption and target.bot.platform == "rubika":
            # Rubika file captions do not make links tappable.
            await send_reply(target.bot.platform, target.token, target.link.chat_id, caption)
        return result
    except MessengerSendError as exc:
        return SendResult(False, exc.reason)


async def _send_once(adapter: Any, chat_id: str, text: str) -> tuple[bool, str]:
    text = clean_text(text)
    if not text:
        return False, SEND_FAILED
    try:
        result = await adapter.send_text(chat_id, text)
    except MessengerSendError as exc:
        return False, exc.reason
    return result.ok, result.reason


async def send_reply(platform: str, token: str, chat_id: str, text: str) -> tuple[bool, str]:
    """Send one plain-text reply. A failure is logged and swallowed: the platform already got its
    200, and a reply that did not arrive must not become a redelivered update.

    The reason is returned alongside the outcome because the caller books it against the bot's
    token: a reply the platform rejected as unauthorized is the same signal as a failed delivery.
    """
    adapter = registry.build_bot(platform, token)
    if adapter is None:
        return False, "messenger_platform_unsupported"
    sent, reason = await _send_once(adapter, chat_id, text)
    if not sent:
        logger.warning(
            "messenger reply failed",
            extra={
                "extra_fields": {
                    "code": "messenger_send_failed",
                    "platform": platform,
                    "chat_id": link_service.masked_chat_id(chat_id),
                    "reason": reason,
                }
            },
        )
    return sent, reason


async def _tenant_name(tenant_id: UUID) -> str | None:
    async with session_scope(tenant_id) as tenant:
        row = await tenant.get(Tenant, tenant_id)
    return row.name if row is not None else None


async def _start(
    control: AsyncSession,
    bot: MessengerBot,
    update: InboundUpdate,
    code: str | None,
    tutorial: str | None = None,
) -> tuple[str, _Reply, Any | None]:
    """Redeem `/start <code>` in the control transaction; the confirmation is sent after commit.

    The third element is the redeemed pair code, which the caller needs after the commit to write
    the tenant mirror — it carries the tenant and the user the link belongs to.
    """
    if update.chat_type != "private":
        # Assistant history isolation assumes one person per chat, and the platform-default bot
        # cannot bind a group at all (`UNIQUE (platform, bot_id, chat_id)`).
        return "ignored", _Reply(update.chat_id, _PRIVATE_ONLY), None

    if code is None:
        return "ignored", _Reply(update.chat_id, welcome_message(tutorial)), None

    try:
        pair = await link_service.redeem(
            control,
            raw_code=code,
            platform=bot.platform,
            bot_id=bot.id,
            chat_id=update.chat_id,
            chat_type=update.chat_type,
        )
    except ApiError:
        return "ignored", _Reply(update.chat_id, _PAIRING_FAILED), None

    name = await _tenant_name(pair.tenant_id)
    body = f"این گفتگو به «{name}» متصل شد." if name else "این گفتگو متصل شد."
    body += "\nاکنون سؤال‌های خود را دربارهٔ تماس‌ها و عملکرد تیم بپرسید."
    return "answered", _Reply(update.chat_id, body), pair


async def _mirror(
    control: AsyncSession, bot: MessengerBot, update: InboundUpdate, pair: Any
) -> None:
    """Write the tenant-visible copy of a freshly redeemed link.

    Its own transaction, and its failure never un-redeems the code: the control link is what routes
    traffic, and the mirror is rebuilt the next time the same chat pairs. Losing the mirror must
    not cost the user a working connection, which is why nothing here can raise past this point.
    """
    try:
        async with session_scope(pair.tenant_id) as tenant:
            link = await link_service.find_link(
                control, platform=bot.platform, bot_id=bot.id, chat_id=update.chat_id
            )
            if link is not None:
                await link_service.mirror_link(
                    tenant, link=link, title=update.display_name, user_id=pair.user_id
                )
            await audit.record(
                tenant,
                actor_type="user",
                actor_id=pair.user_id,
                tenant_id=pair.tenant_id,
                action="messenger.link.create",
                payload={
                    "platform": bot.platform,
                    "chat_id": link_service.masked_chat_id(update.chat_id),
                    "bot_id": str(bot.id),
                },
            )
    except Exception:  # noqa: BLE001 - a mirror is recoverable; the link is not
        logger.exception(
            "messenger link mirror failed",
            extra={
                "extra_fields": {
                    "code": "messenger_send_failed",
                    "platform": bot.platform,
                    "bot_key": bot.external_id,
                }
            },
        )


async def _unlink(
    control: AsyncSession, bot: MessengerBot, update: InboundUpdate, tutorial: str | None = None
) -> tuple[str, _Reply]:
    link = await link_service.find_link(
        control, platform=bot.platform, bot_id=bot.id, chat_id=update.chat_id
    )
    if link is None:
        return "ignored", _Reply(update.chat_id, not_linked_message(tutorial))
    async with session_scope(link.tenant_id) as tenant:
        await link_service.revoke(control, tenant, link.tenant_id, link.id)
    return "answered", _Reply(update.chat_id, _UNLINK_DONE)


@dataclass(frozen=True)
class _PendingJob:
    """A worker job to stage in the tenant's own database once the control commit is done.

    A tenant job's outbox row must live where the dispatcher looks for that tenant: with
    `TENANT_DATABASES_ENABLED` the control-plane sweep deliberately skips rows of tenants that
    have their own database, so staging this in the control session would leave it undelivered
    forever and the bot would never answer.
    """

    tenant_id: UUID
    queue_name: str
    function_name: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class _Handled:
    outcome: IngressOutcome
    reply: _Reply | None = None
    # A redeemed pair code, when this update created a link; the caller writes the mirror after the
    # commit so the tenant transaction never overlaps the control one.
    pair: Any | None = None
    # A job staged after the commit, in the tenant's database rather than the control one.
    job: _PendingJob | None = None


async def handle_update(
    control: AsyncSession,
    *,
    bot: MessengerBot,
    update: InboundUpdate,
    ledger_id: UUID,
    received_at: datetime,
) -> _Handled:
    """Route one claimed update: commands now, everything else to the assistant worker."""
    command, code = parse_command(update.text)
    if command == "/start":
        tutorial = await onboarding.tutorial_url(control)
        status, reply, pair = await _start(control, bot, update, code, tutorial)
        await finish_update(control, ledger_id, status)
        return _Handled(IngressOutcome.accepted(status), reply, pair)
    if command == "/help":
        tutorial = await onboarding.tutorial_url(control)
        linked = (
            await link_service.find_link(
                control, platform=bot.platform, bot_id=bot.id, chat_id=update.chat_id
            )
            is not None
        )
        await finish_update(control, ledger_id, "answered")
        return _Handled(
            IngressOutcome.accepted("answered"),
            _Reply(update.chat_id, help_message(linked=linked, tutorial=tutorial)),
        )
    if command == "/unlink":
        tutorial = await onboarding.tutorial_url(control)
        status, reply = await _unlink(control, bot, update, tutorial)
        await finish_update(control, ledger_id, status)
        return _Handled(IngressOutcome.accepted(status), reply)

    link = await link_service.find_link(
        control, platform=bot.platform, bot_id=bot.id, chat_id=update.chat_id
    )
    if link is None:
        # The panel tells the user to "send the code", so a bare code is a pairing attempt, not
        # ordinary chat. It is redeemed through the same path as `/start <code>`.
        bare = bare_pairing_code(update.text)
        if bare is not None:
            tutorial = await onboarding.tutorial_url(control)
            status, reply, pair = await _start(control, bot, update, bare, tutorial)
            await finish_update(control, ledger_id, status)
            return _Handled(IngressOutcome.accepted(status), reply, pair)
        tutorial = await onboarding.tutorial_url(control)
        await finish_update(control, ledger_id, "ignored")
        return _Handled(
            IngressOutcome.accepted("ignored"),
            _Reply(update.chat_id, not_linked_message(tutorial)),
        )
    if not (update.text or "").strip():
        # A sticker, a photo or a voice note: nothing for the assistant to read yet.
        await finish_update(control, ledger_id, "ignored")
        return _Handled(IngressOutcome.accepted("ignored"))

    payload = {
        "tenant_id": str(link.tenant_id),
        "user_id": str(link.user_id),
        "platform": bot.platform,
        "bot_id": str(bot.id),
        "chat_id": update.chat_id,
        "chat_type": update.chat_type,
        "text": update.text,
        "update_id": str(ledger_id),
        # The turn registry orders back-to-back messages by arrival time, not job start.
        "received_at": received_at.isoformat(),
    }
    await control.execute(
        sa_update(MessengerUpdate)
        .where(MessengerUpdate.id == ledger_id)
        .values(tenant_id=link.tenant_id)
    )
    return _Handled(
        IngressOutcome.accepted("queued"),
        job=_PendingJob(
            tenant_id=link.tenant_id,
            queue_name=queue.QUEUE_LLM,
            function_name=queue.JOB_MESSENGER_ASSISTANT,
            payload=payload,
        ),
    )


async def receive(
    *,
    platform: str,
    bot_key: str,
    presented_secret: str | None,
    payload: dict[str, Any],
) -> IngressOutcome:
    """The whole ingress, callable without FastAPI so a test can drive it directly."""
    if registry.get_platform(platform) is None:
        messenger_updates_total.labels(platform=platform, result="unsupported").inc()
        return IngressOutcome.accepted("ignored")

    handled: _Handled | None = None
    token = ""
    bot_ref: MessengerBot | None = None
    parsed: InboundUpdate | None = None
    async with control_session_scope() as control:
        bot = await find_bot(control, platform, bot_key)
        if bot is None or bot.status != "active":
            logger.info(
                "messenger update for an unknown or disabled bot",
                extra={
                    "extra_fields": {
                        "code": "messenger_update_invalid",
                        "platform": platform,
                        "bot_key": bot_key,
                    }
                },
            )
            messenger_updates_total.labels(platform=platform, result="unknown_bot").inc()
            return IngressOutcome.accepted("ignored")

        if not verify_secret(bot, presented_secret):
            logger.warning(
                "messenger webhook secret rejected",
                extra={
                    "extra_fields": {
                        "code": "messenger_webhook_secret_invalid",
                        "platform": platform,
                        "bot_key": bot_key,
                    }
                },
            )
            messenger_updates_total.labels(platform=platform, result="secret_invalid").inc()
            return IngressOutcome(
                401,
                {"ok": False, "code": "messenger_webhook_secret_invalid"},
                "unauthorized",
            )

        # A tenantless bot is the deployment's fallback, so the admin's per-platform switch applies
        # to it. A tenant-owned bot has made its own choice by saving a token.
        if bot.tenant_id is None and not (await bot_service.enabled_platforms(control)).get(
            platform, False
        ):
            return IngressOutcome.accepted("ignored")

        adapter = registry.build_bot(platform, bot_service.unseal(bot.token_secret))
        parsed = adapter.normalize_update(payload) if adapter is not None else None
        if parsed is None or not parsed.update_id or not parsed.chat_id:
            # Without an update id there is no dedupe key, and without a chat there is no one to
            # answer — both are ignored rather than stored under a colliding key.
            return IngressOutcome.accepted("ignored")

        claimed = await claim_update(
            control,
            platform=platform,
            bot_key=bot_key,
            update_id=parsed.update_id,
            tenant_id=bot.tenant_id,
        )
        if claimed is None:
            messenger_updates_total.labels(platform=platform, result="duplicate").inc()
            return IngressOutcome.accepted("duplicate")
        ledger_id, received_at = claimed

        handled = await handle_update(
            control, bot=bot, update=parsed, ledger_id=ledger_id, received_at=received_at
        )
        # Read the token while the row is live; unsealing is pure and the value is never logged.
        token = bot_service.unseal(bot.token_secret)
        bot_ref = bot

    # Past the commit: the tenant mirror, the tenant-side job, then the reply. All are
    # best-effort by design.
    if handled.pair is not None and bot_ref is not None and parsed is not None:
        await _mirror_after_commit(bot_ref, parsed, handled.pair)
    if handled.job is not None and not await _stage_after_commit(handled.job):
        await _fail_after_commit(ledger_id)
        handled = _Handled(
            IngressOutcome.accepted("failed"),
            _Reply(parsed.chat_id, _PROCESSING_FAILED) if parsed is not None else None,
        )
    if handled.reply is not None:
        sent, reason = await send_reply(platform, token, handled.reply.chat_id, handled.reply.text)
        if bot_ref is not None:
            # A reply the platform rejected counts against the token exactly like a failed delivery
            # row: it is the same `send_text` and the same rejection. A reply that was accepted
            # clears the streak, which is what makes the three failures "consecutive".
            from app.services.messenger import health as messenger_health

            await messenger_health.record_send(
                platform=platform, bot_id=bot_ref.id, ok=sent, reason=reason
            )
    messenger_updates_total.labels(platform=platform, result=handled.outcome.status).inc()
    return handled.outcome


async def _mirror_after_commit(bot: MessengerBot, update: InboundUpdate, pair: Any) -> None:
    """Write the tenant copy of a link created by this update, in its own transaction."""
    async with control_session_scope() as control:
        await _mirror(control, bot, update, pair)


async def _stage_after_commit(job: _PendingJob) -> bool:
    """Stage the assistant turn in the tenant's own database.

    Returns False when the row could not be written. The caller then settles the ledger row and
    answers the chat, because the webhook has already returned 200 and nothing else would ever
    tell the user why no answer is coming.
    """
    try:
        async with session_scope(job.tenant_id) as tenant:
            await outbox.stage(
                tenant,
                tenant_id=job.tenant_id,
                queue_name=job.queue_name,
                function_name=job.function_name,
                payload=job.payload,
            )
    except Exception:  # noqa: BLE001 - a webhook must not fail after its control commit
        logger.exception(
            "messenger assistant job staging failed",
            extra={
                "extra_fields": {
                    "code": "messenger_assistant_queue_failed",
                    "tenant_id": str(job.tenant_id),
                }
            },
        )
        return False
    return True


async def _fail_after_commit(ledger_id: UUID) -> None:
    """Settle a claimed update that could not be queued, so it is not left 'processing' forever."""
    try:
        async with control_session_scope() as control:
            await finish_update(control, ledger_id, "failed")
    except Exception:  # noqa: BLE001 - the reply to the user is what matters most
        logger.exception(
            "messenger update settle failed",
            extra={"extra_fields": {"code": "messenger_update_settle_failed"}},
        )


# --------------------------------------------------------------------------------- the worker side


@dataclass(frozen=True)
class ChatTarget:
    """A linked chat, resolved at send time. Carries the token, so never log or repr it."""

    link: MessengerLink
    bot: MessengerBot
    token: str = field(repr=False)
    capabilities: Capabilities = field(repr=False)


async def resolve_chat(*, platform: str, bot_id: UUID, chat_id: str) -> tuple[UUID, UUID] | None:
    """The tenant and user this chat is linked to, or None. Called by the worker, not the route.

    A staged job carries the link it was created from, but delivery asks again: between the
    webhook's 200 and the worker's turn the chat may have been unlinked, and an answer sent after
    an `/unlink` would be the bot talking to someone who asked it to stop.
    """
    async with control_session_scope() as control:
        link = await link_service.find_link(
            control, platform=platform, bot_id=bot_id, chat_id=chat_id
        )
    return (link.tenant_id, link.user_id) if link is not None else None


async def open_chat(*, platform: str, bot_id: UUID, chat_id: str) -> ChatTarget | None:
    """The live link plus the unsealed token, read together so a rotation cannot split them."""
    async with control_session_scope() as control:
        link = await link_service.find_link(
            control, platform=platform, bot_id=bot_id, chat_id=chat_id
        )
        if link is None:
            return None
        bot = await control.get(MessengerBot, link.bot_id)
        if bot is None or bot.status != "active":
            # A disabled bot receives nothing and answers nothing: the admin's switch is final.
            return None
        token = bot_service.unseal(bot.token_secret)
    capabilities = registry.capabilities_for(platform)
    if capabilities is None:
        return None
    return ChatTarget(link=link, bot=bot, token=token, capabilities=capabilities)


async def open_chat_by_link(control_link_id: UUID) -> ChatTarget | None:
    """Re-read a link *by its own id* at send time — the shape a staged delivery carries.

    A scheduled report names a chat and a link id, not a bot: by the time the row is processed the
    link may have been revoked or the bot rotated. Reading the current row is what makes a revoked
    chat stop receiving reports without editing the report.
    """
    async with control_session_scope() as control:
        link = await control.get(MessengerLink, control_link_id)
        # A platform this deployment has since switched off (Rubika ships off) stops delivering at
        # send time, even for rows staged while it was on.
        if link is None or link.status != "linked" or not registry.is_enabled(link.platform):
            return None
        bot = await control.get(MessengerBot, link.bot_id)
        if bot is None or bot.status != "active":
            return None
        token = bot_service.unseal(bot.token_secret)
    capabilities = registry.capabilities_for(link.platform)
    if capabilities is None:
        return None
    return ChatTarget(link=link, bot=bot, token=token, capabilities=capabilities)


async def deliver(
    target: ChatTarget,
    parts: list[str],
    files: list[OutboundFile] | None = None,
) -> tuple[bool, str]:
    """Send one turn's answer: text parts in order, then documents. Returns `(ok, reason)`.

    The reply is not retried here. The platform already answered 200 to the webhook, so a failed
    chunk is a lost message, not a redelivered update; a retry loop would need an idempotency key
    neither Telegram nor Bale offers. The worker records the failure on the ledger instead.
    """
    adapter = registry.build_bot(target.bot.platform, target.token)
    if adapter is None:
        return False, "messenger_platform_unsupported"
    for part in parts:
        sent, reason = await _send_once(adapter, target.link.chat_id, part)
        if not sent:
            logger.warning(
                "messenger assistant reply failed",
                extra={
                    "extra_fields": {
                        "code": "messenger_send_failed",
                        "platform": target.bot.platform,
                        "bot_key": target.bot.external_id,
                        "chat_id": link_service.masked_chat_id(target.link.chat_id),
                        "reason": reason,
                    }
                },
            )
            return False, reason
    for file in files or []:
        try:
            result = await adapter.send_document(target.link.chat_id, file)
        except MessengerSendError as exc:
            result = _failed(exc.reason)
        if not result.ok:
            logger.warning(
                "messenger assistant document failed",
                extra={
                    "extra_fields": {
                        "code": result.reason,
                        "platform": target.bot.platform,
                        "bot_key": target.bot.external_id,
                        "chat_id": link_service.masked_chat_id(target.link.chat_id),
                    }
                },
            )
            return False, result.reason
    return True, "ok"


async def settle(ledger_id: UUID, status: str) -> None:
    """Record the worker's outcome on the ledger row it was handed. Never raises on a miss.

    The row is pruned after seven days, and a job deferred past that would find nothing to update;
    that is a settled question, not an error, so it is logged and dropped.
    """
    async with control_session_scope() as control:
        await finish_update(control, ledger_id, status)
