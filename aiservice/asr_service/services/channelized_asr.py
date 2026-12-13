"""Bounded, independent WAV channels for the internal ASR stream."""

import math
import tempfile
import wave
from pathlib import Path

from asr_service.domain.catalog import TINYASR_EN_FA_ID

from .inference import NoSpeechDetectedError

MAX_AUDIO_BYTES = 16 * 1024 * 1024
MAX_SECONDS = 240


class InvalidStreamAudio(ValueError):
    pass


def transcribe_channels(path, decode, *, mode, model, pipeline):
    channels = 2 if mode == "channelized_call" else 1
    try:
        with wave.open(str(path), "rb") as audio:
            rate, frames = audio.getframerate(), audio.getnframes()
            if (
                audio.getnchannels() != channels
                or audio.getsampwidth() != 2
                or rate not in {8000, 16000}
                or not 0 < frames <= MAX_SECONDS * rate
            ):
                raise InvalidStreamAudio()
            pcm = audio.readframes(frames)
    except (EOFError, wave.Error) as exc:
        raise InvalidStreamAudio() from exc
    if len(pcm) != frames * channels * 2:
        raise InvalidStreamAudio()

    duration = frames / rate
    tracks, segments, warnings = [], [], []
    with tempfile.TemporaryDirectory(
        dir=Path(path).parent, prefix="asr-channels-"
    ) as temp:
        for channel in range(channels):
            track = f"ch{channel + 1}"
            tracks.append({"id": track, "channel_id": channel + 1, "role": "unknown"})
            if channels == 1:
                samples = pcm
                mono = Path(path)
            else:
                mono = Path(temp) / f"{track}.wav"
                samples = bytearray(frames * 2)
                for byte in range(2):
                    offset = channel * 2 + byte
                    samples[byte::2] = pcm[offset::4]
                with wave.open(str(mono), "wb") as writer:
                    writer.setparams((1, 2, rate, frames, "NONE", "not compressed"))
                    writer.writeframes(samples)
            if not any(samples):
                warnings.append({"code": "asr_no_speech", "track_id": track})
                continue
            try:
                result = decode(mono)
            except NoSpeechDetectedError:
                if model != TINYASR_EN_FA_ID:
                    raise
                warnings.append({"code": "asr_no_speech", "track_id": track})
                continue
            if not result["segments"]:
                raise ValueError("ASR returned no segments for a non-silent channel")
            for index, row in enumerate(result["segments"]):
                start, end = row["start"], row["end"]
                if not (
                    math.isfinite(start)
                    and math.isfinite(end)
                    and 0 <= start < end <= duration + 0.001
                ):
                    raise ValueError("Invalid ASR segment timestamp")
                start_ms, end_ms = round(start * 1000), round(min(end, duration) * 1000)
                if (
                    end_ms <= start_ms
                    or not isinstance(row["text"], str)
                    or not row["text"].strip()
                ):
                    raise ValueError("Invalid ASR segment")
                words = [
                    {"text": word["text"], "start_ms": round(word["start"] * 1000),
                     "end_ms": round(word["end"] * 1000)}
                    for word in row.get("words") or []
                ]
                segments.append(
                    {
                        "id": f"{track}:{index}",
                        "track_id": track,
                        "channel_id": channel + 1,
                        "speaker_id": None if model == TINYASR_EN_FA_ID else track,
                        "role": "unknown",
                        "start_ms": start_ms,
                        "end_ms": end_ms,
                        "text_raw": row["text"],
                        "text_display": row["text"],
                        "words": words or None,
                        "flags": [] if words else ["word_timing_unavailable"],
                    }
                )
    segments.sort(key=lambda row: (row["start_ms"], row["channel_id"], row["id"]))
    return {
        "schema_version": 1,
        "pipeline_version": pipeline,
        "source_duration_ms": round(duration * 1000),
        "model": model,
        "duration": duration,
        "tracks": tracks,
        "segments": segments,
        "warnings": warnings,
    }
