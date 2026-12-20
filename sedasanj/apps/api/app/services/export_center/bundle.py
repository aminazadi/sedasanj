"""Streaming ZIP bundle writer used by every export kind.

Entries are written one at a time straight from object storage or from small
in-memory blobs, so a multi-gigabyte call bundle never sits in RAM. The byte
limit is enforced on source bytes as they are copied, not on the final archive
size, because the archive can only be measured after it is complete.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from app.errors import ApiError
from app.services.storage import Storage

MB = 1024 * 1024
MAX_NAME_LENGTH = 200


def too_large() -> ApiError:
    return ApiError(
        "export_too_large",
        "حجم یا تعداد داده‌های انتخاب‌شده از سقف خروجی بیشتر است؛ بازه را کوتاه‌تر کنید.",
    )


def storage_unavailable() -> ApiError:
    return ApiError(
        "export_storage_unavailable",
        "خواندن یا نوشتن فایل خروجی انجام نشد؛ چند دقیقه بعد دوباره تلاش کنید.",
        retryable=True,
    )


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def safe_name(name: str) -> str:
    """Keep a flat-ish archive path: no absolutes, no traversal, bounded length."""
    normalized = name.replace("\\", "/").strip("/")
    parts = [part for part in normalized.split("/") if part not in ("", ".", "..")]
    safe = "/".join(parts) or "file"
    if len(safe) > MAX_NAME_LENGTH:
        head, _, tail = safe.rpartition("/")
        keep = MAX_NAME_LENGTH - len(head) - 1 if head else MAX_NAME_LENGTH
        safe = f"{head}/{tail[-keep:]}" if head else tail[-MAX_NAME_LENGTH:]
    return safe.replace("\x00", "")


class BundleWriter:
    """A bounded ZIP writer. Use as a context manager; close finalizes the archive."""

    def __init__(self, path: Path, *, byte_limit: int) -> None:
        self.path = path
        self.byte_limit = byte_limit
        self.bytes = 0
        self.entries = 0
        self._archive = ZipFile(
            path, "w", compression=ZIP_DEFLATED, compresslevel=1, allowZip64=True
        )

    def __enter__(self) -> BundleWriter:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._archive.close()

    def _info(self, name: str, *, stored: bool) -> ZipInfo:
        # A fixed timestamp keeps repeated exports of the same data reproducible.
        info = ZipInfo(safe_name(name), date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = ZIP_STORED if stored else ZIP_DEFLATED
        info.external_attr = 0o600 << 16
        return info

    def _reserve(self, size: int) -> None:
        if self.bytes + size > self.byte_limit:
            raise too_large()
        self.bytes += size

    def add_bytes(self, name: str, data: bytes, *, stored: bool = False) -> None:
        self._reserve(len(data))
        with self._archive.open(self._info(name, stored=stored), "w", force_zip64=True) as dest:
            dest.write(data)
        self.entries += 1

    def add_text(self, name: str, text: str) -> None:
        self.add_bytes(name, text.encode("utf-8"))

    def add_json(self, name: str, value: Any) -> None:
        self.add_bytes(name, json_bytes(value))

    def add_file(self, name: str, source: Path, *, stored: bool = False) -> None:
        size = source.stat().st_size
        self._reserve(size)
        info = self._info(name, stored=stored)
        with source.open("rb") as src, self._archive.open(info, "w", force_zip64=True) as dest:
            shutil.copyfileobj(src, dest, MB)
        self.entries += 1

    async def add_storage(
        self, name: str, storage: Storage, key: str, *, stored: bool = True
    ) -> None:
        info = self._info(name, stored=stored)
        try:
            with self._archive.open(info, "w", force_zip64=True) as dest:
                async for chunk in storage.iter_chunks(key):
                    self._reserve(len(chunk))
                    dest.write(chunk)
        except ApiError:
            raise
        except Exception as exc:
            raise storage_unavailable() from exc
        self.entries += 1

    def add_manifest(self, value: Any) -> None:
        self.add_json("manifest.json", value)
