"""Install the approved mirror bundle from local files, without network access."""

import argparse
import gzip
import hashlib
import io
import os
import sys
import tempfile
from pathlib import Path

# Support python -I from outside the verified artifact directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from asr_service.domain.catalog import TINYASR_EN_FA, TINYASR_EN_FA_COMMIT, TINYASR_EN_FA_PAYLOADS


def provision(source: Path, models: Path) -> None:
    target = models / TINYASR_EN_FA.id
    if target.exists() or target.is_symlink():
        raise FileExistsError("Bundle already exists; use an empty staging model root")
    with tempfile.TemporaryDirectory(prefix=".tinyasr-", dir=models) as scratch:
        stage = Path(scratch) / TINYASR_EN_FA.id
        stage.mkdir()
        for artifact, (_, size, digest) in zip(
            TINYASR_EN_FA.files, TINYASR_EN_FA_PAYLOADS, strict=True
        ):
            with (source / artifact.filename).open("rb") as stream:
                data = stream.read((artifact.expected_size or 0) + 1)
            if len(data) != artifact.expected_size or hashlib.sha256(data).hexdigest() != artifact.sha256:
                raise ValueError(f"Invalid compressed artifact: {artifact.filename}")
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                payload = stream.read(size + 1)
            if len(payload) != size or hashlib.sha256(payload).hexdigest() != digest:
                raise ValueError(f"Invalid model payload: {artifact.filename}")
            (stage / artifact.filename).write_bytes(data)
        (stage / ".complete").write_text(TINYASR_EN_FA_COMMIT + "\n", encoding="ascii")
        os.rename(stage, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("models", type=Path)
    args = parser.parse_args()
    provision(args.source, args.models)
