## 2026-12-13 — AMINAZADI

- Added opt-in CPU-only TinyASR en-fa with separately pinned weights and ABI, provision-only installation, load-gated readiness, and windowed WAV transcription with native word timings.
- Preserved speech on one TinyASR channel when another has none, without assigning speaker identity from channel number.

- Diarized long audio in bounded five-minute chunks with a global speaker merge over per-speaker centroid embeddings, instead of loading the whole waveform at once, and gave the segmentation/embedding ONNX sessions intra-op threads from the service CPU budget. The diarize task now reports chunk progress (`tasks.progress`, exposed by `GET /v1/tasks/{id}`). This removes the whole-file memory spike that made multi-hour jobs die late and cuts diarization wall time on multi-core workers. Tests: `tests/test_speech_segmentation.py` (7 passed) and the diarize cases of `tests/test_task_queue.py`. Smoke-tested on this Mac with real pyannote 3.0 segmentation and CAM++ embedding models (sherpa-onnx 2.0.4 in a throwaway venv, not the pinned 1.12.39): 613 s of two-voice audio in 300 s chunks on 4 threads took 35 s at ~368 MB peak RSS and kept both speakers across the chunk boundary; peak RSS stayed flat as the input grew, so a three-hour meeting extrapolates to roughly ten minutes. ⚠ Not yet run on the deployment's CPU budget or the pinned runtime version.

- Enabled private ASR staging and retrieval without a browser-facing S3 endpoint, and added opt-in backend binding and a private Nginx configuration example.

- Added an authenticated HTTPS staging endpoint for automatic call shadow jobs. It verifies bounded audio and its SHA-256 before private storage; replay uses the same upload ID and inference control stays on WSS.

- Added a disabled-by-default internal ASR WebSocket lab route for pre-uploaded mono and stereo WAV fixtures, with independent channels, key-scoped job control, atomic upload reservation, receipt replay after upload cleanup, and lease- and cancellation-safe finalization. Fixed the direct-upload INSERT parameter count.

- Added opt-in native TinyASR word timings for ASR experiments without changing existing transcription responses, plus an offline native smoke command that verifies model and VAD checksums.

- Added a separate CPU-only TinyASR en-fa lab Compose runner with pinned inputs, bounded gzip verification, no runtime network, and a process timeout. Production images and model selection are unchanged.

## 2026-12-10 — AMINAZADI

- Added the Shenava Rizeh v1.5 (TinyASR) model to the catalog and a `ctypes` binding to `libtinyasr` (`asr_service/services/tinyasr.py`): the engine decodes whole recordings into word-timed segments, shares the existing Silero VAD model, and runs through the same per-model lock, cache and `segmenter=silero_vad` path as Shenava/Whisper. The image builds the shared object from the pinned tinyasr commit (`bcf0eb1`, matching `engine/UPSTREAM_COMMIT.txt` of the model repository). The tinyasr engine and its model files are GPL-3.0-or-later. Tests: `tests/test_tinyasr.py`. ⚠ The native library was not built or run on this Mac (no Rust toolchain; the Docker image build was not run), and the model was not downloaded or benchmarked here.

## 2026-12-08 — AMINAZADI

- Added visibility controls to the dashboard, log console, and 9Router API key fields.

## 2026-12-03 — AMINAZADI

- Replaced the `/admin/logs` table with a terminal-style view: full local timestamps with milliseconds, level colors, inline fields and indented exceptions, and auto-scroll that follows new lines only while the operator is at the bottom. Added `GET /api/logs/export` (admin key only), which downloads the whole buffered window as a dated `.txt` file with a generated-at/retained/capacity header. Uvicorn access records for the console itself (`/api/logs`, `/admin/logs`) are no longer stored in the ring buffer; ordinary application records that mention those paths are still kept. Tests: `tests/test_log_buffer.py` (10 passed). The page was not exercised in a real browser against a running service on this Mac.

- Added an in-process log ring buffer and a standalone admin console at `/admin/logs`. The buffer attaches to the root logger and to uvicorn's own loggers during lifespan startup, keeps the newest `ASR_LOG_BUFFER_SIZE` records (default 4,000), redacts bearer tokens, API keys and URL credentials before storing, and never writes to disk. `GET /api/logs` (admin key only) returns the newest records with level/search filters, `GET /api/logs/meta` reports capacity and per-level counts, and `DELETE /api/logs` empties only the in-memory buffer. The page mirrors the dashboard's design and supports pause/live tail, filters, copy/download, and a 3,000-line browser buffer independent of the server. Tests: `tests/test_log_buffer.py` (8 passed). The page and the ring buffer are not exercised under a real container restart on this Mac.

## 2026-12-02 — AMINAZADI

- Fixed both image builds' package sources, which pointed at a mirror that no longer serves PyPI: `mirror.novin.cloud` exposes no PyPI repository at all (its Artifactory catalogue lists only YUM, Alpine, Docker, NPM, Debian and Generic repos, and every `/artifactory/api/pypi/...` path returns 404), so `PIP_INDEX_URL` now defaults to the Iranian Liara mirror (`https://package-mirror.liara.ir/repository/pypi/simple/`), which serves the full PyPI index with every dependency this project needs. The CPU-only PyTorch wheel is a separate problem: no general PyPI mirror carries the `+cpu` build, and the plain PyPI Linux wheel pulls about 2 GB of unused NVIDIA CUDA packages into the CPU image, so `TORCH_INDEX_URL` became the ordered list `TORCH_INDEX_URLS` (default: the SJTU `pytorch-wheels/cpu` index, then `download.pytorch.org/whl/cpu`), tried in turn by the emotion stage of `deploy/Dockerfile.api` and by `aiservice/Dockerfile`, and failing the build with `SS-DEP-0001` when none of them answers. Verified on this network with real downloads: the Liara index installs `requests`, `fastapi`, `asyncpg`, `pydantic` and `numpy`, and the SJTU index resolved and downloaded the exact 196 MB `torch-2.14.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl` for the emotion pin and resolved the aiservice `torch==2.7.1+cpu` pin for cp311. New tests in `tests/test_install_project_dependencies.py` pin the Dockerfile defaults and the ordered torch retry so a dead mirror fails there instead of at build time. No image build was run on this Mac, and the aiservice tests were not run.

# Changelog

## 2026-12-01 — AMINAZADI

- Added a `diarize` task kind and `POST /v1/audio/diarize` (multipart audio) that runs speaker diarization through the existing durable queue — same heartbeat, retry and `Idempotency-Key` handling as transcription, and the same gzip/identity upload path. The endpoint defaults to `sherpa-diarization-2speaker` when no model is named, accepts an optional expected `num_speakers` (1–8) and forwards it to the Sherpa clustering, and `TaskResponse.kind` documents the new value. Each segment carries `start_ms`, `end_ms` and `speaker_id` alongside the second-based `start`, `end` and `speaker` aliases the older audio routes returned, and the result adds `speakers`, `num_speakers` and `duration`. The claim loop routes `diarize` to the CPU lane instead of asking the 9Router lookup whether its model is configured remotely, which has no meaning for a local Sherpa bundle. `task_queue` also stopped rewriting `task_queue.diarize`/`diarization_regions` through `globals()` and nested `TypeError` fallbacks: the kind calls `speech_segmentation.diarization_regions` once, in a module-level `_diarize_result` helper. Tests: `tests/test_task_queue.py` (2: a diarize task is claimed on CPU with no 9Router and reports both timestamp shapes; the materialized input is removed even when the model bundle is missing). `uv run pytest tests`: 242 passed, and the 9 failures (`test_api_docs`, `test_decisions`, `test_direct_uploads`, `test_text_processing` — boto3, schema and pool stubs missing in this environment) are the identical set at `HEAD`. ⚠ Farsi accuracy and the GPU/pyannote path are not validated; this ships the ONNX/CPU path, and nothing was tried against the real model bundle.

## 2026-11-25 — AMINAZADI

- Fixed the Debian mirror script failing certificate verification in images without CA certificates: an `https` mirror entry now falls back to `http` for such images (package signatures are still verified) and stays HTTPS where a CA bundle exists.
- Changed the CPU image Debian package installation to use the new `docker/apt-debian-mirrors.sh`, which takes the mirror list from `APT_DEBIAN_MIRRORS` / `APT_DEBIAN_SECURITY_MIRRORS` (default: Arvan mirror first, official Debian mirror as fallback) instead of the built-in `deb.debian.org` sources, and tries each mirror in order. Script behaviour was tested locally with a stub `apt-get`; the full image build was not run.

## 2026-11-14 — AMINAZADI

- Added Whisper (faster-whisper) models to `segmenter=silero_vad`: every Silero span is decoded separately with `vad_filter=False` and `condition_on_previous_text=False`, so Whisper Large v3, Whisper Persian v4 and BuzzASR get the same Jalase-Negar pipeline (context padding, quiet-audio gain, duplicate filter) as Shenava. Whisper spans keep `avg_logprob`, `no_speech_prob` and `compression_ratio`; Shenava spans still run on the CPU only, Whisper spans follow the normal CPU/GPU choice and are never rerouted to 9Router. The 422 for an unsupported first model now names both families. ⚠ Whisper speed and accuracy on this path are not measured.

- Added queue wake-ups and a read-only idle precheck: `enqueue` wakes idle workers immediately and an empty poll no longer takes the SQLite write lock.
- Changed the default `ASR_QUEUE_LIMIT` from 100 to 1000 (compose included) and added `ASR_QUEUE_PER_KEY_LIMIT` (per-API-key fairness cap, default off) and `ASR_REMOTE_WORKERS` (default 2).
- Changed the per-GPU concurrency to start at the configured `max_concurrent_per_device` and back off on out-of-memory, instead of starting at 1 after every restart; an out-of-memory forced multi-GPU split now expires after `ASR_OOM_SPLIT_TTL_SECONDS` (default 1800).
- Added `ASR_CUDA_COMPUTE_TYPE` for faster-whisper on CUDA (defaults to `ASR_COMPUTE_TYPE`, so behaviour is unchanged until set; lab confirmation needed).
- Added graceful drain on shutdown (`ASR_DRAIN_SECONDS`), `draining`, `oldest_waiting_seconds` and `quarantined_gpus` on `/ready`, and an administrator-only `GET /metrics` (queue depth, oldest waiting age, GPU quarantine/active).
- Fixed GPU-only (`mode=gpu`) tasks failing instantly with `gpu_unavailable` when `nvidia-smi` hiccuped or no compatible GPU was free: they now stay queued and fail only after `ASR_GPU_UNAVAILABLE_TTL_SECONDS` (default 21600). A transient `nvidia-smi` timeout keeps the last good device list for `ASR_GPU_DISCOVERY_GRACE_SECONDS` (default 30) instead of reporting "no GPU".
- Fixed capacity and infrastructure failures consuming task attempts: out-of-memory and GPU/driver failures requeue with backoff without using an attempt (bounded by `ASR_CAPACITY_MAX_REQUEUES`, default 30, and `ASR_CAPACITY_REQUEUE_MAX_SECONDS`, default 86400), and a restart or expired heartbeat returns the attempt (bounded by `ASR_TASK_MAX_INTERRUPTIONS`, default 5, so a task that keeps killing its worker still ends).
- Added a per-GPU circuit breaker: `ASR_GPU_QUARANTINE_THRESHOLD` (default 3) consecutive device-level failures take a GPU out of rotation for an exponentially growing cool-down (`ASR_GPU_QUARANTINE_BASE_SECONDS` 30 up to `ASR_GPU_QUARANTINE_MAX_SECONDS` 900); one success closes it. A broken card no longer burns the attempts of the whole queue. Quarantine state is shown in the GPU snapshot.
- Fixed stale-run recovery and result expiry running only on worker `cpu-0` (and so stalling behind a long job): they now run on a dedicated maintenance thread. The heartbeat thread survives transient SQLite errors instead of dying silently and letting a healthy run be executed twice.
- Fixed GPU workers being created only at boot: a supervisor thread (`ASR_GPU_SUPERVISOR_SECONDS`, default 15) starts workers for a GPU that appears or returns later.
- Fixed synchronous `/v1/chat/completions` keeping a queued/running task alive after the client disconnected: the task is now cancelled. (A 504 timeout still leaves the task running so it can be fetched from the `Location` header.)
- Added exact token accounting: every chat, text and asynchronous chat task records the input/output/total tokens the model reported (local llama.cpp or 9Router; `input_tokens`/`output_tokens` accepted) on the run and history rows and returns them as `usage` on `GET /v1/tasks/{id}`. Counts are never estimated — `source` is `unavailable` when the model reported nothing. The fake SSE stream now ends with a usage chunk.

## 2026-11-11 — AMINAZADI

- Released VRAM when the GPU is idle: every second the service checks, and after `ASR_GPU_IDLE_UNLOAD_SECONDS` (default 5, 0 disables) without GPU work all idle resident models (Whisper, GGUF, embedding, decision) are unloaded from every GPU. The next request reloads its model, which costs a few seconds.
- Fixed deleting one ASR model dropping every cached ASR engine (all models reloaded afterwards) and two threads loading the same model concurrently (double VRAM): the ASR model cache now evicts only the target model and builds each model once.
- Added a GPU memory manager: PyTorch caches are returned to the driver after `ASR_GPU_IDLE_TRIM_SECONDS` (default 10) of GPU inactivity, never after each request, and idle resident GGUF/embedding/decision models on a GPU are released when another job does not fit, so a resident model no longer causes OOM for the next job. Models in use are never touched; set `ASR_GPU_MEMORY_MANAGER=0` to disable.
- Fixed multi-GPU (split) tasks such as Gemma 12B on two 12 GB cards staying queued forever while an idle split model from an earlier request still held ~7 GB on each GPU: group reservation now releases idle resident models when VRAM is short, and a split context is released for any of its GPUs.

## 2026-11-08 — AMINAZADI

- Fixed `ValueError: Failed to create llama_context` for large-context models such as Gemma 3 4B: the scheduler now estimates weights, KV cache and compute buffers and skips a GPU that cannot hold them (an idle resident context still counts as fitting), and the model loader retries with half the context and then on CPU before failing with a typed `ModelContextError`.
- Treated `Failed to create llama_context` as a resource failure for GPU error accounting and multi-GPU split, logged free VRAM and `n_ctx` per failed attempt, and kept stderr of failed chat subprocesses in the service log.

## 2026-11-04 — AMINAZADI

- Fixed GPU-only tasks that stayed queued with no compatible GPU and kept CPU queue workers alive across transient monitoring failures.
- Added opt-in Silero segmentation for Shenava with streamed VAD frames, per-utterance context and quiet gain, Persian cleanup, deduplication and native span timestamps.
- Scheduled Silero runs through CPU admission, retained model failover for missing artifacts and made silence terminal with a stable error code.

## 2026-11-02 — AMINAZADI

- Raised the decision-model install smoke test timeout from 60s to a configurable 600s (DECISION_SMOKE_TIMEOUT_SECONDS) because loading GLiNER2.5 on a slow CPU exceeded 60s, and reported timeouts with an actionable message.
- Fixed GLiNER2.5 Multi Decide install and runtime loading by using AutoExtractor.from_pretrained instead of the span-only GLiNER2.from_pretrained, which could not load boundary checkpoints and raised ExtractorConfig has no attribute max_width.

## 2026-10-28 — AMINAZADI

- Persisted admin-downloaded AI models in the AISERVICE project-root `models` directory for reuse across deployments.
- Added one-time migration from the legacy data volume and excluded downloaded model artifacts from Git and Docker build contexts.

## 2026-10-22 — AMINAZADI

- Documented NVIDIA Container Toolkit host setup and Docker runtime registration for GPU images that build successfully but cannot start with an NVIDIA device reservation.
- Built llama-cpp-python from source once in the GPU image and verified its CUDA library without importing the package before the host GPU driver is mounted.
- Retried CPU and GPU Python dependency installation through configurable Chinese PyPI mirrors when the primary Iranian mirror returns missing package files.
- Routed GPU image Ubuntu package installation through configurable Iranian and Chinese mirrors with automatic fallback, excluding the blocked NVIDIA apt source from this installation step.
- Completed the environment template for GPU scheduling and operational tuning, and passed GGUF context, queue polling, network metrics, and trusted proxy settings through Compose.
- Removed legacy direct GGUF GPU-layer configuration so CPU fallback cannot bypass GPU reservations.
- Added an optional CUDA 12.6/cuDNN 9 image and Compose overlay for NVIDIA GPU deployments while keeping CPU deployment as the default.
- Added UUID-based GPU discovery, VRAM-aware reservations, per-device model caches, GPU/CPU scheduling, bounded CPU fallback, and OOM-driven concurrency backoff.
- Added administrator GPU mode and device settings, per-GPU runtime metrics, query-preserved settings tabs, and scheduled embedding inference.
- Persisted per-model execution device metadata and added focused GPU runtime coverage.
- Corrected failover dispatch to use the next model run, separated CPU concurrency from GPU reservations, and removed the 100-candidate claim ceiling.
- Stabilized GGUF split decisions against transient free-VRAM changes, reserved only the GPU subset needed by large models, checked available split memory, and prioritized aging split jobs.
- Recovered stale worker heartbeats, guarded task completion against cancellation and reassignment races, and recorded CPU fallback reasons and per-device outcomes.
- Evicted ASR, GGUF, decision, and embedding caches safely during model deletion; kept selected GPUs checked in CPU mode and restored history filters from the URL.
- Forced the GPU image to compile and verify the llama.cpp CUDA backend during build.

## 2026-10-09 — AMINAZADI

- Isolated PyTorch wheel downloads from dependency resolution so all transitive Python packages are installed through the configured Iranian PyPI mirror instead of `files.pythonhosted.org`.
- Switched deployment Python package installation to the free Novin Cloud PyPI mirror hosted in Iran while preserving explicit overrides and the dedicated PyTorch wheel index.

## 2026-10-03 — AMINAZADI

- Added regression coverage for versioned GPT-4o transcription aliases so 9Router never sends unsupported verbose JSON to those models.
- Requested provider-compatible JSON for every GPT-4o transcription variant, including mini models, while retaining timestamped verbose JSON for compatible 9Router ASR models, then normalized both response shapes internally.
- Replaced execute-all multi-model processing with ordered first-success failover, including per-model retries, explicit skipped runs, crash recovery, and aggregated all-model failure details.
- Made every enabled cached 9Router model executable through the same catalog and dispatch contract while preserving installed local-model priority.

## 2026-10-02 — AMINAZADI

- Documented and verified the existing 9Router transcription prompt passthrough used by Sedasanj's new admin-managed ASR prompt.
- Marked synchronized 9Router catalog models as remotely ready regardless of their upstream owner, preventing clients from treating them as uninstalled local models.
- Added authenticated native `/v1/embeddings` inference for installed transformer embedding models, including safe pinned model registration, installation validation, model-catalog exposure, and OpenAI-compatible responses.
- Added decision and embedding capabilities to the 9Router proxy/catalog synchronization so callers can explicitly choose native AISERVICE or 9Router routing.

## 2026-10-01 — AMINAZADI

- Pinned AISERVICE data and object-storage volumes to stable, configurable Docker volume names so moving the repository does not create an empty replacement data store or invalidate persisted API-key access.

## 2026-09-30 — AMINAZADI

- Enabled the `/v1/ninerouter/chat/completions` proxy capability used by the customer assistant, preventing valid chat requests from being rejected as an unsupported 9Router path.
- Allowed installed local ASR and LLM models to remain independently selectable while 9Router providers are enabled, preventing native AISERVICE requests from being rejected by an unrelated remote-model configuration.

## 2026-09-29 — AMINAZADI

- Renamed decision engines to GLiNER2.5 Multi Decide and Laya Multilingual and added typed criteria validation plus a versioned normalized decision result.
- Updated decision bundle validation and the Admin model selector for the new local decision runtimes.

## 2026-09-29

### AMINAZADI

- Fixed Docker runtime propagation of `ASR_9ROUTER_SECRETS_KEY` for encrypted 9Router credentials.

## 2026-09-29 — AMINAZADI

- Fixed 9Router settings panel injection on direct admin settings pages.
- Added opt-in gzip audio ingestion for multipart and direct ASR uploads with bounded decompression and decoded-size validation.

## 2026-09-29 — AMINAZADI

- Added persistent 9Router model synchronization and authenticated capability proxy routes.
- Added independently switchable 9Router ASR and Text/Chat providers with encrypted persisted credentials, model discovery, admin controls, and durable queue execution.
- Added CPU-only typed Decision Models support with secure artifact registration, durable tasks, scoped API access, offline runtime loading, and model lifecycle validation.
- Added GLiNER2 and Laya decision runtime engines, confidence abstention, decision queue capacity controls, and administration form support.
- Fixed Hugging Face Xet/LFS manifest resolution and engine-specific artifact validation for GLiNER2 and Laya.
- Fixed offline local Laya loading by removing an unsupported runtime argument.
- Upgraded GLiNER2 to the official local-inference runtime that exports AutoExtractor.
- Added decision task status and result response support.
- Restored the default confidence threshold when a decision request omits it.
- Normalized native GLiNER2 and Laya decision result envelopes with confidence metadata.
