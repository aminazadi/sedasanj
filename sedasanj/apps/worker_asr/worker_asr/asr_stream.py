"""Internal ASR control client for lab jobs with pre-staged private audio."""

from __future__ import annotations

import asyncio
import json
import random
import ssl
from collections.abc import AsyncIterable
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake, InvalidStatus
from websockets.typing import Subprotocol

from app.services.provider_errors import ProviderError

PROTOCOL = Subprotocol("sedasanj.asr.v1")


class _DirectConnect(connect):
    def process_redirect(self, exc: Exception) -> Exception:
        return exc


class AsrStreamClient:
    """One reusable WSS connection; serialize RPCs, not inference jobs."""

    def __init__(self, url: str, api_key: str) -> None:
        target = urlsplit(url)
        if (
            target.scheme != "wss"
            or not target.hostname
            or target.username is not None
            or target.path != "/internal/v1/asr/stream"
            or target.query
            or target.fragment
            or not api_key
        ):
            raise ValueError("Configure a private WSS ASR endpoint and a tenant-specific key.")
        self._url, self._key = url, api_key
        self._upload_base = f"https://{target.netloc}/internal/v1/asr/uploads"
        self._connection: ClientConnection | None = None
        self._lock = asyncio.Lock()

    async def stage(
        self, upload_id: UUID, chunks: AsyncIterable[bytes], size: int, digest: str
    ) -> None:
        try:
            async with httpx.AsyncClient(
                trust_env=False,
                follow_redirects=False,
                timeout=25,
                verify=ssl.create_default_context(),
            ) as http:
                reply = await http.put(
                    f"{self._upload_base}/{upload_id.hex}",
                    content=chunks,
                    headers={
                        "Authorization": f"Bearer {self._key}",
                        "Content-Type": "audio/wav",
                        "Content-Length": str(size),
                        "X-Audio-Sha256": digest,
                    },
                )
        except httpx.HTTPError:
            raise ProviderError(
                "asr_stream_unavailable", "اتصال HTTPS فضای بارگذاری را بررسی کنید."
            ) from None
        if reply.status_code != 204:
            retryable = reply.status_code == 429 or reply.status_code >= 500
            raise ProviderError(
                "asr_stream_unavailable" if retryable else "asr_stream_rejected",
                "دسترسی بارگذاری خصوصی، هش فایل و ظرفیت سرویس را بررسی کنید.",
                retryable=retryable,
            )

    async def close(self) -> None:
        async with self._lock:
            await self._close()

    async def _close(self) -> None:
        if self._connection is not None:
            connection, self._connection = self._connection, None
            await connection.close()

    async def _request(self, request: dict[str, Any]) -> dict[str, Any]:
        connection = self._connection
        if connection is None:
            connection = self._connection = await _DirectConnect(
                self._url,
                additional_headers={"Authorization": f"Bearer {self._key}"},
                subprotocols=[PROTOCOL],
                proxy=None,
                compression=None,
                open_timeout=5,
                close_timeout=2,
                max_size=256 * 1024,
                max_queue=4,
            )
            hello = json.loads(await connection.recv())
            if (
                connection.subprotocol != PROTOCOL
                or not isinstance(hello, dict)
                or hello.get("type") != "hello"
                or hello.get("protocol") != PROTOCOL
            ):
                raise ValueError("Invalid ASR socket handshake")
        await connection.send(json.dumps(request))
        reply = json.loads(await connection.recv())
        if not isinstance(reply, dict) or reply.get("request_id") != request["request_id"]:
            raise ValueError("Invalid ASR socket reply")
        if (
            "job_id" in request
            and reply.get("type") != "error"
            and reply.get("job_id") != request["job_id"]
        ):
            raise ValueError("Invalid ASR socket job ID")
        return reply

    async def request(self, kind: str, **fields: str) -> dict[str, Any]:
        request = {**fields, "type": kind, "request_id": uuid4().hex}
        allowed = {
            "submit": {"accepted"},
            "subscribe": {"progress", "terminal"},
            "cancel": {"progress", "terminal"},
            "get_result": {"result"},
        }[kind]
        for attempt in range(3):
            async with self._lock:
                try:
                    async with asyncio.timeout(12):
                        reply = await self._request(request)
                    if reply.get("type") == "error":
                        busy = reply.get("code") == "asr_stream_busy"
                        if not busy:
                            raise ProviderError(
                                "asr_stream_rejected",
                                "درخواست سوکت رد شد؛ دسترسی، شناسه و وضعیت کار را بررسی کنید.",
                                retryable=False,
                            )
                    elif reply.get("type") in allowed:
                        return reply
                    else:
                        raise ValueError("Unexpected ASR socket reply")
                except asyncio.CancelledError:
                    await self._close()
                    raise
                except (TypeError, ValueError, InvalidHandshake) as exc:
                    await self._close()
                    if not isinstance(exc, InvalidStatus) or exc.response.status_code not in {
                        429,
                        502,
                        503,
                        504,
                    }:
                        raise ProviderError(
                            "asr_stream_rejected",
                            "اتصال سوکت پذیرفته نشد؛ نشانی، TLS و تنظیمات سرویس را بررسی کنید.",
                            retryable=False,
                        ) from None
                except (ConnectionClosed, OSError, TimeoutError):
                    await self._close()
            if attempt < 2:
                await asyncio.sleep(0.25 * 2**attempt + random.uniform(0, 0.15))
        raise ProviderError(
            "asr_stream_unavailable",
            "سوکت سرویس در دسترس نیست؛ اتصال را بررسی و درخواست را با همان کلید تکرار کنید.",
            retryable=True,
        )
