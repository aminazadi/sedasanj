from __future__ import annotations

import math
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import soundfile as sf

from asr_service.infrastructure.ninerouter import NineRouterEmptyTranscriptionError
from asr_service.infrastructure.storage import MODEL_DIR
from asr_service.services.inference import NoSpeechDetectedError


@dataclass(frozen=True)
class SpeechRegion:
    start: float
    end: float
    speaker: int | None = None


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


# Long recordings are diarized in bounded chunks instead of one giant in-memory
# waveform: a 3-hour call is ~690 MB as float32 mono at 16 kHz, which is what made
# long jobs die late (around the end of the run) on memory-limited workers.
DIARIZATION_CHUNK_SECONDS = _env_float("ASR_DIARIZATION_CHUNK_SECONDS", 300.0)
DIARIZATION_OVERLAP_SECONDS = _env_float("ASR_DIARIZATION_OVERLAP_SECONDS", 10.0)
DIARIZATION_CLUSTER_THRESHOLD = _env_float("ASR_DIARIZATION_CLUSTER_THRESHOLD", 0.5)
DIARIZATION_MAX_EMBED_SECONDS = 20.0


def _diarization_threads() -> int:
    """Intra-op threads for the segmentation/embedding ONNX sessions.

    sherpa-onnx's ``process`` holds the GIL, so Python threads cannot run chunks
    in parallel; the parallelism has to come from ONNX Runtime itself.  The
    service CPU budget already knows how many cores this worker may use.
    """
    try:
        from asr_service.services.resources import ASR_CPU_THREADS

        return max(1, int(ASR_CPU_THREADS))
    except Exception:  # pragma: no cover - resources always imports in the service
        return max(1, min(8, os.cpu_count() or 1))


def _merge_regions(
    regions: list[SpeechRegion], *, min_seconds: float, padding_seconds: float, duration: float
) -> list[SpeechRegion]:
    padded = [
        SpeechRegion(
            max(0.0, item.start - padding_seconds),
            min(duration, item.end + padding_seconds),
            item.speaker,
        )
        for item in regions
        if item.end - item.start >= min_seconds
    ]
    merged: list[SpeechRegion] = []
    for item in sorted(padded, key=lambda row: (row.start, row.speaker or 0)):
        if (
            merged
            and merged[-1].speaker == item.speaker
            and item.start <= merged[-1].end + (0.35 if padding_seconds else 0.0)
        ):
            previous = merged[-1]
            merged[-1] = SpeechRegion(previous.start, max(previous.end, item.end), item.speaker)
        else:
            merged.append(item)
    return merged


def vad_regions(
    path: str | Path, *, min_seconds: float = 0.3, padding_seconds: float = 0.2
) -> list[SpeechRegion]:
    frame_seconds = 0.03
    energies: list[float] = []
    with sf.SoundFile(path) as source:
        sample_rate = source.samplerate
        duration = source.frames / max(sample_rate, 1)
        frame_samples = max(1, int(sample_rate * frame_seconds))
        carry = np.zeros(0, dtype=np.float32)
        for block in source.blocks(blocksize=65536, dtype="float32", always_2d=True):
            mono = np.concatenate((carry, block.mean(axis=1))) if len(block) else carry
            usable = (len(mono) // frame_samples) * frame_samples
            for index in range(0, usable, frame_samples):
                frame = mono[index : index + frame_samples]
                energies.append(float(np.sqrt(np.mean(np.square(frame)))))
            carry = mono[usable:]
        if len(carry):
            energies.append(float(np.sqrt(np.mean(np.square(carry)))))
    energy = np.asarray(energies, dtype=np.float32)
    if not len(energy) or float(energy.max(initial=0.0)) <= 1e-6:
        return []
    noise = float(np.percentile(energy, 20))
    threshold = max(noise * 3.0, float(energy.max()) * 0.08, 1e-5)
    active = energy >= threshold
    bridge = max(1, int(0.35 / 0.03))
    last_active = -bridge - 1
    start: int | None = None
    raw: list[SpeechRegion] = []
    for index, is_active in enumerate(active):
        if is_active:
            if start is None and index - last_active > bridge:
                start = index
            last_active = index
        if start is not None and index - last_active > bridge:
            raw.append(SpeechRegion(start * 0.03, min(duration, (last_active + 1) * 0.03)))
            start = None
    if start is not None:
        raw.append(SpeechRegion(start * 0.03, min(duration, (last_active + 1) * 0.03)))
    return _merge_regions(
        raw, min_seconds=min_seconds, padding_seconds=padding_seconds, duration=duration
    )


@dataclass
class _ChunkDiarization:
    start: float
    end: float
    regions: list[SpeechRegion] = field(default_factory=list)
    centroids: dict[int, np.ndarray] = field(default_factory=dict)


def _read_chunk(
    source: sf.SoundFile, start_seconds: float, end_seconds: float, target_rate: int
) -> np.ndarray:
    """Read one chunk (mono, resampled) without holding the whole file in memory."""
    sample_rate = source.samplerate
    start_frame = max(0, int(round(start_seconds * sample_rate)))
    end_frame = min(source.frames, int(round(end_seconds * sample_rate)))
    if end_frame <= start_frame:
        return np.zeros(0, dtype=np.float32)
    source.seek(start_frame)
    block = source.read(end_frame - start_frame, dtype="float32", always_2d=True)
    mono = block.mean(axis=1) if len(block) else np.zeros(0, dtype=np.float32)
    if sample_rate == target_rate or not len(mono):
        return mono
    target_length = max(1, round(len(mono) * target_rate / sample_rate))
    scale = len(mono) / target_length
    positions = np.arange(target_length, dtype=np.float64) * scale
    left = positions.astype(np.intp)
    right = np.minimum(left + 1, len(mono) - 1)
    return (mono[left] + (mono[right] - mono[left]) * (positions - left)).astype(np.float32)


def _speaker_centroid(
    extractor: object, samples: np.ndarray, sample_rate: int, spans: list[tuple[float, float]]
) -> np.ndarray | None:
    """Average embedding for one local speaker, capped to a few clean seconds."""
    if not spans:
        return None
    stream = extractor.create_stream()
    used = 0.0
    for start, end in sorted(spans, key=lambda span: span[1] - span[0], reverse=True):
        remaining = DIARIZATION_MAX_EMBED_SECONDS - used
        if remaining <= 0:
            break
        begin = max(0, int(start * sample_rate))
        finish = min(len(samples), int(end * sample_rate), begin + int(remaining * sample_rate))
        if finish - begin < int(0.3 * sample_rate):
            continue
        stream.accept_waveform(sample_rate, samples[begin:finish])
        used += (finish - begin) / sample_rate
    stream.input_finished()
    if not extractor.is_ready(stream):
        return None
    vector = np.asarray(extractor.compute(stream), dtype=np.float32)
    if not vector.size or not np.all(np.isfinite(vector)):
        return None
    return vector


def _cluster_centroids(
    sherpa_onnx: object,
    centroids: list[np.ndarray],
    *,
    num_speakers: int | None,
    threshold: float,
) -> list[int]:
    matrix = np.ascontiguousarray(np.vstack(centroids).astype(np.float32))
    requested = int(num_speakers or 0)
    clusters = min(requested, len(centroids)) if requested > 0 else -1
    config = sherpa_onnx.FastClusteringConfig(num_clusters=clusters, threshold=threshold)
    return [int(label) for label in sherpa_onnx.FastClustering(config)(matrix)]


def _stitch_chunks(
    chunks: list[_ChunkDiarization],
    *,
    overlap: float,
    duration: float,
    min_seconds: float,
    padding_seconds: float,
) -> list[SpeechRegion]:
    """Keep each chunk's non-overlapping core and merge boundary duplicates."""
    stitched: list[SpeechRegion] = []
    for index, chunk in enumerate(chunks):
        core_start = chunk.start if index == 0 else chunk.start + overlap / 2
        core_end = chunk.end if index == len(chunks) - 1 else chunk.end - overlap / 2
        for region in chunk.regions:
            middle = (region.start + region.end) / 2
            if core_start <= middle < core_end:
                stitched.append(region)
    return _merge_regions(
        stitched, min_seconds=min_seconds, padding_seconds=padding_seconds, duration=duration
    )


def diarization_regions(
    path: str | Path,
    *,
    min_seconds: float = 0.3,
    padding_seconds: float = 0.2,
    num_speakers: int | None = None,
    progress: Callable[[float], None] | None = None,
) -> list[SpeechRegion]:
    root = MODEL_DIR / "sherpa-diarization-2speaker"
    segmentation = root / "model.onnx"
    embedding = root / "speaker-embedding.onnx"
    if not (root / ".complete").is_file() or not segmentation.is_file() or not embedding.is_file():
        raise RuntimeError("Install sherpa-diarization-2speaker before diarizing mono audio")
    import sherpa_onnx

    threads = _diarization_threads()
    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(segmentation), window_shift_ratio=0.1
            ),
            num_threads=threads,
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(embedding), num_threads=threads
        ),
        # Each chunk is clustered on its own; the global speaker identity is
        # decided afterwards by clustering the per-speaker centroid embeddings.
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=-1, threshold=DIARIZATION_CLUSTER_THRESHOLD),
        min_duration_on=min_seconds,
        min_duration_off=0.5,
    )
    if not config.validate():
        raise RuntimeError("Invalid local speaker diarization model bundle")
    diarizer = sherpa_onnx.OfflineSpeakerDiarization(config)
    extractor = sherpa_onnx.SpeakerEmbeddingExtractor(
        sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(embedding), num_threads=threads)
    )
    with sf.SoundFile(path) as source:
        if not source.frames:
            return []
        duration = source.frames / max(source.samplerate, 1)
        chunk_seconds = max(30.0, DIARIZATION_CHUNK_SECONDS)
        overlap = min(max(0.0, DIARIZATION_OVERLAP_SECONDS), chunk_seconds / 3)
        chunks: list[_ChunkDiarization] = []
        start = 0.0
        while start < duration:
            end = min(duration, start + chunk_seconds)
            samples = _read_chunk(source, start, end, diarizer.sample_rate)
            if len(samples):
                result = diarizer.process(samples).sort_by_start_time()
                chunk = _ChunkDiarization(start=start, end=end)
                for item in result:
                    chunk.regions.append(
                        SpeechRegion(
                            start + float(item.start),
                            min(end, start + float(item.end)),
                            int(item.speaker),
                        )
                    )
                for speaker in {region.speaker for region in chunk.regions}:
                    spans = [
                        (region.start - start, region.end - start)
                        for region in chunk.regions
                        if region.speaker == speaker
                    ]
                    centroid = _speaker_centroid(extractor, samples, diarizer.sample_rate, spans)
                    if centroid is not None:
                        chunk.centroids[int(speaker)] = centroid
                chunks.append(chunk)
            if progress is not None:
                progress(min(1.0, end / duration))
            if end >= duration:
                break
            start += chunk_seconds - overlap
    keys = [(index, speaker) for index, chunk in enumerate(chunks) for speaker in chunk.centroids]
    labels = (
        _cluster_centroids(
            sherpa_onnx,
            [chunks[index].centroids[speaker] for index, speaker in keys],
            num_speakers=num_speakers,
            threshold=DIARIZATION_CLUSTER_THRESHOLD,
        )
        if keys
        else []
    )
    if keys and not (num_speakers and int(num_speakers) > 0):
        # A chunk that locally heard N distinct speakers proves the recording
        # has at least N.  The plain distance cut sometimes merges all centroids
        # into one voice (e.g. similar timbres); use the busiest chunk as a floor.
        local_max = max(len({region.speaker for region in chunk.regions}) for chunk in chunks)
        if local_max > len(set(labels)):
            labels = _cluster_centroids(
                sherpa_onnx,
                [chunks[index].centroids[speaker] for index, speaker in keys],
                num_speakers=local_max,
                threshold=DIARIZATION_CLUSTER_THRESHOLD,
            )
    mapping = {key: label for key, label in zip(keys, labels, strict=True)}
    next_label = max(mapping.values(), default=-1) + 1
    for index, chunk in enumerate(chunks):
        for speaker in {region.speaker for region in chunk.regions}:
            key = (index, int(speaker))
            if key not in mapping:
                mapping[key] = next_label
                next_label += 1
    for index, chunk in enumerate(chunks):
        chunk.regions = [
            SpeechRegion(region.start, region.end, mapping[(index, int(region.speaker))])
            for region in chunk.regions
        ]
    return _stitch_chunks(
        chunks,
        overlap=overlap,
        duration=duration,
        min_seconds=min_seconds,
        padding_seconds=padding_seconds,
    )



def _valid_native_segments(result: dict, duration: float) -> bool:
    rows = result.get("segments")
    if not isinstance(rows, list) or not rows:
        return False
    valid = [row for row in rows if isinstance(row, dict) and str(row.get("text") or "").strip()]
    if not valid:
        return False
    parsed: list[tuple[float, float]] = []
    try:
        parsed = [
            (float(row.get("start") or 0), float(row.get("end") or 0)) for row in valid
        ]
    except (TypeError, ValueError):
        return False
    if len(parsed) == 1 and duration >= 8:
        start, end = parsed[0]
        if start <= 0.05 and end >= duration - 0.05:
            return False
    previous_start = -1.0
    for start, end in parsed:
        if (
            not math.isfinite(start)
            or not math.isfinite(end)
            or start < 0
            or end <= start
            or end > duration + 0.5
            or start < previous_start
        ):
            return False
        previous_start = start
    return True


def _speaker_for(start: float, end: float, regions: list[SpeechRegion]) -> int | None:
    overlaps = [
        (max(0.0, min(end, region.end) - max(start, region.start)), region.speaker)
        for region in regions
    ]
    overlap, speaker = max(overlaps, default=(0.0, None), key=lambda item: item[0])
    return speaker if overlap > 0 else None


def normalize_transcription(
    path: str | Path,
    result: dict,
    decode: Callable[[Path], dict],
    *,
    ensure_timestamps: bool,
    diarize: bool,
    min_seconds: float,
    padding_seconds: float,
) -> dict:
    if not ensure_timestamps:
        return result
    info = sf.info(path)
    sample_rate = info.samplerate
    duration = info.frames / max(sample_rate, 1)
    speaker_regions = (
        diarization_regions(
            path, min_seconds=min_seconds, padding_seconds=padding_seconds, num_speakers=2
        )
        if diarize
        else []
    )
    if _valid_native_segments(result, duration):
        result["segments"] = [
            {
                **row,
                "timestamp_source": "native",
                **(
                    {"speaker": _speaker_for(float(row.get("start") or 0), float(row["end"]), speaker_regions)}
                    if diarize
                    else {}
                ),
            }
            for row in result["segments"]
            if isinstance(row, dict) and str(row.get("text") or "").strip()
        ]
        return result
    regions = speaker_regions or vad_regions(
        path, min_seconds=min_seconds, padding_seconds=padding_seconds
    )
    if not regions:
        raise NoSpeechDetectedError("No speech regions were detected for timestamp recovery")
    recovered: list[dict] = []
    with (
        tempfile.TemporaryDirectory(prefix="asr-regions-") as temp_dir,
        sf.SoundFile(path) as source,
    ):
        for index, region in enumerate(regions):
            start_sample = max(0, int(region.start * sample_rate))
            end_sample = min(source.frames, int(region.end * sample_rate))
            if end_sample <= start_sample:
                continue
            source.seek(start_sample)
            part_audio = source.read(end_sample - start_sample, dtype="float32", always_2d=True)
            part = Path(temp_dir) / f"region-{index:04d}.wav"
            sf.write(part, part_audio, sample_rate, subtype="PCM_16")
            try:
                partial = decode(part)
            except NineRouterEmptyTranscriptionError:
                continue
            text = str(partial.get("text") or "").strip()
            if not text:
                continue
            partial_duration = region.end - region.start
            if _valid_native_segments(partial, partial_duration):
                for row in partial["segments"]:
                    recovered.append(
                        {
                            **row,
                            "start": region.start + float(row.get("start") or 0),
                            "end": min(region.end, region.start + float(row.get("end") or 0)),
                            "timestamp_source": "diarization" if diarize else "vad_window",
                            **({"speaker": region.speaker} if region.speaker is not None else {}),
                        }
                    )
            else:
                recovered.append(
                    {
                        "id": len(recovered),
                        "start": region.start,
                        "end": region.end,
                        "text": text,
                        "timestamp_source": "diarization" if diarize else "vad_window",
                        **({"speaker": region.speaker} if region.speaker is not None else {}),
                    }
                )
    if not recovered:
        raise NineRouterEmptyTranscriptionError(
            "9Router returned no text for detected speech regions",
            retryable=False,
        )
    result["segments"] = recovered
    result["text"] = " ".join(str(row["text"]).strip() for row in recovered)
    result["duration"] = result.get("duration") or duration
    result["duration_after_vad"] = sum(region.end - region.start for region in regions)
    return result
