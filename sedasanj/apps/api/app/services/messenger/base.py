"""Adapter contract for the messenger platforms.

Three of the four platforms (Telegram, Bale, Soroush Plus) speak the Telegram Bot API shape and
share one adapter class; Rubika is native and keeps its own. This module defines what an adapter
must do and, more importantly, what it must never do:

- **No retrying.** An adapter performs one HTTP exchange and reports what happened. Whether to try
  again is the caller's decision, because only the caller knows whether a timeout means "definitely
  not delivered" (nothing) or "unknown" (never retry).
- **No logging of the token or the request path.** The token sits in the URL; a logged URL is a
  logged credential.
- **No SQL, no HTML, no shell.** Adapters parse JSON and nothing else.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

# Exit reasons a caller can act on. These are deliberately a small closed set: every one of them
# maps to exactly one `messenger_*` error code, so a caller never has to guess what to do.
SEND_OK = "ok"
SEND_RATE_LIMITED = "rate_limited"
SEND_CHAT_UNREACHABLE = "chat_unreachable"
SEND_TOKEN_INVALID = "token_invalid"
SEND_FILE_TOO_LARGE = "file_too_large"
SEND_PROVIDER_UNREACHABLE = "provider_unreachable"
SEND_TIMEOUT_UNKNOWN = "timeout_unknown"
SEND_FAILED = "failed"
SEND_PLATFORM_UNSUPPORTED = "platform_unsupported"


@dataclass(frozen=True)
class OutboundFile:
    """A document to send. `filename` is shown to the recipient, so it is user-visible."""

    filename: str
    content: bytes
    mime_type: str = "application/octet-stream"

    @property
    def size(self) -> int:
        return len(self.content)


@dataclass(frozen=True)
class SendResult:
    """What one send attempt produced.

    `ok` is the only field a caller may branch on for success; `reason` explains a failure and
    `detail` is a short, log-safe sentence — never the provider's raw body, which can echo the
    token.
    """

    ok: bool
    reason: str = SEND_OK
    message_id: str | None = None
    file_id: str | None = None
    retry_after: int | None = None
    detail: str = ""

    @property
    def retryable(self) -> bool:
        """Only reasons where the platform *definitely* did not accept the message.

        A read timeout is absent on purpose: Telegram and Bale accept no client idempotency key, so
        a retry after a timeout can deliver the same report twice.
        """
        return self.reason in {
            SEND_RATE_LIMITED,
            SEND_PROVIDER_UNREACHABLE,
            SEND_FAILED,
        }


@dataclass(frozen=True)
class BotIdentity:
    external_id: str
    username: str | None = None
    display_name: str | None = None


@dataclass(frozen=True)
class InboundUpdate:
    """A normalised inbound message. Adapters produce this; nothing else in the system parses
    raw platform JSON."""

    platform: str
    update_id: str
    chat_id: str
    chat_type: str
    platform_user_id: str | None
    text: str | None = None
    message_id: str | None = None
    username: str | None = None
    display_name: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Capabilities:
    max_text_chars: int
    supports_markdown: bool
    supports_document: bool
    max_file_bytes: int
    # Rubika renames the document caption field; the adapter hides that, but the caller should know
    # whether a document can carry a caption at all before composing one.
    supports_document_caption: bool = True
    # Whether a sent message can be edited. The progress reporter keeps one status message and
    # rewrites it; a platform without edits gets throttled status messages instead.
    supports_edit: bool = False

    @property
    def summary_text_chars(self) -> int:
        """Conservative text budget shared by the report previews and assistant replies."""
        return max(200, self.max_text_chars - 300)


@runtime_checkable
class MessengerBot(Protocol):
    """One bound bot token for one platform."""

    platform: str
    capabilities: Capabilities

    async def get_me(self) -> BotIdentity:
        """Which bot is this token for. Raises `MessengerSendError` on an invalid token."""
        ...

    async def set_webhook(self, url: str, secret: str | None) -> None: ...

    async def delete_webhook(self) -> None: ...

    async def send_text(self, chat_id: str, text: str) -> SendResult: ...

    async def edit_text(self, chat_id: str, message_id: str, text: str) -> SendResult:
        """Replace the text of a message this bot sent.

        Used only for the turn's status message. A platform that rejects the edit must return a
        failed `SendResult`, never raise: the caller falls back to a plain send.
        """
        ...

    async def send_document(
        self,
        chat_id: str,
        document: OutboundFile,
        caption: str | None = None,
        *,
        file_id: str | None = None,
    ) -> SendResult: ...

    @property
    def caches_file_uploads(self) -> bool:
        """Whether a `file_id` from one send is reusable. Rubika uploads separately, so it is."""
        ...

    def normalize_update(self, payload: dict[str, Any]) -> InboundUpdate | None:
        """Return None for an update this bot does not act on (edits, joins, unknown shapes)."""
        ...


class MessengerSendError(Exception):
    """A failure that must surface as a specific `messenger_*` code.

    `detail` is shown in an operator's report, so it must be a short sentence and must never include
    the request URL (which carries the token) or the provider's raw response body.
    """

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


REASON_TO_CODE: dict[str, str] = {
    SEND_TOKEN_INVALID: "messenger_bot_token_invalid",
    SEND_CHAT_UNREACHABLE: "messenger_chat_unreachable",
    SEND_FILE_TOO_LARGE: "messenger_file_too_large",
    SEND_RATE_LIMITED: "messenger_rate_limited",
    SEND_PROVIDER_UNREACHABLE: "messenger_provider_unreachable",
    SEND_TIMEOUT_UNKNOWN: "messenger_send_timeout",
    SEND_FAILED: "messenger_send_failed",
    SEND_PLATFORM_UNSUPPORTED: "messenger_platform_unsupported",
}


def code_for(reason: str) -> str:
    return REASON_TO_CODE.get(reason, "messenger_send_failed")
