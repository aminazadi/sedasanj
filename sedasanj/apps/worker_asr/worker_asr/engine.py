from __future__ import annotations

import abc
import asyncio
import hashlib
import logging
import tempfile
import wave
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import httpx

from app.config import Settings, normalize_api_key
from app.services.llm_chain import ChainStep, should_fallback
from app.services.ninerouter import direct_client, is_direct
from app.services.provider_errors import classify_http, inspect_payload
from app.services.voicesanj import VoiceSanjClient

logger = logging.getLogger(__name__)

# A silent recording is a valid result, not a provider failure: another engine would
# return the same empty transcript and only cost the tenant a second request.
ASR_STOP_CODES = frozenset({"asr_no_speech"})


def should_fallback_asr(exc: BaseException) -> bool:
    code = getattr(exc, "code", None)
    if code in ASR_STOP_CODES:
        return False
    if "no text for detected speech regions" in str(exc).lower():
        return False
    return should_fallback(exc)


@dataclass(frozen=True)
class AsrSegment:
    """One recognised span. `t_end_ms == 0` means the engine gave no timestamps."""

    t_start_ms: int
    t_end_ms: int
    text: str
    confidence: float | None = None
    metadata: dict[str, Any] | None = None


class AsrEngine(abc.ABC):
    """§9.1 step 3. Shenava-Koochik internals are still open (§17.1); the interface is not."""

    model_name: str
    model_version: str

    @abc.abstractmethod
    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]: ...


def _duration_ms(path: Path) -> int:
    with wave.open(str(path), "rb") as handle:
        frames = handle.getnframes()
        rate = handle.getframerate() or 16000
    return int(frames * 1000 / rate)


class ShenavaEngine(AsrEngine):
    """Shenava-Koochik int8 via `tract`, falling back to ONNX Runtime."""

    def __init__(self, settings: Settings) -> None:
        self.model_name = settings.asr_model_name
        self.model_version = settings.asr_model_version
        self._model_path = Path(settings.shenava_model_path)
        self._session: object | None = None

    def _load(self) -> object:
        if self._session is not None:
            return self._session
        if not self._model_path.exists():
            raise RuntimeError(f"ASR model missing at {self._model_path}")
        try:
            import tract  # type: ignore[import-not-found]

            self._session = tract.nnef().model_for_path(str(self._model_path)).into_optimized()
        except ImportError:
            import onnxruntime

            self._session = onnxruntime.InferenceSession(str(self._model_path))
        return self._session

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        session = self._load()
        decode = getattr(session, "transcribe", None)
        if decode is None:
            raise RuntimeError(
                "loaded ASR runtime exposes no transcribe entrypoint; "
                "wire the Shenava decoder once the artifact is licensed (§17.1)"
            )
        text = str(decode(str(path)))
        return [AsrSegment(t_start_ms=0, t_end_ms=_duration_ms(path), text=text.strip())]


class WhisperEngine(AsrEngine):
    """OpenAI-compatible speech-to-text for local / remote Whisper endpoints."""

    def __init__(self, settings: Settings) -> None:
        self.model_name = settings.whisper_model
        self.model_version = "openai"
        self._settings = settings

    def _base_url(self) -> str:
        if self._settings.asr_provider_base_url:
            return self._settings.asr_provider_base_url.rstrip("/")
        if self._settings.whisper_base_url:
            return self._settings.whisper_base_url.rstrip("/")
        urls = self._settings.llama_urls
        if not urls:
            raise RuntimeError("WHISPER_BASE_URL or LLAMA_SERVER_URLS is empty")
        return urls[0]

    def _api_key(self) -> str:
        key = normalize_api_key(
            self._settings.asr_provider_api_key or self._settings.openai_api_key
        )
        if not key:
            raise RuntimeError(
                "provider API key is required for whisper ASR; save it in admin model settings"
            )
        return key

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        duration = _duration_ms(path)
        # One request per channel. Split only when the file would exceed typical
        # 25 MB cloud STT limits (~10 minutes of 16 kHz mono PCM).
        max_ms = 10 * 60 * 1000
        if duration <= max_ms + 2_000:
            payload = await self._transcribe_file(path)
            return _segments_from_whisper(payload, path)

        rows: list[AsrSegment] = []
        with tempfile.TemporaryDirectory(prefix="cbi-whisper-") as tmp:
            parts = await _split_wav(path, Path(tmp), seconds=max_ms // 1000)
            for index, part in enumerate(parts):
                offset = index * max_ms
                payload = await self._transcribe_file(part)
                for segment in _segments_from_whisper(payload, part):
                    rows.append(
                        AsrSegment(
                            t_start_ms=segment.t_start_ms + offset,
                            t_end_ms=min(segment.t_end_ms + offset, duration),
                            text=segment.text,
                        )
                    )
        if not rows:
            raise RuntimeError("whisper returned empty text")
        return rows

    async def _transcribe_file(self, path: Path) -> object:
        if is_direct(self._settings.active_ai_provider):
            gateway = direct_client(self._settings)
            try:
                return await gateway.transcribe(
                    path,
                    model=self.model_name,
                    language=self._settings.asr_language,
                    prompt=self._settings.ninerouter_direct_prompt or None,
                )
            finally:
                await gateway.close()
        audio = path.read_bytes()
        url = f"{self._base_url()}/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self._api_key()}"}
        form = {
            "model": self.model_name,
            "language": self._settings.asr_language,
            "response_format": "json",
        }
        timeout = httpx.Timeout(connect=30.0, read=600.0, write=120.0, pool=30.0)
        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=timeout, http2=False) as client:
            for attempt in range(3):
                try:
                    response = await client.post(
                        url,
                        headers=headers,
                        files={"file": (path.name, audio, "audio/wav")},
                        data=form,
                    )
                except httpx.HTTPError as exc:
                    last_error = exc
                    await asyncio.sleep(2**attempt)
                    continue
                classified = classify_http(response.status_code, response.text, kind="asr")
                if classified is not None:
                    if classified.retryable is False:
                        raise classified
                    last_error = classified
                    await asyncio.sleep(2**attempt)
                    continue
                try:
                    payload: object = response.json()
                except ValueError as exc:
                    last_error = exc
                    await asyncio.sleep(2**attempt)
                    continue
                inspect_payload(payload, kind="asr")
                return payload
        if last_error is not None:
            raise last_error
        raise RuntimeError("whisper request failed")


async def _split_wav(source: Path, dest_dir: Path, seconds: int) -> list[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    pattern = dest_dir / "part_%03d.wav"
    process = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-y",
        "-i",
        str(source),
        "-f",
        "segment",
        "-segment_time",
        str(seconds),
        "-reset_timestamps",
        "1",
        "-c",
        "copy",
        str(pattern),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode:
        raise RuntimeError(f"ffmpeg segment failed: {stderr.decode()[:300]}")
    parts = sorted(dest_dir.glob("part_*.wav"))
    if not parts:
        raise RuntimeError("ffmpeg produced no audio chunks")
    return parts


def _segments_from_whisper(payload: object, path: Path) -> list[AsrSegment]:
    duration = _duration_ms(path)
    if not isinstance(payload, dict):
        raise RuntimeError("whisper response is not a JSON object")
    raw_segments = payload.get("segments")
    if isinstance(raw_segments, list) and raw_segments:
        rows: list[AsrSegment] = []
        for index, item in enumerate(raw_segments):
            if not isinstance(item, dict):
                continue
            text = str(item.get("text") or "").strip()
            if not text:
                continue
            to_ms = round if item.get("timestamp_source") == "silero_vad" else int
            start_ms = to_ms(float(item.get("start") or 0) * 1000)
            end_raw = item.get("end")
            end_ms = to_ms(float(end_raw) * 1000) if end_raw is not None else duration
            if end_ms <= start_ms:
                next_start_ms = duration
                for candidate in raw_segments[index + 1 :]:
                    if not isinstance(candidate, dict):
                        continue
                    candidate_start_ms = int(float(candidate.get("start") or 0) * 1000)
                    if candidate_start_ms > start_ms:
                        next_start_ms = candidate_start_ms
                        break
                end_ms = max(next_start_ms, start_ms + 1)
            avg_logprob = item.get("avg_logprob")
            confidence = None
            if isinstance(avg_logprob, (int, float)):
                confidence = max(0.0, min(1.0, 2.718281828 ** float(avg_logprob)))
            rows.append(
                AsrSegment(
                    t_start_ms=start_ms,
                    t_end_ms=end_ms,
                    text=text,
                    confidence=confidence,
                    metadata={
                        key: item.get(key)
                        for key in (
                            "avg_logprob",
                            "no_speech_prob",
                            "compression_ratio",
                            "timestamp_source",
                            "speaker",
                        )
                        if item.get(key) is not None
                    },
                )
            )
        if rows:
            return rows
    text = str(payload.get("text") or "").strip()
    if not text:
        raise RuntimeError("whisper returned empty text")
    return [AsrSegment(t_start_ms=0, t_end_ms=duration, text=text)]


class VoiceSanjEngine(AsrEngine):
    """Remote Persian ASR via aiservice.voicesanj.ir (async task + poll)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._silero = settings.call_asr_mode == "vad_segment"
        # Silero mode runs the admin's choice alone: the call model when set, otherwise the
        # general ASR model. Only the explicit fallback list adds more models.
        self.model_name = (
            settings.call_asr_model.strip() or settings.voicesanj_asr_model
            if self._silero
            else settings.voicesanj_asr_model
        )
        # The worker has no copy of the AISERVICE catalogue, so the model id is the only
        # signal: every TinyASR model published so far contains "tinyasr" in its id.
        tinyasr = "tinyasr" in self.model_name.lower()
        # TinyASR failures stay visible; rollback changes the configured model explicitly.
        fallbacks = [] if tinyasr else settings.call_asr_fallback_models
        self._models = list(dict.fromkeys([self.model_name, *fallbacks]))
        self.model_version = "voicesanj"
        self._client = VoiceSanjClient(
            settings.model_copy(
                update={
                    "voicesanj_base_url": (
                        settings.asr_provider_base_url or settings.voicesanj_base_url
                    ),
                    "voicesanj_api_key": (
                        settings.asr_provider_api_key or settings.voicesanj_api_key
                    ),
                }
            )
        )

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        return await self._transcribe_file(path, diarize=diarize)

    async def _transcribe_file(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        payload = await self._client.transcribe(
            path,
            model=self.model_name,
            models=self._models if len(self._models) > 1 else None,
            response_format="verbose_json",
            beam_size=5,
            vad_filter=True,
            ensure_timestamps=True,
            diarize=diarize and not self._silero and self._settings.mono_diarization_enabled,
            segmenter="silero_vad" if self._silero else None,
            engine_profile=self._settings.call_asr_profile if self._silero else None,
            silero_threshold=(
                self._settings.call_asr_telephony_threshold
                if self._silero and self._settings.call_asr_profile == "telephony"
                else None
            ),
            turn_min_seconds=self._settings.turn_min_seconds,
            turn_padding_seconds=self._settings.turn_padding_seconds,
        )
        model = str(payload.get("model") or self.model_name)
        return [
            replace(row, metadata={**(row.metadata or {}), "asr_model": model})
            for row in _segments_from_whisper(payload, path)
        ]


class ChainedAsrEngine(AsrEngine):
    """Primary engine plus the fallback steps of the ASR chain.

    Engines are built lazily, one per step, so a fallback can switch between the
    local AISERVICE model and a remote gateway without preloading either.
    """

    def __init__(
        self,
        primary: AsrEngine,
        steps: list[ChainStep],
        builder: Callable[[ChainStep], Awaitable[AsrEngine]],
    ) -> None:
        self.model_name = primary.model_name
        self.model_version = primary.model_version
        self._primary = primary
        self._steps = steps
        self._builder = builder
        self.attempts: list[dict[str, Any]] = []

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        for index, step in enumerate(self._steps):
            try:
                engine = await self._builder(step) if index else self._primary
                segments = await engine.transcribe(path, diarize=diarize)
                return [
                    replace(row, metadata={"asr_model": engine.model_name, **(row.metadata or {})})
                    for row in segments
                ]
            except Exception as exc:
                if index == len(self._steps) - 1 or not should_fallback_asr(exc):
                    raise
                logger.warning(
                    "asr step failed, trying the next provider",
                    extra={
                        "provider": step.provider,
                        "code": getattr(exc, "code", type(exc).__name__),
                    },
                )
                self.attempts.append(
                    {
                        "provider": step.provider,
                        "model": step.model,
                        "code": getattr(exc, "code", type(exc).__name__),
                        "detail": str(exc)[:300],
                    }
                )
        raise RuntimeError("asr chain has no steps")


class FixtureEngine(AsrEngine):
    """Deterministic stand-in used until the Shenava artifact lands (§17)."""

    def __init__(self) -> None:
        self.model_name = "fixture"
        self.model_version = "v1"

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        duration = _duration_ms(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
        return [
            AsrSegment(
                t_start_ms=0,
                t_end_ms=duration,
                text=f"متن آزمایشی برای فایل {path.stem} ({digest}).",
            )
        ]


_VERB_STEMS = [
    "آ",
    "آمد",
    "آی",
    "ارز",
    "افت",
    "اندیش",
    "ایست",
    "بایست",
    "بر",
    "بین",
    "پرس",
    "پوش",
    "چرخ",
    "توان",
    "خوان",
    "خوا",
    "خور",
    "دار",
    "دان",
    "ده",
    "دید",
    "رفت",
    "رس",
    "رو",
    "زن",
    "ساز",
    "سنج",
    "شو",
    "شنو",
    "فهم",
    "کش",
    "کن",
    "گو",
    "لرز",
    "مان",
    "نویس",
    "یاب",
]


def _auto_correct_persian_text(text: str) -> str:
    """Python port of Jalase Negar's autoCorrectPersianText (no lexicon)."""
    import re

    # Reuse the aiservice normalizer when available; otherwise fall back to a
    # minimal clean-up that keeps the two implementations from diverging.
    try:
        from asr_service.services.vad_segment_decoder import (  # type: ignore[import-not-found]
            normalize_persian_asr_text,
        )

        text = normalize_persian_asr_text(text)
    except Exception:
        text = " ".join(text.split())

    def _mi_replacer(match: re.Match[str]) -> str:
        prefix = match.group(2)
        nxt = match.group(3)
        is_verb = any(nxt.startswith(stem) and len(nxt) > len(stem) for stem in _VERB_STEMS)
        if is_verb:
            return f"{match.group(1)}{prefix}\u200c{nxt}"
        return match.group(0)

    text = re.sub(
        r"(^|[\s،؛.!?؟:«»()\[\]'\"])(ن?می) ([\u0600-\u06FF]+)",
        _mi_replacer,
        text,
    )

    def _ha_replacer(match: re.Match[str]) -> str:
        host = match.group(1)
        # Without a dictionary we always join, matching the no-lexicon branch.
        return f"{host}\u200cها"

    text = re.sub(
        r"([\u0600-\u06FF]{2,}) +ها(?=(ی|یی|یم|یت|یش|یمان|یتان|یشان|ست|م|ت|ش)?([\s،؛.!?؟:]|$))",
        _ha_replacer,
        text,
    )
    return text


def _import_asr_service() -> None:
    """Locate the aiservice package (repo checkout or deployed image)."""
    import os
    import sys
    from pathlib import Path

    candidates = []
    env_root = os.getenv("AISERVICE_ROOT")
    if env_root:
        candidates.append(Path(env_root))
    # Repo checkout: sedasanj/apps/worker_asr/worker_asr -> repo root/aiservice
    candidates.append(Path(__file__).resolve().parents[4] / "aiservice")
    # Deployed image convention.
    candidates.append(Path("/srv/aiservice"))
    candidates.append(Path("/opt/aiservice"))
    for candidate in candidates:
        if candidate.is_dir() and (candidate / "asr_service").is_dir():
            if str(candidate) not in sys.path:
                sys.path.insert(0, str(candidate))
            return
    raise RuntimeError(
        "ASR-TINYASR-0001: aiservice package is not available; install or mount it "
        "next to worker_asr to enable the local TinyASR path"
    )


class TinyAsrEngine(AsrEngine):
    """Local CPU TinyASR path (Silero VAD segmentation + TinyASR decoder).

    Runs in-process through the aiservice bindings so call recordings get the
    same pipeline as Jalase Negar without any network dependency.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.model_name = settings.asr_model_name or "tinyasr-en-fa-v1"
        self.model_version = "tinyasr-local"

    async def transcribe(self, path: Path, *, diarize: bool = False) -> list[AsrSegment]:
        import asyncio

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe_sync, Path(path))

    def _transcribe_sync(self, path: Path) -> list[AsrSegment]:
        _import_asr_service()
        from asr_service.services import inference  # type: ignore[import-not-found]

        settings = self._settings
        model = self.model_name
        threshold = None
        if settings.call_asr_profile == "telephony":
            threshold = settings.call_asr_telephony_threshold
        text, segments, _duration, _speech = inference.transcribe(
            path,
            model,
            beam=5,
            vad=True,
            prompt=None,
            segmenter="silero_vad",
            silero_threshold=threshold,
        )
        rows: list[AsrSegment] = []
        for segment in segments or []:
            seg_text = _auto_correct_persian_text(str(segment.get("text") or "").strip())
            if not seg_text:
                continue
            start_ms = int(round(float(segment.get("start") or 0) * 1000))
            end_raw = segment.get("end")
            end_ms = int(round(float(end_raw) * 1000)) if end_raw is not None else start_ms
            if end_ms <= start_ms:
                end_ms = start_ms + 1
            rows.append(
                AsrSegment(
                    t_start_ms=start_ms,
                    t_end_ms=end_ms,
                    text=seg_text,
                    metadata={"asr_model": model, "timestamp_source": "silero_vad"},
                )
            )
        if not rows and text:
            duration_ms = int(round(_duration * 1000)) if _duration else 0
            rows.append(
                AsrSegment(
                    t_start_ms=0,
                    t_end_ms=duration_ms,
                    text=_auto_correct_persian_text(text),
                )
            )
        if not rows:
            raise RuntimeError("ASR-TINYASR-0003: tinyasr returned empty text")
        self.model_name = model
        return rows


def build_engine(settings: Settings) -> AsrEngine:
    if settings.asr_engine == "fixture":
        return FixtureEngine()
    if settings.asr_engine == "whisper":
        return WhisperEngine(settings)
    if settings.asr_engine == "voicesanj":
        return VoiceSanjEngine(settings)
    if settings.asr_engine == "tinyasr":
        return TinyAsrEngine(settings)
    return ShenavaEngine(settings)
