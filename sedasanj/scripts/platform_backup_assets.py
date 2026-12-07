"""Capture or safely extract the deployment's configured model assets."""

from __future__ import annotations

import hashlib
import json
import sys
import tarfile
from pathlib import Path
from typing import Any

WATCHED = (
    ("worker-asr", "/models", "models"),
    ("client", "/app/jalase-negar-models", "jalase-models"),
)


def capture(config: dict[str, Any], target: Path) -> None:
    inventory = []
    for service, mount, label in WATCHED:
        sources = [
            Path(item["source"])
            for item in config["services"].get(service, {}).get("volumes", [])
            if item.get("type") == "bind" and item["target"] == mount
        ]
        for source in sources:
            if not source.is_dir():
                raise ValueError(f"configured model directory is unavailable: {label}")
            with tarfile.open(target / f"{label}.tar", "w") as archive:
                for path in sorted(source.rglob("*")):
                    relative = path.relative_to(source)
                    # The pinned emotion model cache is rebuilt by the worker.
                    if relative.parts[0] == "emotion-cache":
                        continue
                    if path.is_symlink() or not (path.is_dir() or path.is_file()):
                        raise ValueError(f"unsupported model asset entry: {label}")
                    if path.is_file():
                        with path.open("rb") as stream:
                            sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
                        inventory.append(
                            {
                                "component": label,
                                "name": relative.as_posix(),
                                "sha256": sha256,
                            }
                        )
                        archive.add(path, arcname=relative.as_posix(), recursive=False)
    (target / "model-inventory.json").write_text(json.dumps(inventory), encoding="utf-8")


def extract(source: Path, target: Path) -> None:
    target.mkdir(mode=0o700, exist_ok=False)
    for name in ("deploy", "models", "jalase-models"):
        path = source / f"{name}.tar"
        if path.is_file():
            directory = target / name
            directory.mkdir(mode=0o700)
            with tarfile.open(path) as archive:
                if any(not (entry.isfile() or entry.isdir()) for entry in archive):
                    raise ValueError("unsupported deployment archive entry")
                archive.extractall(directory, filter="data")
    inventory = json.loads((source / "model-inventory.json").read_bytes())
    for item in inventory:
        candidate = target / item["component"] / item["name"]
        if not candidate.resolve().is_relative_to(target.resolve()):
            raise ValueError("invalid model inventory location")
        with candidate.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]:
                raise ValueError("restored model checksum differs")


def main() -> None:
    command = sys.argv[1]
    if command == "capture":
        capture(json.load(sys.stdin), Path(sys.argv[2]))
    elif command == "extract":
        extract(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        raise ValueError("unknown platform asset operation")


if __name__ == "__main__":
    main()
