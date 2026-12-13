"""Pack or reconstruct a platform backup from a signed index and encrypted parts."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict, cast
from uuid import UUID

if TYPE_CHECKING or __package__:
    from . import backup_bundle
else:
    import backup_bundle


class BackupPart(TypedDict):
    name: str
    bytes: int
    sha256: str


class BackupIndex(TypedDict):
    version: int
    id: str
    installation: str
    parts: list[BackupPart]
    size_bytes: int
    sha256: str
    captured_at: str


PART_SIZE = 1024**3
BLOCK = 1024**2
MAX_PARTS = 4096
MAX_INDEX = 2 * BLOCK


def prefix(installation: UUID, run: UUID) -> str:
    return f"sedasanj-{installation.hex}-{run.hex}"


def pack(
    archive: Path,
    target: Path,
    installation: UUID,
    run: UUID,
    *,
    captured_at: datetime | None = None,
) -> BackupIndex:
    name = prefix(installation, run)
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".package-") as directory:
        workspace = Path(directory)
        package = workspace / "package"
        package.mkdir(mode=0o700)
        recipients = backup_bundle.required_env("BACKUP_AGE_RECIPIENTS_FILE")
        parts: list[BackupPart] = []
        whole = hashlib.sha256()
        total = 0
        with subprocess.Popen(
            ["age", "--encrypt", "-R", recipients, str(archive)],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as process:
            assert process.stdout is not None
            try:
                while block := process.stdout.read(BLOCK):
                    number = len(parts) + 1
                    if number > MAX_PARTS:
                        raise ValueError("backup exceeds the packaged size limit")
                    filename = f"{name}-{number:04d}.part"
                    checksum = hashlib.sha256()
                    size = 0
                    with (package / filename).open("xb") as stream:
                        while block:
                            stream.write(block)
                            checksum.update(block)
                            whole.update(block)
                            size += len(block)
                            if size >= PART_SIZE:
                                break
                            block = process.stdout.read(BLOCK)
                        stream.flush()
                        os.fsync(stream.fileno())
                    total += size
                    parts.append({"name": filename, "bytes": size, "sha256": checksum.hexdigest()})
            except BaseException:
                process.kill()
                raise
            if process.wait() or not parts:
                raise ValueError("archive encryption failed")
        body: BackupIndex = {
            "version": 1,
            "id": str(run),
            "installation": str(installation),
            "parts": parts,
            "size_bytes": total,
            "sha256": whole.hexdigest(),
            "captured_at": (captured_at or datetime.now(UTC)).isoformat(),
        }
        payload, signature = workspace / "index", workspace / "index.sig"
        payload.write_bytes(json.dumps(body, separators=(",", ":")).encode())
        backup_bundle.sign(payload, signature)
        backup_bundle.verify_signature(payload, signature)
        envelope = {
            "index": base64.b64encode(payload.read_bytes()).decode(),
            "signature": base64.b64encode(signature.read_bytes()).decode(),
        }
        (package / f"{name}.json").write_text(json.dumps(envelope), encoding="utf-8")
        package.rename(target)
    return body


def read_index(marker: Path, *, verify: bool) -> BackupIndex:
    if marker.is_symlink() or marker.stat().st_size > MAX_INDEX:
        raise ValueError("invalid backup index")
    envelope = json.loads(marker.read_bytes())
    payload = base64.b64decode(envelope["index"], validate=True)
    signature = base64.b64decode(envelope["signature"], validate=True)
    if verify:
        with tempfile.TemporaryDirectory(prefix="cbi-index-") as temp:
            path, sig = Path(temp) / "index", Path(temp) / "signature"
            path.write_bytes(payload)
            sig.write_bytes(signature)
            backup_bundle.verify_signature(path, sig)
    index = cast(BackupIndex, json.loads(payload))
    name = prefix(UUID(index["installation"]), UUID(index["id"]))
    parts = index["parts"]
    if (
        index["version"] != 1
        or marker.name != f"{name}.json"
        or not 1 <= len(parts) <= MAX_PARTS
        or not backup_bundle.HASH.fullmatch(index["sha256"])
    ):
        raise ValueError("invalid backup index")
    for number, part in enumerate(parts, 1):
        if (
            part["name"] != f"{name}-{number:04d}.part"
            or not 0 < part["bytes"] <= PART_SIZE
            or not backup_bundle.HASH.fullmatch(part["sha256"])
        ):
            raise ValueError("invalid backup part")
    if sum(part["bytes"] for part in parts) != index["size_bytes"]:
        raise ValueError("backup size differs from its index")
    return index


def unpack(marker: Path, destination: Path) -> BackupIndex:
    index = read_index(marker, verify=True)
    identity = backup_bundle.required_env("BACKUP_AGE_IDENTITY_FILE")
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".recovery-") as temporary:
        root = Path(temporary)
        sealed = root / "encrypted"
        with sealed.open("xb") as stream:
            for part in index["parts"]:
                source = marker.parent / part["name"]
                if (
                    source.is_symlink()
                    or source.stat().st_size != part["bytes"]
                    or backup_bundle.digest(source) != part["sha256"]
                ):
                    raise ValueError("backup part failed its checksum")
                with source.open("rb") as contents:
                    shutil.copyfileobj(contents, stream)
        if backup_bundle.digest(sealed) != index["sha256"]:
            raise ValueError("archive failed its checksum")
        output = root / "backup.gzip"
        subprocess.run(
            ["age", "--decrypt", "-i", identity, "-o", str(output), str(sealed)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        os.link(output, destination)
    return index


def main() -> None:
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("pack")
    create.add_argument("archive", type=Path)
    create.add_argument("target", type=Path)
    create.add_argument("installation", type=UUID)
    create.add_argument("run", type=UUID)
    create.add_argument("--stamp")
    recover = commands.add_parser("unpack")
    recover.add_argument("marker", type=Path)
    recover.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "pack":
            captured_at = (
                datetime.strptime(args.stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
                if args.stamp
                else None
            )
            result = pack(
                args.archive, args.target, args.installation, args.run, captured_at=captured_at
            )
        else:
            result = unpack(args.marker, args.destination)
        print(result["sha256"])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Platform backup artifact failed ({type(exc).__name__})\n")


if __name__ == "__main__":
    main()
