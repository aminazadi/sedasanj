"""ctypes binding to libtinyasr, the engine behind the Shenava tinyasr models.

The shared library is built by the Dockerfile from a pinned commit of
https://github.com/dkaraush/tinyasr (GPL-3.0-or-later; see LICENSE there). The engine ships no
Python package, so this module declares the C API from include/tinyasr.h by hand:

* ``tinyasr_load`` copies the recognizer (.tzf) and Silero VAD files into memory and returns
  ``tinyasr_models``; ``tinyasr_free`` releases them.
* ``tinyasr_file_new`` / ``tinyasr_file_next`` run the full-context pass over a whole recording and
  return pieces of final words as JSON ``[{"text", "start", "end"}]``.

inference.py caches one ``TinyAsrModel`` per model id and serializes calls with its per-model lock,
so this module needs no lock of its own.
"""

from __future__ import annotations

import ctypes
import gzip
import hashlib
import json
import math
import os
import threading
from pathlib import Path

import numpy as np

SAMPLE_RATE = 16000
BEAM = 4


class TinyAsrError(RuntimeError):
    """The tinyasr library is missing, or a model could not be loaded or decoded."""


def _library_path() -> str:
    return os.getenv("ASR_TINYASR_LIBRARY", "libtinyasr.so")


def _model_bytes(path: Path) -> bytes:
    """Recognizer bytes, decompressed when the artifact is stored gzip'd (models/*.tzf.gz)."""
    data = Path(path).read_bytes()
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def _piece_segment(piece: list[dict]) -> dict | None:
    """One engine piece of word rows -> one API segment, or None when it has no text."""
    text = " ".join(str(word.get("text", "")) for word in piece).strip()
    if not text:
        return None
    return {"text": text, "start": float(piece[0]["start"]), "end": float(piece[-1]["end"])}


class _Library:
    """The loaded shared object with the C signatures from include/tinyasr.h."""

    def __init__(self, path: str):
        try:
            self.lib = ctypes.CDLL(path)
        except OSError as exc:
            raise TinyAsrError(
                f"libtinyasr could not be loaded from {path!r}: build it with the Dockerfile's "
                "tinyasr stage, or set ASR_TINYASR_LIBRARY to an existing libtinyasr.so"
            ) from exc
        lib = self.lib
        lib.tinyasr_version.restype = ctypes.c_uint32
        lib.tinyasr_load.restype = ctypes.c_void_p
        lib.tinyasr_load.argtypes = [
            ctypes.c_char_p,
            ctypes.c_size_t,
            ctypes.c_char_p,
            ctypes.c_size_t,
            ctypes.c_char_p,
            ctypes.c_size_t,
        ]
        lib.tinyasr_set_threads.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        lib.tinyasr_free.argtypes = [ctypes.c_void_p]
        lib.tinyasr_file_new.restype = ctypes.c_void_p
        lib.tinyasr_file_new.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_float),
            ctypes.c_size_t,
            ctypes.c_char_p,
            ctypes.c_uint32,
        ]
        lib.tinyasr_file_next.restype = ctypes.c_char_p
        lib.tinyasr_file_next.argtypes = [ctypes.c_void_p]
        lib.tinyasr_file_free.argtypes = [ctypes.c_void_p]


_library: _Library | None = None
_library_lock = threading.Lock()


def _lib() -> _Library:
    """Load the shared object once per process (tests replace the module global)."""
    global _library
    with _library_lock:
        if _library is None:
            _library = _Library(_library_path())
        return _library


class TinyAsrModel:
    """One loaded recognizer plus its Silero VAD, ready for full-context file decoding."""

    def __init__(
        self, model_dir: Path, vad_path: Path, *, threads: int = 0, recognizer: Path | None = None,
        pinned_bundle: bool = False,
    ):
        root = Path(model_dir)
        recognizers = [recognizer] if recognizer is not None else sorted(root.glob("*.tzf"))
        if not recognizers:
            raise TinyAsrError(f"no .tzf recognizer in {root}; reinstall the model")
        if not Path(vad_path).is_file():
            raise TinyAsrError(
                f"Silero VAD is missing at {vad_path}; install the silero-vad model first"
            )
        self._handle: int | None = None
        if pinned_bundle:
            from asr_service.domain.catalog import TINYASR_EN_FA, TINYASR_EN_FA_PAYLOADS

            library = os.getenv("ASR_TINYASR_EN_FA_LIBRARY", "libtinyasr-en-fa.so")
            self._lib = _Library(library).lib
            if self._lib.tinyasr_version() != 7:
                raise TinyAsrError("ASR-TINYASR-0001: install the pinned ABI 7 library")
            validated = []
            for artifact, (_, size, digest) in zip(
                TINYASR_EN_FA.files, TINYASR_EN_FA_PAYLOADS, strict=True
            ):
                with (root / artifact.filename).open("rb") as source:
                    compressed = source.read((artifact.expected_size or 0) + 1)
                if (len(compressed) != artifact.expected_size
                        or hashlib.sha256(compressed).hexdigest() != artifact.sha256):
                    raise TinyAsrError("ASR-TINYASR-0001: reprovision the pinned model bundle")
                import io

                with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as payload:
                    data = payload.read(size + 1)
                if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                    raise TinyAsrError("ASR-TINYASR-0001: reprovision the pinned model bundle")
                validated.append(data)
            asr, vad = validated
        else:
            self._lib = _lib().lib
            asr = _model_bytes(recognizers[0])
            vad = _model_bytes(Path(vad_path))
        error = ctypes.create_string_buffer(1024)
        handle = self._lib.tinyasr_load(asr, len(asr), vad, len(vad), error, len(error))
        if not handle:
            reason = error.value.decode("utf-8", "replace") or "unknown reason"
            raise TinyAsrError(f"tinyasr could not load {recognizers[0].name}: {reason}")
        self._handle = int(handle)
        if threads > 0:
            self._lib.tinyasr_set_threads(self._handle, threads)

    def segments(self, samples: np.ndarray, *, include_words: bool = False) -> list[dict]:
        """Segments for 16 kHz mono float audio; opt in to native word times in seconds."""
        if self._handle is None:
            raise TinyAsrError("the tinyasr model was already closed")
        pcm = np.ascontiguousarray(samples, dtype=np.float32).reshape(-1)
        if pcm.size == 0:
            return []
        pointer = pcm.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        file_handle = self._lib.tinyasr_file_new(self._handle, pointer, pcm.size, None, BEAM)
        if not file_handle:
            raise TinyAsrError("tinyasr could not start decoding the audio")
        try:
            segments: list[dict] = []
            while True:
                raw = self._lib.tinyasr_file_next(file_handle)
                if not raw:
                    break
                piece = json.loads(raw.decode("utf-8"))
                if include_words:
                    for word in piece:
                        start = word.get("start")
                        end = word.get("end")
                        if (
                            type(start) not in (int, float)
                            or type(end) not in (int, float)
                            or not 0 <= start <= end < math.inf
                        ):
                            raise TinyAsrError(
                                "tinyasr_invalid_word_timing: verify the model and library versions"
                            )
                segment = _piece_segment(piece)
                if segment is not None:
                    if include_words:
                        segment["words"] = piece
                    segments.append(segment)
            return segments
        finally:
            self._lib.tinyasr_file_free(file_handle)

    def text(self, samples: np.ndarray) -> str:
        return " ".join(segment["text"] for segment in self.segments(samples))

    def close(self) -> None:
        if self._handle is not None:
            self._lib.tinyasr_free(self._handle)
            self._handle = None

    def __del__(self) -> None:  # the C models are not Python objects
        try:
            self.close()
        except Exception:
            pass


class InvalidTinyAsrAudio(TinyAsrError):
    """Input does not satisfy the pinned model's WAV contract."""


def transcribe_pinned_wav(path, engine, on_event):
    """Bounded mono call windows with native word ownership by start sample."""
    import soundfile as sf

    window, context = 30 * SAMPLE_RATE, SAMPLE_RATE
    result = []
    try:
        source = sf.SoundFile(path)
    except (OSError, sf.SoundFileError) as exc:
        raise InvalidTinyAsrAudio("ASR-TINYASR-0002: verify the WAV container and retry") from exc
    with source as audio:
        if (audio.format not in {"WAV", "WAVEX"} or audio.channels != 1
                or audio.samplerate not in {8000, 16000, 32000, 48000}
                or not 0 < audio.frames <= audio.samplerate * 8 * 3600):
            raise InvalidTinyAsrAudio("ASR-TINYASR-0002: supply a mono WAV no longer than eight hours")
        rate, frames = audio.samplerate, audio.frames
        total = frames * SAMPLE_RATE // rate
        for start in range(0, total, window):
            on_event("Decoding TinyASR window")
            end = min(start + window, total)
            left, right = max(0, start - context), min(total, end + context)
            frame_left = left * rate // SAMPLE_RATE
            frame_right = min(frames, (right * rate + SAMPLE_RATE - 1) // SAMPLE_RATE)
            audio.seek(frame_left)
            pcm = audio.read(frame_right - frame_left, dtype="float32")
            if len(pcm) != frame_right - frame_left or not np.isfinite(pcm).all():
                raise InvalidTinyAsrAudio("ASR-TINYASR-0002: verify WAV samples and retry")
            if rate != SAMPLE_RATE:
                positions = np.arange(left, right, dtype=np.float64) * rate / SAMPLE_RATE - frame_left
                pcm = np.interp(positions, np.arange(len(pcm)), pcm).astype(np.float32)
            for segment in engine.segments(np.clip(pcm, -1, 1), include_words=True):
                words = []
                for word in segment["words"]:
                    first = left + round(word["start"] * SAMPLE_RATE)
                    last = min(total, left + round(word["end"] * SAMPLE_RATE))
                    if start <= first < end and last > first and word.get("text", "").strip():
                        words.append({**word, "start": first / SAMPLE_RATE, "end": last / SAMPLE_RATE})
                if words:
                    result.append({"id": len(result), "start": words[0]["start"],
                                   "end": max(word["end"] for word in words),
                                   "text": " ".join(word["text"] for word in words), "words": words})
    return result, frames / rate


def read_audio_16k(path: str | Path) -> np.ndarray:
    """Decode any container the runtime supports (ffmpeg via PyAV) to mono 16 kHz float32."""
    import av

    chunks: list[np.ndarray] = []
    with av.open(str(path)) as container:
        stream = next((s for s in container.streams if s.type == "audio"), None)
        if stream is None:
            raise TinyAsrError(f"{path} has no audio stream")
        resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
        for frame in container.decode(stream):
            for resampled in resampler.resample(frame):
                chunks.append(resampled.to_ndarray().reshape(-1))
        for resampled in resampler.resample(None):
            chunks.append(resampled.to_ndarray().reshape(-1))
    if not chunks:
        raise TinyAsrError(f"{path} decoded to no audio samples")
    return np.concatenate(chunks).astype(np.float32, copy=False)
