"""Offline native smoke test for short, approved 16 kHz mono WAV fixtures."""

import argparse
import hashlib
import json
import re
import time
import wave
from pathlib import Path

import numpy as np

from .tinyasr import SAMPLE_RATE, TinyAsrError, TinyAsrModel, _lib


def verify_artifact(path: Path, expected: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("tinyasr_invalid_checksum: provide a 64-character lowercase SHA-256")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError("tinyasr_checksum_mismatch: verify the artifact against its manifest")


def read_fixture(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as source:
        frames = source.getnframes()
        if (
            source.getnchannels() != 1
            or source.getsampwidth() != 2
            or source.getframerate() != SAMPLE_RATE
            or not 0 < frames <= 60 * SAMPLE_RATE
        ):
            raise ValueError("tinyasr_fixture_format: use mono PCM16 WAV at 16 kHz, up to 60 seconds")
        pcm = source.readframes(frames)
    if len(pcm) != 2 * frames:
        raise ValueError("tinyasr_fixture_format: replace the truncated WAV fixture")
    return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("model", "vad", "fixture"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    for flag in ("model-sha256", "vad-sha256"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--threads", choices=(1, 2, 4), type=int, default=1)
    args = parser.parse_args()
    try:
        verify_artifact(args.model, args.model_sha256)
        verify_artifact(args.vad, args.vad_sha256)
        samples = read_fixture(args.fixture)
        abi = _lib().lib.tinyasr_version()
        if abi != 7:
            raise ValueError("tinyasr_abi_mismatch: use the library built from the pinned commit")
        started = time.monotonic()
        model = TinyAsrModel(
            args.model.parent, args.vad, threads=args.threads, recognizer=args.model
        )
        load_seconds = time.monotonic() - started
        try:
            started = time.monotonic()
            segments = model.segments(samples, include_words=True)
            decode_seconds = time.monotonic() - started
        finally:
            model.close()
        duration_seconds = samples.size / SAMPLE_RATE
        if not any(
            "؀" <= char <= "ۿ"
            for segment in segments
            for char in segment["text"]
            if char.isalpha()
        ) or any(
            not word["start"] < word["end"] <= duration_seconds
            for segment in segments
            for word in segment["words"]
            if word["text"].strip()
        ):
            raise ValueError("tinyasr_smoke_failed: verify the Persian fixture and native timings")
    except (OSError, ValueError, wave.Error, EOFError, TinyAsrError) as exc:
        parser.exit(1, f"{exc}\n")
    # Do not print transcript or input paths to build logs.
    print(json.dumps({
        "abi": abi,
        "threads": args.threads,
        "load_seconds": load_seconds,
        "decode_seconds": decode_seconds,
        "rtf": decode_seconds / duration_seconds,
        "segments": len(segments),
        "words": sum(len(segment["words"]) for segment in segments),
    }))


if __name__ == "__main__":
    main()
