"""Runnable checksum regression: python -I aiservice/tests/test_tinyasr_lab_inputs.py."""

import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def test_verifier() -> None:
    verifier = Path(__file__).resolve().parents[1] / "docker/tinyasr-smoke/verify.py"
    spec = importlib.util.spec_from_file_location("verify_lab_inputs", verifier)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    raw = b"demo payload"
    compressed = gzip.compress(raw)
    asset = {
        "filename": "demo.gz",
        "bytes": len(compressed),
        "sha256": hashlib.sha256(compressed).hexdigest(),
        "payload": {
            "filename": "demo",
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
    }
    with TemporaryDirectory() as directory:
        source = Path(directory)
        module.__file__ = str(source / "verify.py")
        manifest = source / "manifest.json"
        manifest.write_text(json.dumps({"artifacts": [asset]}))
        artifact = source / "demo.gz"
        artifact.write_bytes(compressed)
        module.verify(source, source / "valid")
        assert (source / "valid/demo").read_bytes() == raw

        artifact.write_bytes(compressed[:-1] + bytes([compressed[-1] ^ 1]))
        try:
            module.verify(source, source / "corrupt")
        except ValueError as exc:
            assert "tinyasr_checksum_mismatch" in str(exc)
            assert not (source / "corrupt/demo").exists()
        else:
            raise AssertionError("accepted corrupt input of the correct size")

        artifact.write_bytes(compressed)
        asset["payload"]["bytes"] -= 1
        manifest.write_text(json.dumps({"artifacts": [asset]}))
        try:
            module.verify(source, source / "oversized")
        except ValueError as exc:
            assert "tinyasr_checksum_mismatch" in str(exc)
            assert (source / "oversized/demo").stat().st_size == 0
        else:
            raise AssertionError("accepted payload that exceeded its size limit")


if __name__ == "__main__":
    test_verifier()
