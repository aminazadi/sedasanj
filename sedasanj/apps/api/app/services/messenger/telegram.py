"""The Telegram Bot API shape, shared by Telegram, Bale and Soroush Plus.

All three answer `POST {base}/bot{token}/{method}` with `{"ok": bool, "result": ..., "error_code",
"description"}`. Only the base URL and a few limits differ, so this one class serves all three;
`registry.py` supplies the constants and Rubika is the only platform with its own class.

Wire facts this adapter depends on, and which must be re-checked in the lab before trusting:

- Telegram and Bale cap text at 4096 characters. Soroush Plus is Telegram-compatible and is assumed
  to share the cap (⚠ not confirmed for Soroush specifically).
- File upload is 50 MB for Telegram and Bale. Rubika's cap is separate and lives in its own class.
- Bale accepts only Markdown, not MarkdownV2/HTML, and is reachable on ports 443 and 88 — which is
  why the adapter never composes `parse_mode` at all: all text goes out plain.
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.services.messenger.base import (
    SEND_CHAT_UNREACHABLE,
    SEND_FAILED,
    SEND_FILE_TOO_LARGE,
    SEND_OK,
    SEND_PROVIDER_UNREACHABLE,
    SEND_RATE_LIMITED,
    SEND_TIMEOUT_UNKNOWN,
    SEND_TOKEN_INVALID,
    BotIdentity,
    Capabilities,
    InboundUpdate,
    MessengerSendError,
    OutboundFile,
    SendResult,
    code_for,
)
from app.services.messenger_proxy import client_for

# Descriptions the platforms use for a chat the bot cannot write to. Matched case-insensitively and
# as substrings: the exact wording differs between Telegram and Bale.
_CHAT_UNREACHABLE_MARKERS = (
    "chat not found",
    "chat_not_found",
    "bot was blocked",
    "bot is blocked",
    "user is deactivated",
    "kicked",
    "forbidden",
    "not enough rights",
    "peer_id_invalid",
    "chat_id is empty",
)
_TOKEN_MARKERS = ("unauthorized", "invalid token", "token is invalid", "not found")

TELEGRAM_TEXT_LIMIT = 4096


class TelegramBot:
    """One bot token against a Telegram-compatible base URL."""

    def __init__(
        self,
        platform: str,
        token: str,
        base_url: str,
        *,
        capabilities: Capabilities | None = None,
    ) -> None:
        if not token:
            raise ValueError("a bot token is required")
        self.platform = platform
        self._token = token
        self._base_url = base_url.rstrip("/")
        self.capabilities = capabilities or Capabilities(
            max_text_chars=TELEGRAM_TEXT_LIMIT,
            supports_markdown=False,
            supports_document=True,
            max_file_bytes=50 * 1024 * 1024,
        )

    @property
    def caches_file_uploads(self) -> bool:
        # The bytes go with the send request, so there is no upload to reuse; a retry must attach
        # the document again.
        return False

    def __repr__(self) -> str:
        # A repr that includes the token ends up in logs and tracebacks.
        return f"TelegramBot(platform={self.platform!r}, base={self._base_url!r})"

    def _url(self, method: str) -> str:
        return f"{self._base_url}/bot{self._token}/{method}"

    async def _client(self, *, read_seconds: float) -> httpx.AsyncClient:
        return await client_for(self.platform, read_seconds=read_seconds)

    async def _exchange(
        self,
        method: str,
        *,
        body: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        read_seconds: float = 30.0,
    ) -> tuple[SendResult, dict[str, Any] | None]:
        """One exchange with the platform. Never retries, never logs the URL.

        Returns the outcome plus the raw `result` object, which is not the same for every method:
        `sendMessage` carries `message_id`, while `getMe` carries `id`/`username`. Every caller that
        needs more than a message id reads it from the second element.
        """
        try:
            async with await self._client(read_seconds=read_seconds) as client:
                response = await client.post(self._url(method), data=body, files=files)
        except httpx.TimeoutException:
            # The request may well have been received. There is no idempotency key on this API, so
            # a retry could deliver the same report twice; the caller must treat this as unknown.
            return SendResult(
                False, SEND_TIMEOUT_UNKNOWN, detail="no response before timeout"
            ), None
        except httpx.HTTPError:
            # Connect/DNS/TLS failures mean nothing was delivered, so this one is safe to retry.
            return SendResult(False, SEND_PROVIDER_UNREACHABLE, detail="provider unreachable"), None

        payload = self._json(response)
        if response.is_success and payload is not None and payload.get("ok"):
            nested = payload.get("result")
            result: dict[str, Any] = nested if isinstance(nested, dict) else {}
            return (
                SendResult(
                    True,
                    SEND_OK,
                    message_id=str(result.get("message_id")) if result.get("message_id") else None,
                    file_id=self._extract_file_id(result),
                ),
                result,
            )

        return self._classify(response.status_code, payload), None

    async def _post(
        self,
        method: str,
        *,
        body: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        read_seconds: float = 30.0,
    ) -> SendResult:
        """The outcome alone, for the callers that only need to know whether it worked."""
        result, _ = await self._exchange(method, body=body, files=files, read_seconds=read_seconds)
        return result

    def _json(self, response: httpx.Response) -> dict[str, Any] | None:
        try:
            payload = response.json()
        except (json.JSONDecodeError, ValueError):
            return None
        return payload if isinstance(payload, dict) else None

    @staticmethod
    def _extract_file_id(result: dict[str, Any]) -> str | None:
        for key in ("document", "video", "audio", "photo"):
            value = result.get(key)
            if isinstance(value, dict) and value.get("file_id"):
                return str(value["file_id"])
            if (
                isinstance(value, list)
                and value
                and isinstance(value[0], dict)
                and value[0].get("file_id")
            ):
                return str(value[0]["file_id"])
        return None

    def _classify(self, status_code: int, payload: dict[str, Any] | None) -> SendResult:
        description = self._description(payload)
        lowered = description.lower()

        # Some platforms report a failure inside a 200 with `ok: false` and their own error_code.
        provider_code = None
        if payload is not None:
            raw_code = payload.get("error_code")
            provider_code = raw_code if isinstance(raw_code, int) else None

        if status_code == 429 or provider_code == 429:
            return SendResult(
                False,
                SEND_RATE_LIMITED,
                retry_after=self._retry_after(payload),
                detail="rate limited",
            )
        if status_code in (401, 403) and self._looks_like_token(lowered):
            return SendResult(False, SEND_TOKEN_INVALID, detail="bot token rejected")
        if status_code == 413 or "too large" in lowered or "too big" in lowered:
            return SendResult(False, SEND_FILE_TOO_LARGE, detail="file exceeds the platform limit")
        if self._looks_like_chat(lowered):
            return SendResult(False, SEND_CHAT_UNREACHABLE, detail="chat unreachable")
        if status_code >= 500:
            return SendResult(False, SEND_PROVIDER_UNREACHABLE, detail="provider error")
        # Everything else is a plain rejection. `detail` stays a fixed sentence so a provider body
        # that echoes the request URL cannot leak the token into a log or an error message.
        return SendResult(False, SEND_FAILED, detail="provider rejected the request")

    @staticmethod
    def _description(payload: dict[str, Any] | None) -> str:
        if not payload:
            return ""
        value = payload.get("description")
        return value if isinstance(value, str) else ""

    @staticmethod
    def _retry_after(payload: dict[str, Any] | None) -> int | None:
        if not payload:
            return None
        parameters = payload.get("parameters")
        if isinstance(parameters, dict):
            value = parameters.get("retry_after")
            if isinstance(value, int):
                return max(1, min(value, 3600))
        return None

    @staticmethod
    def _looks_like_token(lowered: str) -> bool:
        return any(marker in lowered for marker in _TOKEN_MARKERS)

    @staticmethod
    def _looks_like_chat(lowered: str) -> bool:
        return any(marker in lowered for marker in _CHAT_UNREACHABLE_MARKERS)

    async def get_me(self) -> BotIdentity:
        """`getMe` answers `{id, is_bot, first_name, username}` — not a `message_id`."""
        outcome, result = await self._exchange("getMe")
        if not outcome.ok:
            raise MessengerSendError(code_for(outcome.reason), outcome.detail)
        body = result or {}
        external_id = body.get("id")
        username = body.get("username")
        first_name = body.get("first_name")
        label: str | None = username if isinstance(username, str) else None
        if label is None and isinstance(first_name, str):
            label = first_name
        return BotIdentity(
            external_id=str(external_id) if external_id is not None else "",
            username=username if isinstance(username, str) else None,
            display_name=label,
        )

    async def set_webhook(self, url: str, secret: str | None) -> None:
        body: dict[str, Any] = {"url": url, "allowed_updates": json.dumps(["message"])}
        if self.platform == "telegram":
            # Re-registering is also the repair action for a webhook the platform could not
            # deliver to: dropping the undelivered queue makes the diagnose start from zero
            # instead of redelivering stale updates. Telegram documents the field; the
            # Telegram-shaped Iranian platforms are not confirmed to accept it, so they skip it.
            body["drop_pending_updates"] = "true"
        if secret:
            body["secret_token"] = secret
        result = await self._post("setWebhook", body=body)
        if not result.ok:
            raise MessengerSendError(code_for(result.reason), result.detail)

    async def delete_webhook(self) -> None:
        # Best effort: a token that is already revoked must not block disabling the bot locally.
        await self._post("deleteWebhook")

    async def get_webhook_info(self) -> dict[str, Any]:
        """`getWebhookInfo` — the platform's own view of the endpoint it will call.

        This is the only way to learn *why* a registered webhook is not delivering: whether the
        URL it holds is the current one, how many updates are waiting, and the last error it saw.
        Telegram and Bale both answer it; Rubika has no equivalent, which is why the diagnosis
        falls back to a manual check there.
        """
        outcome, result = await self._exchange("getWebhookInfo", read_seconds=15.0)
        if not outcome.ok:
            raise MessengerSendError(code_for(outcome.reason), outcome.detail)
        return result or {}

    async def send_text(self, chat_id: str, text: str) -> SendResult:
        if len(text) > self.capabilities.max_text_chars:
            return SendResult(
                False, SEND_FAILED, detail="text exceeds the platform limit; split it first"
            )
        return await self._post(
            "sendMessage",
            body={
                "chat_id": chat_id,
                "text": text,
                # A report title is user data; never let the platform render a preview or parse
                # markup out of it.
                "disable_web_page_preview": "true",
                "disable_notification": "false",
            },
        )

    async def edit_text(self, chat_id: str, message_id: str, text: str) -> SendResult:
        """Rewrite one of our own messages. Only the progress reporter calls this."""
        if len(text) > self.capabilities.max_text_chars:
            return SendResult(
                False, SEND_FAILED, detail="text exceeds the platform limit; split it first"
            )
        return await self._post(
            "editMessageText",
            body={
                "chat_id": chat_id,
                "message_id": message_id,
                "text": text,
                "disable_web_page_preview": "true",
            },
        )

    async def send_document(
        self,
        chat_id: str,
        document: OutboundFile,
        caption: str | None = None,
        *,
        file_id: str | None = None,
    ) -> SendResult:
        del file_id  # accepted for the protocol; Telegram uploads inside the send request
        if document.size > self.capabilities.max_file_bytes:
            return SendResult(False, SEND_FILE_TOO_LARGE, detail="file exceeds the platform limit")
        body: dict[str, Any] = {"chat_id": chat_id}
        if caption:
            body["caption"] = caption
        files = {"document": (document.filename, document.content, document.mime_type)}
        return await self._post("sendDocument", body=body, files=files, read_seconds=120.0)

    def normalize_update(self, payload: dict[str, Any]) -> InboundUpdate | None:
        """Parse one `Update`. Returns None for anything this bot does not answer.

        Edits, channel posts, joins and callback queries are dropped rather than guessed at: v1 has
        no keypads and no edited-message handling.
        """
        if not isinstance(payload, dict):
            return None
        message = payload.get("message")
        if not isinstance(message, dict):
            return None
        chat = message.get("chat")
        if not isinstance(chat, dict):
            return None
        chat_id = chat.get("id")
        if chat_id is None:
            return None
        update_id = payload.get("update_id")
        raw_sender = message.get("from")
        sender: dict[str, Any] = raw_sender if isinstance(raw_sender, dict) else {}
        text = message.get("text")
        chat_type = chat.get("type")
        return InboundUpdate(
            platform=self.platform,
            update_id=str(update_id if update_id is not None else message.get("message_id")),
            chat_id=str(chat_id),
            chat_type=str(chat_type) if chat_type else "private",
            platform_user_id=str(sender.get("id")) if sender.get("id") is not None else None,
            text=text if isinstance(text, str) else None,
            message_id=str(message["message_id"]) if message.get("message_id") else None,
            username=chat.get("username") if isinstance(chat.get("username"), str) else None,
            display_name=self._display_name(chat, sender),
            raw={},
        )

    @staticmethod
    def _display_name(chat: dict[str, Any], sender: dict[str, Any]) -> str | None:
        for source in (chat, sender):
            title = source.get("title")
            if isinstance(title, str) and title.strip():
                return title.strip()[:200]
            first = source.get("first_name")
            if isinstance(first, str) and first.strip():
                last = source.get("last_name")
                name = first.strip()
                if isinstance(last, str) and last.strip():
                    name = f"{name} {last.strip()}"
                return name[:200]
        return None
