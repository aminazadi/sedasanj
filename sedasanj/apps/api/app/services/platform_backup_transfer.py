from __future__ import annotations

import contextlib
import ftplib
import hashlib
import ipaddress
import json
import socket
import subprocess
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from app.services.organization_data import ftp
from app.services.platform_backup import BackupPolicy, address_approved

BLOCK = 256 * 1024
PART_BYTES = 1024**3


class TransferError(RuntimeError):
    pass


def transfer_deadline(deadline: float) -> None:
    if time.monotonic() > deadline:
        raise TimeoutError("backup transfer exceeded its deadline")


class Remote(Protocol):
    def upload(self, path: Path, name: str) -> None: ...
    def download(self, name: str, target: Path, limit: int) -> None: ...
    def rename(self, source: str, target: str) -> None: ...
    def delete(self, name: str, *, missing_ok: bool = False) -> None: ...


class FTPRemote:
    def __init__(self, client: ftplib.FTP) -> None:
        self.client = client

    def upload(self, path: Path, name: str) -> None:
        deadline = time.monotonic() + 7200
        with path.open("rb") as stream:
            self.client.storbinary(
                f"STOR {name}", stream, BLOCK, lambda _: transfer_deadline(deadline)
            )

    def download(self, name: str, target: Path, limit: int) -> None:
        deadline = time.monotonic() + 7200
        with target.open("wb") as stream:

            def write(block: bytes) -> None:
                nonlocal limit
                transfer_deadline(deadline)
                limit -= len(block)
                if limit < 0:
                    raise TransferError("remote file is larger than expected")
                stream.write(block)

            try:
                self.client.retrbinary(f"RETR {name}", write, BLOCK)
            except ftplib.error_perm as exc:
                if str(exc).startswith("550"):
                    raise FileNotFoundError(name) from None
                raise

    def rename(self, source: str, target: str) -> None:
        self.client.rename(source, target)

    def delete(self, name: str, *, missing_ok: bool = False) -> None:
        try:
            self.client.delete(name)
        except ftplib.error_perm as exc:
            if not missing_ok or not str(exc).startswith("550"):
                raise


class SFTPRemote:
    def __init__(self, current: BackupPolicy, address: str, directory: Path) -> None:
        destination = current.destination
        assert destination is not None
        self.destination = destination
        ip = f"[{address}]" if ":" in address else address
        host = f"[{destination.host}]" if ":" in destination.host else destination.host
        self.base_url = f"sftp://{host}:{destination.port}{destination.directory.rstrip('/')}/"
        self.config = directory / "curl.conf"
        secret = current.credentials()
        options = {
            "resolve": f"{host}:{destination.port}:{ip}",
            "hostpubsha256": destination.host_fingerprint,
            "user": f"{destination.username}:{secret.password}",
        }
        if secret.private_key:
            key = directory / "identity"
            key.touch(mode=0o600)
            key.write_text(secret.private_key, encoding="utf-8")
            options["key"] = str(key)
            if secret.passphrase:
                options["pass"] = secret.passphrase
        self.config.touch(mode=0o600)
        self.config.write_text(
            "".join(
                f"{option} = {json.dumps(value, ensure_ascii=False)}\n"
                for option, value in options.items()
            ),
            encoding="utf-8",
        )

    def _run(self, *args: str, missing_ok: bool = False) -> None:
        result = subprocess.run(
            [
                "curl",
                "--disable",
                "--config",
                str(self.config),
                "--silent",
                "--globoff",
                "--proto",
                "=sftp",
                "--noproxy",
                "*",
                "--connect-timeout",
                "20",
                "--max-time",
                "7200",
                *args,
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if result.returncode == 78:
            if not missing_ok:
                raise FileNotFoundError("SFTP file not found")
        elif result.returncode:
            raise TransferError("SFTP operation failed")

    def upload(self, path: Path, name: str) -> None:
        self._run("--upload-file", str(path), self.base_url + name)

    def download(self, name: str, target: Path, limit: int) -> None:
        self._run("--max-filesize", str(limit), "--output", str(target), self.base_url + name)

    def _path(self, name: str) -> str:
        return f"{self.destination.directory.rstrip('/')}/{name}"

    def rename(self, source: str, target: str) -> None:
        command = f"rename {self._path(source)} {self._path(target)}"
        self._run("--quote", command, "--head", self.base_url)

    def delete(self, name: str, *, missing_ok: bool = False) -> None:
        optional = "*" if missing_ok else ""
        self._run("--quote", f"{optional}rm {self._path(name)}", "--head", self.base_url)


def pinned_address(host: str, port: int, *, plain: bool) -> str:
    try:
        # IP literals do not need DNS. Names are resolved once per operation.
        try:
            values = [str(ipaddress.ip_address(host))]
        except ValueError:
            values = list(
                dict.fromkeys(
                    str(item[4][0])
                    for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
                )
            )
        if values and all(address_approved(value, plain) for value in values):
            return values[0]
    except (OSError, ValueError):
        pass
    raise TransferError("destination address is unavailable or disallowed")


@contextlib.contextmanager
def connect(current: BackupPolicy) -> Iterator[Remote]:
    destination = current.destination
    if destination is None:
        raise TransferError("destination is not configured")
    address = pinned_address(
        destination.host, destination.port, plain=destination.protocol == "ftp"
    )
    if destination.protocol == "sftp":
        with tempfile.TemporaryDirectory(prefix="cbi-sftp-") as directory:
            yield SFTPRemote(current, address, Path(directory))
        return
    secret = current.credentials()
    target = ftp.Destination(
        destination.protocol,
        destination.host,
        destination.port,
        destination.directory,
        destination.username,
        secret.password,
    )
    with ftp.connect(
        target, allow_plain=destination.protocol == "ftp", pinned_address=address
    ) as client:
        yield FTPRemote(client)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def publish(remote: Remote, path: Path, name: str, scratch: Path) -> None:
    expected = digest(path)
    size = path.stat().st_size
    readback = scratch / "readback"
    temporary = f".{name}.partial"
    try:
        # A previous attempt may already have published this exact part.
        try:
            remote.download(name, readback, size)
            if readback.stat().st_size == size and digest(readback) == expected:
                return
            raise TransferError("existing remote file differs")
        except FileNotFoundError:
            pass
        remote.upload(path, temporary)
        remote.download(temporary, readback, size)
        if readback.stat().st_size != size or digest(readback) != expected:
            raise TransferError("remote verification failed")
        remote.rename(temporary, name)
    finally:
        readback.unlink(missing_ok=True)
        with contextlib.suppress(Exception):
            remote.delete(temporary, missing_ok=True)
