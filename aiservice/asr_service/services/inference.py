import io, os, threading
from pathlib import Path
from collections import OrderedDict
from functools import lru_cache
from asr_service.domain.catalog import CATALOG, TINYASR_EN_FA_ID
from asr_service.infrastructure.storage import MODEL_DIR
from .resources import ASR_CPU_THREADS,INFERENCE_SLOTS
from . import gpu_memory, gpu_runtime
THREADS = ASR_CPU_THREADS
COMPUTE = os.getenv("ASR_COMPUTE_TYPE", "int8")
# CUDA may want a different precision than CPU (e.g. float16 / int8_float16); defaults to COMPUTE.
CUDA_COMPUTE = os.getenv("ASR_CUDA_COMPUTE_TYPE", "").strip() or COMPUTE
DEVICE = os.getenv("ASR_DEVICE", "cpu")


class NoSpeechDetectedError(RuntimeError):
 """Raised when the selected ASR pipeline cannot recognize any speech."""


class AsrModelUnavailableError(RuntimeError):
 """An ASR artifact must be installed before this model can run."""


def _enabled(name, default=False):
 value = os.getenv(name)
 if value is None:
  return default
 return value.strip().lower() in {"1", "true", "yes", "on"}


def _denoiser_enabled():
 """Denoising changes speech content, so it must be an explicit operator choice."""
 return _enabled("ASR_ENABLE_DENOISER") and (MODEL_DIR / "gtcrn-denoiser" / ".complete").exists()
def _float_env(name,default):
 try:return float(os.getenv(name,default))
 except (TypeError,ValueError):return float(default)
WHISPER_TEMPERATURE=min(1.0,max(0.0,_float_env("ASR_WHISPER_TEMPERATURE","0")))
_locks_guard=threading.Lock();_engine_locks={}
def _engine_lock(mid):
 key=(mid,None if mid == TINYASR_EN_FA_ID else gpu_runtime.current_device_index())
 with _locks_guard:return _engine_locks.setdefault(key,threading.Lock())
def normalize(t):return " ".join(t.replace("ي","ی").replace("ك","ک").split())
def _whisper_audio(audio,sample_rate):
 import soundfile as sf
 # faster-whisper treats every non-ndarray value as a path/file object. Sherpa's
 # denoiser may return a list, which PyAV then tries (and fails) to call read() on.
 # A WAV buffer also preserves the denoiser's sample rate; raw ndarrays are always
 # assumed by faster-whisper to already be 16 kHz.
 buffer=io.BytesIO();sf.write(buffer,audio,sample_rate,format="WAV",subtype="FLOAT");buffer.seek(0);return buffer
@lru_cache(maxsize=1)
def denoiser():
 import sherpa_onnx
 p=MODEL_DIR/"gtcrn-denoiser"/"gtcrn_simple.onnx";cfg=sherpa_onnx.OfflineSpeechDenoiserConfig(model=sherpa_onnx.OfflineSpeechDenoiserModelConfig(gtcrn=sherpa_onnx.OfflineSpeechDenoiserGtcrnModelConfig(model=str(p)),debug=False,num_threads=1,provider="cpu"));return sherpa_onnx.OfflineSpeechDenoiser(cfg)
_MODEL_CACHE_SIZE=4
_models=OrderedDict();_model_guard=threading.Lock();_model_key_locks={}
def _load(mid, device_index):
 """LRU model cache (size 4). A per-key lock stops two threads loading the same model twice."""
 key=(mid,device_index)
 with _model_guard:
  if key in _models:
   _models.move_to_end(key);return _models[key]
  key_lock=_model_key_locks.setdefault(key,threading.Lock())
 with key_lock:
  with _model_guard:
   if key in _models:
    _models.move_to_end(key);return _models[key]
  engine=_build(mid,device_index)
  with _model_guard:
   _models[key]=engine
   while len(_models)>_MODEL_CACHE_SIZE:_models.popitem(last=False)
  return engine
def _clear_models(mid=None):
 with _model_guard:
  for key in [key for key in _models if mid is None or key[0]==mid]:_models.pop(key,None)
_load.cache_clear=_clear_models
def _build(mid, device_index):
 spec=CATALOG[mid];root=MODEL_DIR/mid
 if spec.architecture=="tinyasr":
  from .tinyasr import TinyAsrError, TinyAsrModel
  if mid == TINYASR_EN_FA_ID:
   try:
    if not (root / ".complete").is_file():
     raise TinyAsrError("Missing pinned bundle")
    return TinyAsrModel(root, root/"silero_vad.onnx.gz", threads=min(THREADS, 4),
                        recognizer=root/"en-fa.tzf.gz", pinned_bundle=True)
   except (TinyAsrError, OSError, EOFError, ValueError) as exc:
    raise AsrModelUnavailableError(
     "ASR-TINYASR-0001: provision the pinned model and ABI 7 library before retrying"
    ) from exc
  try:
   return TinyAsrModel(root, MODEL_DIR/"silero-vad"/"silero_vad.onnx", threads=THREADS)
  except TinyAsrError as exc:
   raise AsrModelUnavailableError(str(exc)) from exc
 if spec.architecture in {"nemoCtc","transducer"} and device_index is not None:
  from .sherpa_gpu import SherpaGpuModel
  device=gpu_runtime.current_device() or {}
  return SherpaGpuModel(root,device.get("uuid",device_index),THREADS,spec.architecture)
 if spec.architecture=="fasterWhisper":
  from faster_whisper import WhisperModel
  device="cuda" if device_index is not None else DEVICE
  options={"device":device,"compute_type":CUDA_COMPUTE if device_index is not None else COMPUTE,"cpu_threads":THREADS,"num_workers":1}
  if device_index is not None:options["device_index"]=device_index
  return WhisperModel(str(root),**options)
 import sherpa_onnx
 if spec.architecture=="nemoCtc":return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=str(root/"model.onnx"),tokens=str(root/"tokens.txt"),num_threads=THREADS)
 from .vad_segment_decoder import CONTRACT
 return sherpa_onnx.OfflineRecognizer.from_transducer(encoder=str(root/"encoder.int8.onnx"),decoder=str(root/"decoder.int8.onnx"),joiner=str(root/"joiner.int8.onnx"),tokens=str(root/"tokens.txt"),num_threads=THREADS,model_type="nemo_transducer",decoding_method=CONTRACT["decoding_method"],max_active_paths=CONTRACT["max_active_paths"])
def load(mid):return _load(mid,None if mid == TINYASR_EN_FA_ID else gpu_runtime.current_device_index())
def evict_model(mid):
 """Drop only this model's cached engines, then return their memory to the driver."""
 _clear_models(mid)
 if mid=="gtcrn-denoiser":denoiser.cache_clear()
 gpu_memory.trim_now()
def _decode_whisper(engine, source, options):
 """Materialize the lazy segment iterator while its input stream is still alive."""
 iterator, info = engine.transcribe(source, **options)
 segments = [
  {"id": index, "start": segment.start, "end": segment.end, "text": normalize(segment.text),
   "avg_logprob": getattr(segment,"avg_logprob",None),
   "no_speech_prob": getattr(segment,"no_speech_prob",None),
   "compression_ratio": getattr(segment,"compression_ratio",None)}
  for index, segment in enumerate(iterator)
 ]
 return [segment for segment in segments if segment["text"]], info


SILERO_SHERPA_ARCHITECTURES = frozenset({"nemoCtc", "transducer"})
SILERO_CPU_ARCHITECTURES = SILERO_SHERPA_ARCHITECTURES | {"tinyasr"}
SILERO_ARCHITECTURES = SILERO_CPU_ARCHITECTURES | {"fasterWhisper"}


def supports_silero(mid):
 """True when this local model can decode Silero-VAD spans (sherpa or faster-whisper)."""
 spec = CATALOG.get(mid)
 return spec is not None and spec.architecture in SILERO_ARCHITECTURES


def silero_cpu_only(mid):
 """Sherpa and tinyasr spans run on the CPU; faster-whisper follows the device choice."""
 spec = CATALOG.get(mid)
 return spec is not None and spec.architecture in SILERO_CPU_ARCHITECTURES


def _whisper_span_decoder(engine, mid, spec, beam, prompt):
 """Decode one Silero span with faster-whisper: no internal VAD, no cross-window context."""
 options = {
  "language": spec.language or "fa", "task": spec.task or "transcribe", "beam_size": beam,
  "vad_filter": False, "initial_prompt": prompt or None, "temperature": WHISPER_TEMPERATURE,
  "condition_on_previous_text": False, **spec.decoding,
 }

 def decode(samples):
  with _engine_lock(mid):
   iterator, _info = engine.transcribe(samples, **options)
   rows = [row for row in iterator if normalize(row.text)]
  if not rows:
   return ""
  stats = {}
  logprobs = [row.avg_logprob for row in rows if getattr(row, "avg_logprob", None) is not None]
  no_speech = [row.no_speech_prob for row in rows if getattr(row, "no_speech_prob", None) is not None]
  ratios = [row.compression_ratio for row in rows if getattr(row, "compression_ratio", None) is not None]
  if logprobs:stats["avg_logprob"] = sum(logprobs) / len(logprobs)
  if no_speech:stats["no_speech_prob"] = max(no_speech)
  if ratios:stats["compression_ratio"] = max(ratios)
  return " ".join(normalize(row.text) for row in rows), stats

 return decode


def _transcribe_vad_segments(path, mid, event, threshold, beam=2, prompt=None):
 from . import vad_segment_decoder as vsd

 spec = CATALOG[mid]
 silero = MODEL_DIR / "silero-vad" / "silero_vad.onnx"
 if not silero.is_file():
  raise AsrModelUnavailableError("Install silero-vad before using segmenter=silero_vad")
 event(f"Loading ASR model {mid}")
 whisper = spec.architecture == "fasterWhisper"
 engine = load(mid) if whisper else _load(mid, None)
 event("ASR model is ready")

 if whisper:
  decode = _whisper_span_decoder(engine, mid, spec, beam, prompt)
 elif spec.architecture == "tinyasr":
  def decode(samples):
   with _engine_lock(mid):
    return engine.text(samples)
 else:
  def decode(samples):
   with _engine_lock(mid):
    stream = engine.create_stream()
    stream.accept_waveform(vsd.SAMPLE_RATE, samples)
    engine.decode_stream(stream)
    return stream.result.text

 event("Decoding audio with Silero VAD segmentation")
 vad = vsd.SileroVad(str(silero), **({"threshold": threshold} if threshold is not None else {}))
 try:
  segments, duration = vsd.decode_file(Path(path), vad, decode, event)
 except vsd.NoVadSpeechError as exc:
  raise NoSpeechDetectedError("Silero VAD segmentation produced no text") from exc
 text = " ".join(segment["text"] for segment in segments)
 return text, segments, duration, sum(segment["end"] - segment["start"] for segment in segments)


_busy={};_busy_lock=threading.Lock()
def _evict_idle_engines(device_index):
 """Drop cached GPU engines on one device that no transcription is using."""
 if device_index is None:return 0
 with _busy_lock,_model_guard:
  keys=[key for key in _models if key[1]==device_index and not _busy.get(key[0])]
  for key in keys:_models.pop(key,None)
 return len(keys)
gpu_memory.register_idle_evictor("asr",_evict_idle_engines)
def transcribe(path,mid,beam,vad,prompt,on_event=None,*,segmenter=None,silero_threshold=None):
 with _busy_lock:_busy[mid]=_busy.get(mid,0)+1
 try:return _transcribe(path,mid,beam,vad,prompt,on_event,segmenter=segmenter,silero_threshold=silero_threshold)
 finally:
  with _busy_lock:_busy[mid]-=1
def _transcribe(path,mid,beam,vad,prompt,on_event=None,*,segmenter=None,silero_threshold=None):
 event=on_event or (lambda _message:None)
 path=str(path)
 if not os.path.isfile(path):raise FileNotFoundError(f"Audio input does not exist: {path}")
 spec=CATALOG[mid]
 if mid == TINYASR_EN_FA_ID:
  from .tinyasr import transcribe_pinned_wav

  event("Loading CPU TinyASR model")
  engine = _load(mid, None)
  with _engine_lock(mid):
   segments, duration = transcribe_pinned_wav(path, engine, event)
  text = normalize(" ".join(segment["text"] for segment in segments))
  if not text:
   raise NoSpeechDetectedError("TinyASR found no speech")
  return text, segments, duration, None
 if segmenter and not (MODEL_DIR / mid / ".complete").is_file():
  raise AsrModelUnavailableError("Install the selected ASR model before retrying")
 if segmenter == "silero_vad" and supports_silero(mid):
  return _transcribe_vad_segments(path, mid, event, silero_threshold, beam, prompt)
 event(f"Loading ASR model {mid}");engine=load(mid);event("ASR model is ready")
 if spec.architecture in {"nemoCtc","transducer"} and gpu_runtime.current_device_index() is not None:
  event("Decoding audio with sherpa-onnx CUDA")
  text,d=engine.transcribe(path);text=normalize(text)
  return text,[{"id":0,"start":0,"end":d,"text":text}],d,d
 import soundfile as sf
 if spec.architecture=="fasterWhisper":
  event("Decoding audio with faster-whisper")
  options={"language":spec.language or "fa","task":spec.task or "transcribe","beam_size":beam,"vad_filter":vad,"initial_prompt":prompt or None,"temperature":WHISPER_TEMPERATURE,**spec.decoding}
  # The original upload is authoritative. In particular, an installed denoiser
  # must never silently replace every user's recording.
  seg, info = _decode_whisper(engine, path, options)
  if not seg and vad:
   event("VAD found no speech; retrying the original audio without VAD")
   retry_options = {**options, "vad_filter": False}
   seg, info = _decode_whisper(engine, path, retry_options)
  if not seg and _denoiser_enabled():
   event("No speech found in original audio; retrying with optional denoising")
   audio, sr = sf.read(path, dtype="float32", always_2d=True)
   audio = audio.mean(axis=1)
   enhanced = denoiser()(audio, sr)
   seg, info = _decode_whisper(engine, _whisper_audio(enhanced.samples, enhanced.sample_rate), options)
   if not seg and vad:
    seg, info = _decode_whisper(engine, _whisper_audio(enhanced.samples, enhanced.sample_rate), {**options, "vad_filter": False})
  event(f"Decoded {len(seg)} segment(s)")
  if not seg:
   raise NoSpeechDetectedError("No speech segments were detected in the original audio, with or without VAD")
  return normalize(" ".join(x["text"] for x in seg)),seg,info.duration,getattr(info,"duration_after_vad",None)
 if spec.architecture=="tinyasr":
  from .tinyasr import read_audio_16k
  event("Reading audio for tinyasr")
  audio=read_audio_16k(path)
  event("Decoding audio with tinyasr")
  with _engine_lock(mid):
   segments=engine.segments(audio)
  text=normalize(" ".join(segment["text"] for segment in segments))
  if not text:raise NoSpeechDetectedError("tinyasr found no speech in the audio")
  duration=len(audio)/16000
  return text,[{"id":index,"start":segment["start"],"end":segment["end"],"text":segment["text"]} for index,segment in enumerate(segments)],duration,duration
 event("Reading audio for sherpa-onnx")
 audio,sr=sf.read(path,dtype="float32",always_2d=True);audio=audio.mean(axis=1)
 event("Decoding audio with sherpa-onnx")
 with _engine_lock(mid):
  stream=engine.create_stream();stream.accept_waveform(sr,audio);engine.decode_stream(stream);text=normalize(stream.result.text)
 d=len(audio)/sr;return text,[{"id":0,"start":0,"end":d,"text":text}],d,d
