# معماری تشخیص گویندگان سمت سرور (Server-first Speaker Diarization)

**نسخهٔ سند:** ۱ · **تاریخ:** ۱۴۰۵/۰۹/۱۱ (۲۰۲۶-۱۲-۰۱) · **وضعیت:** پیشنهاد معماری (پیاده‌سازی نشده)

**دامنه:** اپ `jalase-negar/` (ضبط، صف ارسال، گوینده‌ها)، پلتفرم `sedasanj/apps/api` (meetings، speaker_profiles)، و سرویس `aiservice/` (ASR + diarization).

**هدف:** تشخیص گویندگان (diarization + voiceprint matching) به‌طور پیش‌فرض روی سرور اصلی (aiservice) انجام شود؛ روی گوشی فقط زمانی استفاده شود که سرور مشغول یا down باشد یا کاربر offline باشد. امکان **کاملاً رایگان** (بدون billing/credit/token) بماند، و حتی برای صوت ۳ ساعت+ با حداکثر دقت و سرعت اجرا شود (پشتیبانی از GPU).

---

## ۱. خلاصهٔ اجرایی

| محور | وضع فعلی | پیشنهاد |
|---|---|---|
| محل اجرا | روی گوشی (Sherpa ONNX: pyannote seg 3.0 int8 + CAM++) | سرور (aiservice) به‌طور پیش‌فرض، گوشی fallback |
| مدل | pyannote segmentation 3.0 int8 (۱٫۵ MB) + CAM++ (۲۸ MB) | pyannote 3.1 / community-1 روی GPU (CUDA) |
| سرعت روی گوشی | ~۹۱٪ هزینهٔ کل تشخیص گوینده | RTF < ۰٫۱ روی GPU (۱۰× واقعی) — برای ۳ ساعت ≈ ۱۸ دقیقهٔ خام، با chunking/parallel ≈ ۲–۴ دقیقه |
| دقت | ⚠ بدون دادهٔ محک فارسی | DER ~۵–۱۰٪ روی ۲–۳ گویندهٔ تمیز (benchmarks عمومی) |
| هزینهٔ کاربر | رایگان (روی گوشی) | رایگان (بدون billing) |
| حریم خصوصی | کاملاً روی گوشی | audio به سرور می‌رود — opt-in toggle |

**تصمیم کلیدی:** aiservice (self-hosted، open-source) + pyannote روی GPU، با chunking برای audio بلند، queue durable موجود، و fallback به لوکال روی گوشی.

---

## ۲. وضع فعلی (on-device)

- اپ `jalase-negar` رونویسی را روی گوشی (Sherpa RNNT) انجام می‌دهد و **diarization** را با `SherpaDiarizer` (pyannote segmentation 3.0 int8 + sherpa embedding) روی گوشی اجرا می‌کند (`lib/core/speaker/sherpa_speaker.dart`).
- **voiceprint matching** با CAM++ (`campplus-sv-zh-en-16k`) روی گوشی (`speaker_matcher.dart`، `speaker_labeler.dart`).
- سرور (`sedasanj`) فقط `speaker_profiles` (embeddings رمزشده) را ذخیره/همگام می‌کند (`speaker_profiles.py`)؛ هیچ matching یا diarization روی سرور نیست.
- `meeting_ingest.py`: text meetings هرگز روی سرور رونویسی نمی‌شوند؛ audio فقط برای پخش ذخیره می‌شود.
- **مشکل کاربر:** سرعت روی گوشی خیلی پایین است (diarization ~۹۱٪ هزینهٔ کل تشخیص گوینده).

---

## ۳. معماری پیشنهادی (Server-first)

```
┌─────────────────────────────────────────────────────────────┐
│  jalase-negar app (Flutter)                                 │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  DiarizationService (abstraction)                      │  │
│  │   ├─ ServerDiarizer  →  platform API  →  aiservice     │  │
│  │   └─ LocalDiarizer   →  Sherpa on-device (fallback)   │  │
│  └───────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTPS (chunked upload / task poll)
┌────────────────────────────▼────────────────────────────────┐
│  sedasanj platform API                                      │
│   POST /v1/jalase-negar/meetings/{id}/diarize  (free)      │
│   GET  /v1/jalase-negar/meetings/{id}/diarize/{task_id}     │
└────────────────────────────┬────────────────────────────────┘
                             │ internal (aiservice client)
┌────────────────────────────▼────────────────────────────────┐
│  aiservice (self-hosted, open-source)                       │
│   • task queue (durable, SQLite, heartbeat, retry)         │
│   • GPU discovery + scheduling (nvidia-smi, VRAM leases)    │
│   • model: pyannote 3.1 / community-1 on CUDA              │
│   • chunking + parallel workers + speaker merge             │
│   • voiceprint extraction (WeSpeaker / CAM++) for matching  │
└─────────────────────────────────────────────────────────────┘
```

**اصول:**
1. **سرور اول** — اگر سرور در دسترس و مشغول نباشد، همیشه سرور.
2. **fallback لوکال** — timeout (۶۰s) / ۵۰۳ (queue full) / network error / offline → `LocalDiarizer`.
3. **کاملاً رایگان** — endpoint diarization در billing/usage/token حساب نمی‌شود.
4. **opt-in حریم خصوصی** — toggle «تشخیص گوینده روی سرور»؛ اگر خاموش، فقط لوکال.

---

## ۴. انتخاب مدل

| گزینه | دقت (DER) | سرعت GPU (RTF) | سرعت CPU | GPU | مجوز | توصیه |
|---|---|---|---|---|---|---|
| **pyannote 3.1** (segmentation-3.0 + speaker-diarization-3.1, AHC) | ~۵–۱۰٪ (۲–۳ گویندهٔ تمیز) | ~۵–۱۰× واقعی | ~۱× (۶۰–۹۰ min/hr) | ✅ CUDA | MIT + gated (HF token رایگان) | **پیش‌فرض برای GPU** |
| **pyannote community-1** (VBx clustering) | ~۵–۸٪ | ~۵–۱۰× | ~۱× | ✅ CUDA | gated | جایگزین برای ۴+ گوینده |
| sherpa-diarization-2speaker (ONNX، فعلی aiservice) | ⚠ نامشخص (بدون محک فارسی) | ONNX Runtime GPU | ~۲–۳× | ✅ ORT-GPU | Apache 2.0 | fallback CPU / edge |
| NVIDIA NeMo (MSDD) | ~۴–۸٪ | ~۱۵–۲۰× (بسیار سریع) | ❌ (GPU-only) | ✅ CUDA | Apache 2.0 | فاز ۳ (enterprise scale) |
| WhisperX (diarization + ASR) | ~۶–۱۲٪ | ~۳–۵× | ❌ | ✅ CUDA | BSD | اگر ASR هم نیاز باشد |

**تصمیم:** فاز ۱ = pyannote 3.1 روی GPU (CUDA) با ORT-GPU fallback برای CPU-only سرور. فاز ۳ = NeMo برای scale (⚠ needs lab confirmation روی فارسی).

⚠ **نیازمند تأیید لب:** دقت pyannote 3.1 روی جلسات فارسی (بدون محک فارسی). باید یک مجموعهٔ محک فارسی (۲–۶ گوینده، ۳۰–۶۰ min) ساخته شود.

---

## ۵. GPU acceleration

aiservice **already** دارای GPU discovery و scheduling است (`gpu_runtime.py`: nvidia-smi، VRAM leases، quarantine، CPU fallback). از آن استفاده می‌کنیم:

| مؤلفه | پیکربندی |
|---|---|
| کشف GPU | `nvidia-smi` (موجود) |
| اجرای مدل | PyTorch CUDA (`pipeline.to(torch.device("cuda"))`) یا ONNX Runtime GPU |
| هم‌زمانی | `GPU_MAX_CONCURRENT` (پیش‌فرض ۱/GPU)؛ برای diarization ۲–۴ (⚠ needs load test) |
| VRAM | `GPU_MIN_FREE_BYTES` (پیش‌فرض ۱ GB)؛ pyannote 3.1 ≈ ۲–۴ GB |
| CPU fallback | اگر GPU busy > `CPU_FALLBACK_SECONDS` (۳۰s)، روی CPU اجرا شود (یا queue) |
| quarantine | circuit breaker موجود برای GPU failures |

**بهینه‌سازی‌های کلیدی (از تحقیق):**
- **Model caching:** pipeline یک‌بار load شود (۵–۱۵s اولین بار)، نه per-request.
- **Mixed precision (FP16):** ۲× سرعت، بدون افت دقت محسوس.
- **TensorRT (فاز ۲):** تا ۹× سرعت (Baseten-style) — ⚠ proprietary optimization، نیاز به engineering.
- **Batching:** concurrency ۴ روی یک GPU → ۳٫۲× throughput (Baseten benchmark).

---

## ۶. استراتژی chunking برای audio بلند (۳ ساعت+)

> ⚠ **وضعیت:** طراحی پیشنهادی؛ هنوز در `aiservice` پیاده نشده است. پیاده‌سازی فعلی `diarization_regions` کل فایل را یک‌جا به sherpa می‌دهد، بنابراین رفتار حافظه برای ۳ ساعت تأیید نشده و needs lab confirmation است.

pyannote روی audio بلند (>۲ hr) OOM می‌شود و clustering unreliable می‌شود. راه‌حل: **chunking با overlap + speaker merge**.

### ۶.۱ پارامترها

| پارامتر | مقدار | توضیح |
|---|---|---|
| chunk duration | ۱۰ min (۶۰۰s) | تعادل speed vs memory |
| overlap | ۳۰s | برای speaker continuity و merge |
| min speech | ۰٫۳s | فیلتر سکوت |
| max speakers | ۶ (قابل تنظیم) | hint به clustering |
| sample rate | ۱۶ kHz mono | pyannote requirement |

### ۶.۲ الگوریتم

```
1. Preprocess: resample to 16kHz mono WAV, normalize RMS, light denoise (optional)
2. VAD: Silero VAD → speech regions (skip silence)
3. Chunk: split at silence boundaries, 10-min chunks, 30s overlap
4. Parallel process: N workers (GPU concurrency 4) → per-chunk diarization
   (segmentation + embedding + local clustering)
5. Global merge: collect all embeddings across chunks → cosine similarity matrix
   → AHC/VBx clustering with threshold (0.5–0.6) → global speaker IDs
   → speaker labels across chunks remapped by embedding similarity
6. Overlap handling: 30s overlap → segments in overlap assigned to majority speaker
7. Output: list of {start_ms, end_ms, speaker_id, confidence}
```

### ۶.۳ Speaker merge across chunks

- برای هر chunk، local speaker embeddings (centroid) استخراج می‌شود.
- cross-chunk cosine similarity matrix ساخته می‌شود.
- AHC با threshold ۰٫۵۵ (⚠ needs tuning on Farsi) → global IDs.
- اگر chunk جدید speaker جدیدی دارد که به هیچ existing cluster نزدیک نیست → new global ID.

### ۶.۴ پیچیدگی زمانی

| Audio length | Chunks (10min) | Workers (4) | Wall time (GPU, RTF 10×) | Wall time (optimized, RTF 30×) |
|---|---|---|---|---|
| ۳۰ min | ۳ | ۴ | ~۳ min | ~۱ min |
| ۱ hr | ۶ | ۴ | ~۶ min | ~۲ min |
| ۳ hr | ۱۸ | ۴ | ~۱۸ min | ~۶ min |
| ۵ hr | ۳۰ | ۴ | ~۳۰ min | ~۱۰ min |

**هدف SLO:** ۳ ساعت audio → < ۵ دقیقه (با optimization). ⚠ needs lab confirmation.

---

## ۷. Queue & scheduling (aiservice)

از task queue موجود (`task_queue.py`) استفاده می‌کنیم، با یک task kind جدید `diarize`:

### ۷.۱ تغییرات لازم

| مؤلفه | تغییر |
|---|---|
| `task_queue.py` | اضافه کردن branch `elif task["kind"] == "diarize"` در `_run` |
| `tasks.py` (router) | endpoint جدید `POST /v1/audio/diarize` (multipart audio) |
| `model_builder.py` | model kind `diarization` (pyannote 3.1) |
| `catalog.py` | ثبت مدل `pyannote-diarization-3.1` |
| `speech_segmentation.py` | reuse `diarization_regions` یا new `diarize_full()` |

### ۷.۲ Queue policy

| پارامتر | مقدار | توضیح |
|---|---|---|
| `QUEUE_LIMIT` | ۱۰۰۰ (موجود) | work beyond capacity queued, not refused |
| `QUEUE_PER_KEY_LIMIT` | ۰ (unlimited) یا ۵ | fairness per tenant |
| `TASK_WORKERS` | ۴ (CPU) + GPU workers | concurrency |
| `REMOTE_WORKERS` | ۲ (موجود) | برای remote models |
| `STALE_SECONDS` | ۱۲۰s | heartbeat reap |
| `MAX_ATTEMPTS` | ۲ | retry on failure |
| priority | diarize = normal (after ASR) | ASR priority higher |

### ۷.۳ Idempotency

- کلید: `diarize-{audio_sha256}-{chunk_count}-{model_version}` (stable).
- retry همان task را re-attach می‌کند (موجود در `stable_asr_key` pattern).

### ۷.۴ Cancellation

- کاربر می‌تواند cancel کند (`cancel_requested` flag موجود).
- GPU worker باید cancel را check کند (موجود در heartbeat).

---

## ۸. API contract

### ۸.۱ aiservice (internal)

```
POST /v1/audio/diarize
  multipart: file (audio), model (optional), num_speakers (optional), language (fa)
  → 202 {task_id, status: "queued"}
GET  /v1/tasks/{task_id}
  → {status, result: {segments: [{start_ms, end_ms, speaker_id, confidence}], speakers: [{id, embedding_b64}]}}
POST /v1/audio/diarize/sync (برای audio کوتاه < 5 min)
  → {segments: [...]}
```

### ۸.۲ platform (sedasanj) — exposed to app

```
POST /v1/jalase-negar/meetings/{meeting_id}/diarize
  query: num_speakers?
  (صدای assemble‌شده از object storage؛ وقتی تکه‌ها کامل upload شده‌اند)
  → 202 {task_id, status_url}
POST /v1/jalase-negar/meetings/{meeting_id}/diarize/audio
  multipart: file (WAV کامل دستگاه), num_speakers (اختیاری)
  (برای تحلیل دقیق بعد از ضبط، پیش از کامل‌شدن upload تکه‌ها)
  → 202 {task_id, status_url}
GET  /v1/jalase-negar/meetings/{meeting_id}/diarize/{task_id}
  → {status, segments: [...], status_url}
```

**جلسه‌های سازمانی** همان قرارداد را زیر ماژول جلسه‌ها دارند و با کلید سازمان احراز می‌شوند:

```
POST /v1/meetings/{meeting_id}/diarize/audio
GET  /v1/meetings/{meeting_id}/diarize/{task_id}
```

اپ بر اساس `workspace` جلسه یکی از دو مسیر را انتخاب می‌کند؛ توکن سازمان از
`ConnectionStore.orgToken()` می‌آید (در حالت فقط‌سازمانی، توکن اصلی همان کلید سازمان است).

**Billing:** این endpoint‌ها در `jalase_billing` / `usage` / `token_grants` حساب **نمی‌شوند** (free). باید در router با flag free mark شوند (⚠ نیاز به تأیید: آیا platform یک decorator/flag برای free endpoints دارد؟).

### ۸.۳ app (Flutter)

```dart
// پیاده‌شده در lib/core/speaker/server_diarizer.dart
class ServerDiarizationClient {
  Future<ServerDiarizationTask> submit({endpoint, apiKey, File audioFile, int? numSpeakers});
  Future<List<SpeakerTurn>> wait(task, {apiKey, interval, timeout});
  Future<List<SpeakerTurn>> diarize({endpoint, apiKey, File audioFile, int? numSpeakers, timeout});
}

class FallbackDiarizer {
  // server را اول امتحان می‌کند؛ روی exception یا نتیجهٔ خالی → UtteranceDiarizer لوکال
}
```

**رفتار فعلی اپ:** تشخیص گوینده روی دستگاه و روی سرور دو کلید جداگانه با پیش‌فرض خاموش‌اند. وقتی کاربر به سرور متصل است، `remoteMeetingId` دارد و «تشخیص گوینده روی سرور» روشن شده، صوت جلسه (اگر همهٔ قطعات ارسال شده باشند همان WAV سرور، وگرنه WAV کامل) به `POST …/diarize/audio` می‌رود و اپ تا پایان task صبر می‌کند. اگر سرور خطا بدهد، جلسه‌های کوتاه‌تر از ۱۵ دقیقه فقط با مدل‌های نصب‌شده روی دستگاه اجرا می‌شوند، اما جلسه‌های بلندتر از ۱۵ دقیقه وضعیت «ناموفق» می‌گیرند و دیگر بی‌صدا به مسیر لوکال نمی‌افتند (اجرای لوکال کل waveform را در حافظه می‌خواهد و روی جلسهٔ بلند شبیه گیر کردن اپ می‌شود). task پذیرفته‌شده در تنظیمات محلی ذخیره می‌شود؛ اگر برنامه بسته شود، اجرای بعدی همان task را poll می‌کند و صوت دوباره فرستاده نمی‌شود (تا ۶ ساعت؛ پس از آن task تازه ساخته می‌شود). در اندروید یک سرویس foreground از نوع dataSync تا پایان ارسال/تحلیل، فرایند را در پس‌زمینه زنده نگه می‌دارد و کار از وضعیت ذخیره‌شده ادامه می‌یابد.

**طول audio:** مسیر سرور سقف ۴۰ دقیقه‌ای اپ را ندارد؛ فقط برای ساخت voiceprint، بازه‌های کوتاه (حداکثر ۲۰ ثانیه از هر cluster) با `readChannelSamples(fromMs/toMs)` از دیسک خوانده می‌شود. مسیر لوکال همچنان به‌خاطر نگه‌داشتن کل waveform در حافظه سقف ۴۰ دقیقه دارد. مدت انتظار سرور = `(duration/4 + 15)` دقیقه، محدود به ۲۰–۹۰ دقیقه. chunking سمت سرور (بازه‌های ۵ دقیقه‌ای با ۱۰ ثانیه overlap و merge سراسری گوینده‌ها) در `aiservice/asr_service/services/speech_segmentation.py` پیاده شده است؛ پیشرفت هر بازه در فیلد `progress` پاسخ `GET /v1/tasks/{id}` گزارش می‌شود و اپ آن را روی نوار پیشرفت نشان می‌دهد. این مسیر با مدل‌های واقعی روی ۶۱۳ ثانیه صوت دو گوینده آزمایش شده است (⚠ با sherpa-onnx 2.0.4 و نه نسخهٔ pin‌شدهٔ 1.12.39، و هنوز روی بودجهٔ CPU استقرار نه).

---

## ۹. Voiceprint matching (فاز ۲)

بعد از diarization، هر speaker cluster یک embedding (centroid) دارد. platform می‌تواند این embedding را با `speaker_profiles` (stored, encrypted) match کند:

```
1. platform receives diarization result (segments + speaker embeddings)
2. for each speaker embedding:
   - query speaker_profiles for this tenant/user
   - cosine similarity with stored voiceprints
   - if sim > accept_threshold (0.50) and margin > 0.06 → assign name
   - else → "گوینده N"
3. return named segments to app
```

**مزیت:** matching روی سرور → گوشی نیاز به CAM++ ندارد (اما همچنان برای fallback لوکال نگه داشته می‌شود).

⚠ **بلوکر مهم:** voiceprintهای فعلی در `speaker_profiles` با مدل موبایل **CAM++** (`campplus-sv-zh-en-16k`) ساخته شده‌اند، ولی embedding موجود در `aiservice` مدل **sherpa/WeSpeaker** (`speaker-embedding.onnx`) است. این دو فضای embedding متفاوت‌اند و cosine بین آن‌ها معتبر نیست. قبل از فاز ۲ باید یکی از این‌ها انجام شود: مدل سروری سازگار با CAM++، یا re-enrollment سمت سرور، یا فیلتر `model_id` و عدم match بین مدل‌های ناسازگار. نیازمند تصمیم محصول/آزمایش لب.

⚠ **نیازمند تأیید لب:** آستانه‌های accept/margin (۰٫۵۰/۰٫۰۶) از `speaker_matcher.dart` بدون محک فارسی هستند.

---

## ۱۰. Fallback policy

| شرط | رفتار | توضیح |
|---|---|---|
| سرور در دسترس + مشغول نیست | ServerDiarizer | پیش‌فرض |
| HTTP ۵۰۳ (queue full) | fallback لوکال | retry خودکار فعلاً ندارد |
| timeout | fallback لوکال | انتظار ۲۰–۹۰ دقیقه بر اساس طول جلسه |
| network error / offline | LocalDiarizer فوری | بدون تلاش سرور |
| toggle حریم خصوصی off | LocalDiarizer | کاربر نمی‌خواهد audio به سرور برود |
| audio < ۵ min | sync endpoint (سریع‌تر) | پیاده نشده؛ فعلاً همان async |
| audio بلند (> ۴۰ min) | async server task | فقط مسیر سرور؛ مسیر لوکال سقف دارد |

**Telemetry:** هر fallback log شود (reason, audio_duration, device) برای monitoring.

---

## ۱۱. Privacy & opt-in

- **Toggle:** «تشخیص گوینده روی سرور» (پیش‌فرض: روشن برای کاربران متصل به سازمان، خاموش برای حساب شخصی — ⚠ تصمیم محصول).
- **اطلاع‌رسانی:** در onboarding و settings توضیح داده شود که audio به سرور ارسال می‌شود.
- **GDPR/حریم خصوصی:** audio بعد از diarization حذف شود (یا با retention policy). embeddings رمزشده ذخیره شوند (موجود).
- **consent:** voiceprint matching نیاز به consent (موجود در `speaker_profiles`).

---

## ۱۲. Monitoring & SLOs

| SLO | هدف | اندازه‌گیری |
|---|---|---|
| RTF (real-time factor) | < ۰٫۱ (۱۰× واقعی) روی GPU | `duration_audio / duration_processing` |
| Latency (۳ hr audio) | < ۵ min (با optimization) | task completion time |
| Availability | ۹۹٫۵٪ | uptime aiservice |
| Fallback rate | < ۵٪ | telemetry |
| DER (دقت) | < ۱۰٪ روی ۲–۳ گویندهٔ تمیز | محک فارسی (⚠ نیازمند ساخت) |
| Queue depth | < ۱۰۰ | `queue_stats()` |
| GPU utilization | ۶۰–۸۰٪ | nvidia-smi |

**Alerts:**
- Queue depth > ۵۰۰ → scale out
- Fallback rate > ۱۰٪ → investigate
- GPU OOM → quarantine + alert
- Task failure rate > ۲٪ → alert

---

## ۱۳. Cost & scaling

| محور | برآورد |
|---|---|
| GPU (۱× A10G / RTX 4090) | ~$۰٫۵–۱/hr (cloud) یا یک‌بار خرید |
| Throughput (۱ GPU، RTF ۱۰×) | ۱۰ hr audio / wall hour |
| Throughput (۴ GPU، RTF ۱۰×) | ۴۰ hr audio / wall hour |
| Storage (audio chunks) | ephemeral (حذف بعد از diarization) |
| Storage (embeddings) | ~۱ KB/profile (negligible) |

**مقیاس‌پذیری:**
- Horizontal: چند instance aiservice behind load balancer.
- Vertical: GPU قوی‌تر (A100 → RTF ۴۰×).
- Auto-scaling: بر اساس queue depth.

**کاملاً رایگان برای کاربر:** بدون billing/token/credit. هزینهٔ compute روی infra سرور (یک‌بار یا ماهانه). برای scale، می‌توان یک tier «premium» با priority queue اضافه کرد (⚠ تصمیم محصول).

---

## ۱۴. پیاده‌سازی فازبندی

### فاز ۱ — MVP (۲–۳ هفته)
- [ ] aiservice: task kind `diarize` + endpoint `POST /v1/audio/diarize`
- [ ] model: pyannote 3.1 on CUDA (با CPU fallback)
- [x] chunking (۵ min, ۱۰s overlap) + speaker merge
- [ ] platform: proxy endpoint `/v1/jalase-negar/meetings/{id}/diarize` (free)
- [ ] app: `ServerDiarizer` + `FallbackDiarizer` (server first, local fallback)
- [ ] telemetry: fallback reason logging

### فاز ۲ — Voiceprint matching (۱–۲ هفته)
- [ ] platform: embedding extraction + cosine match with `speaker_profiles`
- [ ] app: نمایش نام‌ها به جای «گوینده N»
- [ ] toggle حریم خصوصی

### فاز ۳ — Optimization (۲–۴ هفته)
- [ ] TensorRT / FP16 optimization
- [ ] NeMo برای enterprise scale (⚠ needs lab confirmation)
- [ ] caching نتیجهٔ سرور برای offline
- [ ] محک فارسی + tuning آستانه‌ها

---

## ۱۵. ریسک‌ها و سؤالات باز

| # | ریسک / سؤال | میتیگیشن |
|---|---|---|
| R1 | دقت pyannote روی فارسی نامشخص (بدون محک) | ساخت محک فارسی (⚠ needs lab confirmation) |
| R2 | aiservice queue ممکن است load جلسه‌نگار را تحمل نکند | load test (⚠ needs lab confirmation) |
| R3 | GPU VRAM برای ۳ hr audio (OOM) | chunking ۱۰ min + GC between chunks |
| R4 | Speaker label switching در long audio | VBx clustering (community-1) بهتر از AHC |
| R5 | privacy: audio به سرور می‌رود | opt-in toggle + retention policy |
| R6 | platform billing: آیا free endpoint decorator وجود دارد؟ | بررسی `jalase_billing.py` (⚠ needs code check) |
| R7 | HuggingFace token برای pyannote (gated model) | یک token org-level در aiservice config |
| R8 | نیاز به GPU hardware (cost) | CPU fallback (sherpa ONNX) برای سرورهای بدون GPU |

---

## ۱۶. مراجع

- `jalase-negar/docs/speaker-model-evaluation.md` — ارزیابی مدل‌های محلی گوینده
- `jalase-negar/docs/asr-benchmark.md` — بنچمارک ASR
- `sedasanj/apps/worker_asr/worker_asr/engine.py` — ASR engines (Whisper, VoiceSanj, Shenava)
- `sedasanj/apps/api/app/services/voicesanj.py` — VoiceSanj client (diarize param)
- `aiservice/asr_service/services/task_queue.py` — durable task queue
- `aiservice/asr_service/services/gpu_runtime.py` — GPU discovery & scheduling
- `aiservice/asr_service/services/speech_segmentation.py` — diarization_regions (sherpa)
- `sedasanj/apps/api/app/services/speaker_profiles.py` — voiceprint storage
- `sedasanj/apps/api/app/services/meeting_ingest.py` — meeting ingest (device_asr)
- Web research: pyannote 3.1 (forasoft.com, emergentmind.com), Baseten optimization (baseten.co), WhisperX (johal.in), pyannote community-1 (transcribex.io)

---

**⚠ نکتهٔ نهایی:** همهٔ ادعاهای دقت (DER) و سرعت (RTF) از benchmarks عمومی (pyannote 3.1 روی AMI/VoxConverse) هستند، نه روی جلسات فارسی. برای تأیید، نیاز به یک مجموعهٔ محک فارسی (۲–۶ گوینده، ۳۰–۶۰ min) و load test روی hardware سرور است. تا آن زمان، همهٔ اعداد با برچسب «⚠ needs lab confirmation» در نظر گرفته شوند.
## راهنمای ترک‌ها و رفع خطا

در جزئیات جلسه، تب «گوینده‌ها» ترک‌های متن را به ترتیب شروع نشان می‌دهد. از فیلتر گوینده برای محدود کردن فهرست، از دکمهٔ پخش برای شنیدن همان بازه و از لمس متن برای اصلاح گوینده یا تقسیم خط استفاده کنید. ترک‌هایی که به‌صورت دستی اصلاح شوند در تحلیل بعدی حفظ می‌شوند.

اگر پیام «تحلیل کامل نشد» نمایش داده شد، اتصال و تنظیم «تشخیص گوینده روی سرور» را بررسی و «تحلیل دوباره» را بزنید. برای ضبط‌های بیش از ۴۰ دقیقه مسیر سروری لازم است. اگر خطای `meeting_diarization_failed` ادامه داشت، مدیر باید تنظیم مسیر و پاسخ دریافت نتیجه را بررسی کند. پس از تلاش دوباره، زمان و گویندهٔ چند ترک را با پخش همان بازه بررسی کنید.

### تحلیل خودکار پس از ضبط

تحلیل خودکار جلسه‌های قابل ارسال نیز ابتدا از سرور استفاده می‌کند. اگر اتصال، تنظیمات یا سرویس سرور در دسترس نباشد، تحلیل روی گوشی انجام می‌شود. برای بررسی، تنظیم «تشخیص گوینده روی سرور»، اتصال حساب و تنظیمات سرویس تحلیل در پنل مدیر را بررسی کنید و سپس تحلیل دوباره را اجرا کنید. تطبیق نمونه‌های صدای ثبت‌شده همچنان روی گوشی انجام می‌شود. اجرای واقعی و سرعت سرور نیازمند آزمایش روی دستگاه و سرویس نصب‌شده است.
