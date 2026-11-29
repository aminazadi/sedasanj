"""Bound request bodies before they reach a handler (A-03, §11).

Starlette buffers JSON bodies in memory and spools multipart bodies before the
handler's own size checks run, so an oversized body must be refused in the ASGI
layer. JSON and form bodies get a small ceiling; multipart and binary uploads
get the absolute ceiling and are then checked per route by their handlers.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from app.errors import error_body

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]

_BINARY_TYPES = ("multipart/form-data", "application/octet-stream")


class _BodyTooLarge(Exception):
    pass


def _header(headers: list[tuple[bytes, bytes]], name: bytes) -> str:
    for key, value in headers:
        if key.lower() == name:
            return value.decode("latin-1")
    return ""


class BodyLimitMiddleware:
    """Pure ASGI middleware: refuse bodies above the applicable limit with 413."""

    def __init__(self, app: Any, *, json_limit: int, absolute_limit: int) -> None:
        self.app = app
        self.json_limit = json_limit
        self.absolute_limit = absolute_limit

    def _limit(self, headers: list[tuple[bytes, bytes]]) -> int:
        content_type = _header(headers, b"content-type").split(";", 1)[0].strip().lower()
        if content_type in _BINARY_TYPES:
            return self.absolute_limit
        # JSON, form, text and unknown types are parsed in memory: keep them small.
        return self.json_limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = self._limit(scope.get("headers", []))
        declared = _header(scope.get("headers", []), b"content-length")
        if declared.isdigit() and int(declared) > limit:
            await self._reject(scope, send)
            return

        received = 0
        started = False

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise _BodyTooLarge
            return message

        async def tracked_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracked_send)
        except _BodyTooLarge:
            if not started:
                await self._reject(scope, send)

    async def _reject(self, scope: Scope, send: Send) -> None:
        request_id = str(scope.get("state", {}).get("request_id", ""))
        body = json.dumps(
            error_body(
                "request_too_large",
                "the request body is larger than the allowed size",
                False,
                request_id,
            )
        ).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                    (b"x-request-id", request_id.encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
