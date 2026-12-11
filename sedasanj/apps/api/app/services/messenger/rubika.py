"""Rubika's native bot API — the one platform that is not Telegram-shaped.

The differences that matter, and why this file exists rather than a base-URL constant:

- Envelope is `{"status": "OK", "data": {...}, "dev_message": "..."}`. **There is no `status_det`.**
  Anything other than `status == "OK"` is a failure.
- Sending a document is **three** steps: `requestSendFile` returns an `upload_url` on a *different
  host*; the bytes are POSTed there as multipart field `file`; that returns a `file_id`; then
  `sendFile` is called with the `file_id`. Caching that id on the delivery row means a retry after
  a timeout re-uses the upload instead of pushing a multi-megabyte PDF again.
- A document's text travels as `sendFile(..., text=...)`, not `caption`.
- Inbound does not use `setWebhook`: `updateBotEndpoints` registers **one URL per event type**, so
  the ingress registers at least `ReceiveUpdate`.
- ⚠ The text length limit and the multipart field/size cap for `requestSendFile` are undocumented.
  Every one of those unknowns is isolated in this module so closing them is a one-place edit.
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

BASE_URL = "https://botapi.rubika.ir/v3"

# ⚠ Undocumented. 4000 is the conservative ship value; the lab confirms the real cap.
RUBIKA_TEXT_LIMIT = 4000
RUBIKA_MAX_FILE_BYTES = 50 * 1024 * 1024

# Rubika reports failures with its own vocabulary in `dev_message`; these are the ones that change
# what the caller should do rather than merely that something failed.
_CHAT_MARKERS = ("chat", "user", "bot", "blocked", "kick")
_RATE_MARKERS = ("rate", "too many", "limit")
_FILE_MARKERS = ("size", "large", "big", "volume")
_TOKEN_MARKERS = ("token", "auth", "key")


class RubikaBot:
    """One Rubika bot token."""

    def __init__(self, token: str, *, base_url: str = BASE_URL) -> None:
        if not token:
            raise ValueError("a bot token is required")
        self.platform = "rubika"
        self._token = token
        self._base_url = base_url.rstrip("/")
        self.capabilities = Capabilities(
            max_text_chars=RUBIKA_TEXT_LIMIT,
            supports_markdown=False,
            supports_document=True,
            max_file_bytes=RUBIKA_MAX_FILE_BYTES,
            supports_document_caption=True,
        )

    @property
    def caches_file_uploads(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"RubikaBot(base={self._base_url!r})"

    def _url(self, method: str) -> str:
        return f"{self._base_url}/{self._token}/{method}"

    async def _client(self, *, read_seconds: float) -> httpx.AsyncClient:
        return await client_for(self.platform, read_seconds=read_seconds)

    async def _post(
        self,
        method: str,
        *,
        body: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        read_seconds: float = 30.0,
    ) -> dict[str, Any]:
        """POST to Rubika and return `data` on success. Raises `MessengerSendError` otherwise."""
        try:
            async with await self._client(read_seconds=read_seconds) as client:
                response = await client.post(self._url(method), data=body, files=files)
        except httpx.TimeoutException as exc:
            raise MessengerSendError(SEND_TIMEOUT_UNKNOWN, "no response before timeout") from exc
        except httpx.HTTPError as exc:
            raise MessengerSendError(SEND_PROVIDER_UNREACHABLE, "provider unreachable") from exc

        payload = self._json(response)
        if payload is None:
            if response.status_code >= 500:
                raise MessengerSendError(SEND_PROVIDER_UNREACHABLE, "provider error")
            raise MessengerSendError(SEND_FAILED, "provider returned a malformed response")
        if response.is_success and str(payload.get("status")).upper() == "OK":
            data = payload.get("data")
            return data if isinstance(data, dict) else {}
        raise MessengerSendError(
            self._classify(response.status_code, payload), self._safe_detail(payload)
        )

    def _json(self, response: httpx.Response) -> dict[str, Any] | None:
        try:
            payload = response.json()
        except (json.JSONDecodeError, ValueError):
            return None
        return payload if isinstance(payload, dict) else None

    @staticmethod
    def _safe_detail(payload: dict[str, Any]) -> str:
        """A short sentence, never the raw `dev_message`.

        `dev_message` is developer-facing and may echo the request, so it is not forwarded verbatim;
        it is reduced to one of a fixed set of sentences a caller can act on.
        """
        message = payload.get("dev_message")
        lowered = message.lower() if isinstance(message, str) else ""
        if any(marker in lowered for marker in _TOKEN_MARKERS):
            return "bot token rejected"
        if any(marker in lowered for marker in _FILE_MARKERS):
            return "file exceeds the platform limit"
        if any(marker in lowered for marker in _RATE_MARKERS):
            return "rate limited"
        if any(marker in lowered for marker in _CHAT_MARKERS):
            return "chat unreachable"
        return "provider rejected the request"

    def _classify(self, status_code: int, payload: dict[str, Any]) -> str:
        message = payload.get("dev_message")
        lowered = message.lower() if isinstance(message, str) else ""
        if status_code == 429 or any(marker in lowered for marker in _RATE_MARKERS):
            return SEND_RATE_LIMITED
        if status_code in (401, 403) or any(marker in lowered for marker in _TOKEN_MARKERS):
            return SEND_TOKEN_INVALID
        if any(marker in lowered for marker in _FILE_MARKERS):
            return SEND_FILE_TOO_LARGE
        if any(marker in lowered for marker in _CHAT_MARKERS):
            return SEND_CHAT_UNREACHABLE
        if status_code >= 500:
            return SEND_PROVIDER_UNREACHABLE
        return SEND_FAILED

    async def get_me(self) -> BotIdentity:
        data = await self._post("getMe")
        nested = data.get("bot")
        bot: dict[str, Any] = nested if isinstance(nested, dict) else data
        external_id = bot.get("bot_id") or bot.get("id") or ""
        username = bot.get("username")
        return BotIdentity(
            external_id=str(external_id),
            username=username if isinstance(username, str) else None,
            display_name=bot.get("title") if isinstance(bot.get("title"), str) else None,
        )

    async def set_webhook(self, url: str, secret: str | None) -> None:
        """Register the update endpoint.

        Rubika has no single webhook URL and no `secret_token` parameter, so the secret travels in
        the query string of `url` (the ingress verifies it in constant time). `updateBotEndpoints`
        takes a list, and one event type is enough for v1.
        """
        body = {
            "url": url,
            "type": "ReceiveUpdate",
        }
        await self._post("updateBotEndpoints", body=body)
        del secret  # already embedded in `url` by the caller

    async def delete_webhook(self) -> None:
        # There is no delete call; an empty value clears the registered endpoint.
        try:
            await self._post("updateBotEndpoints", body={"url": "", "type": "ReceiveUpdate"})
        except MessengerSendError:
            # Best effort, exactly like the Telegram adapter's deleteWebhook.
            return

    async def send_text(self, chat_id: str, text: str) -> SendResult:
        if len(text) > self.capabilities.max_text_chars:
            return SendResult(
                False, SEND_FAILED, detail="text exceeds the platform limit; split it first"
            )
        try:
            data = await self._post("sendMessage", body={"chat_id": chat_id, "text": text})
        except MessengerSendError as exc:
            return SendResult(False, exc.reason, detail=exc.detail)
        return SendResult(True, SEND_OK, message_id=self._message_id(data))

    async def edit_text(self, chat_id: str, message_id: str, text: str) -> SendResult:
        """Rewrite one of our own messages via Rubika's `editMessageText` (⚠ not lab-confirmed)."""
        if len(text) > self.capabilities.max_text_chars:
            return SendResult(
                False, SEND_FAILED, detail="text exceeds the platform limit; split it first"
            )
        try:
            await self._post(
                "editMessageText",
                body={"chat_id": chat_id, "message_id": message_id, "text": text},
            )
        except MessengerSendError as exc:
            return SendResult(False, exc.reason, detail=exc.detail)
        return SendResult(True, SEND_OK)

    async def send_document(
        self,
        chat_id: str,
        document: OutboundFile,
        caption: str | None = None,
        *,
        file_id: str | None = None,
    ) -> SendResult:
        """Upload once, send with `file_id`; a retry passes back the id it already has.

        The upload is the expensive half (a 2 MB PDF to another host, up to 120 s), and the delivery
        row keeps the id for exactly this: a retry after a `sendFile` failure re-sends without
        pushing the bytes again. The caller must only reuse an id from a *successful* upload.
        """
        if document.size > self.capabilities.max_file_bytes:
            return SendResult(False, SEND_FILE_TOO_LARGE, detail="file exceeds the platform limit")
        if not file_id:
            try:
                file_id = await self._upload(document)
            except MessengerSendError as exc:
                return SendResult(False, exc.reason, detail=exc.detail)
        body: dict[str, Any] = {"chat_id": chat_id, "file_id": file_id}
        if caption:
            # Rubika names this `text` for files; there is no `caption` field.
            body["text"] = caption
        try:
            data = await self._post("sendFile", body=body, read_seconds=120.0)
        except MessengerSendError as exc:
            return SendResult(False, exc.reason, detail=exc.detail)
        return SendResult(True, SEND_OK, message_id=self._message_id(data), file_id=file_id)

    async def _upload(self, document: OutboundFile) -> str:
        """requestSendFile -> POST bytes to the returned upload_url -> file_id.

        The upload URL is on a different host from the API, so it cannot be built from the base URL;
        it must be taken from the response.
        """
        data = await self._post("requestSendFile", body={"type": "File"}, read_seconds=60.0)
        upload_url = data.get("upload_url")
        if not isinstance(upload_url, str) or not upload_url:
            raise MessengerSendError(SEND_FAILED, "the platform did not return an upload URL")
        # The upload host is returned by the platform itself. It is never derived from user input,
        # but it is also never followed through a redirect.
        files = {"file": (document.filename, document.content, document.mime_type)}
        try:
            async with await self._client(read_seconds=120.0) as client:
                response = await client.post(upload_url, files=files)
        except httpx.TimeoutException as exc:
            raise MessengerSendError(SEND_TIMEOUT_UNKNOWN, "upload timed out") from exc
        except httpx.HTTPError as exc:
            raise MessengerSendError(SEND_PROVIDER_UNREACHABLE, "upload unreachable") from exc

        payload = self._json(response)
        if payload is None or str(payload.get("status")).upper() != "OK":
            raise MessengerSendError(
                SEND_FAILED if response.status_code < 500 else SEND_PROVIDER_UNREACHABLE,
                "the upload was rejected",
            )
        nested = payload.get("data")
        body: dict[str, Any] = nested if isinstance(nested, dict) else payload
        file_id = body.get("file_id")
        if not isinstance(file_id, str) or not file_id:
            raise MessengerSendError(SEND_FAILED, "the upload returned no file id")
        return file_id

    @staticmethod
    def _message_id(data: dict[str, Any]) -> str | None:
        value = data.get("message_id")
        return str(value) if value is not None else None

    def normalize_update(self, payload: dict[str, Any]) -> InboundUpdate | None:
        """Parse one `receiveUpdate`. Returns None for shapes this bot does not answer.

        Rubika nests the message under `update.message`; `sender_id` is optional in some payloads.
        """
        if not isinstance(payload, dict):
            return None
        update = payload.get("update")
        if not isinstance(update, dict):
            return None
        message = update.get("message")
        if not isinstance(message, dict):
            return None
        chat_id = message.get("chat_id")
        sender_id = message.get("sender_id")
        if chat_id is None:
            return None
        text = message.get("text")
        # `sender_id` is Rubika's user id, not a handle. Leaving `username` empty is correct: the
        # panel shows the id, and inventing a `@name` from it would be wrong.
        return InboundUpdate(
            platform=self.platform,
            update_id=str(payload.get("update_id") or message.get("message_id") or sender_id),
            chat_id=str(chat_id),
            chat_type=self._chat_type(update),
            platform_user_id=str(sender_id) if sender_id is not None else None,
            text=text if isinstance(text, str) else None,
            message_id=(
                str(message["message_id"]) if message.get("message_id") is not None else None
            ),
            username=None,
            display_name=None,
            raw={},
        )

    @staticmethod
    def _chat_type(update: dict[str, Any]) -> str:
        kind = update.get("type")
        if isinstance(kind, str):
            lowered = kind.lower()
            if "group" in lowered:
                return "group"
            if "channel" in lowered:
                return "channel"
        return "private"


def code_for_reason(reason: str) -> str:
    return code_for(reason)
