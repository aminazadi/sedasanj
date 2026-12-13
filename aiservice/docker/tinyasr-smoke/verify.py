"""Verify the reviewed lab inputs before extracting or building anything."""

import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path


def verify(source: Path, target: Path) -> None:
    manifest = json.loads(Path(__file__).with_name("manifest.json").read_text())
    target.mkdir()
    for asset in manifest["artifacts"]:
        path = source / asset["filename"]
        with path.open("rb") as stream:
            if (
                path.stat().st_size != asset["bytes"]
                or hashlib.file_digest(stream, "sha256").hexdigest() != asset["sha256"]
            ):
                raise ValueError(f"tinyasr_checksum_mismatch: verify {path.name} against manifest")
        if "payload" not in asset:
            shutil.copyfile(path, target / path.name)
            continue
        payload = asset["payload"]
        digest = hashlib.sha256()
        size = 0
        with gzip.GzipFile(path, "rb") as stream, (target / payload["filename"]).open("xb") as output:
            while block := stream.read(65536):
                size += len(block)
                if size > payload["bytes"]:
                    raise ValueError(f"tinyasr_checksum_mismatch: oversized {path.name}")
                digest.update(block)
                output.write(block)
            if size != payload["bytes"] or digest.hexdigest() != payload["sha256"]:
                raise ValueError(f"tinyasr_checksum_mismatch: verify decompressed {path.name}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
