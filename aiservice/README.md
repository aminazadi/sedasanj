# Persian ASR Service

سرویس چندمدلی تبدیل گفتار فارسی به متن با پنل مدیریت، دانلود قابل ادامه و آمار مصرف.
هیچ مدل هوش مصنوعی هنگام `docker build` یا startup دانلود نمی‌شود.

## اجرا

```bash
cp .env.example .env
# مقدار ASR_API_KEY را در .env تنظیم کنید
docker compose up -d --build
```

مدل‌های نصب‌شده از پنل مدیریت در `models/` ریشه AISERVICE ذخیره می‌شوند. این مسیر در Git
نادیده گرفته شده و استقرارهای بعدی همان فایل‌ها را بدون دانلود مجدد استفاده می‌کنند. در اولین
استقرار، مدل‌های موجود در volume قدیمی به‌صورت خودکار به این مسیر منتقل می‌شوند. مسیر میزبان
با `ASR_MODELS_DIR` قابل تغییر است.

برای شبکه‌هایی که دسترسی به PyPI محدود است، build به‌صورت پیش‌فرض از mirror ایرانی
لیارا استفاده می‌کند. منبع از `.env` قابل تغییر است:

```env
PIP_INDEX_URL=https://package-mirror.liara.ir/repository/pypi/simple/
PIP_FALLBACK_INDEX_URLS="https://mirrors.aliyun.com/pypi/simple/ https://mirrors.tuna.tsinghua.edu.cn/pypi/web/simple/"
PIP_DEFAULT_TIMEOUT=600
TORCH_INDEX_URLS="https://mirror.sjtu.edu.cn/pytorch-wheels/cpu/ https://download.pytorch.org/whl/cpu"
```

بعد از تغییر mirror، `docker compose build --no-cache` را اجرا کنید. مقدار
`PIP_EXTRA_INDEX_URL` عمداً خالی است تا pip مجدداً سراغ PyPI محدودشده نرود.
اگر mirror اصلی فایل بسته‌ای را نداشته باشد، نصب تمام وابستگی‌ها با آینه‌های جایگزین
به ترتیب تکرار می‌شود.

wheel سبک `+cpu` پایتورچ فقط روی index رسمی PyTorch و آینه‌های آن منتشر می‌شود و هیچ
mirror عمومی PyPI آن را ندارد؛ نسخهٔ معمولی PyPI روی Linux حدود ۲ گیگابایت بستهٔ
بی‌استفادهٔ NVIDIA را هم می‌آورد. به همین دلیل `TORCH_INDEX_URLS` فهرستی مرتب است و
build اولین mirrorی را که wheel را بدهد انتخاب می‌کند. اگر هیچ‌کدام پاسخ ندهند، ساخت با
`SS-DEP-0001` متوقف می‌شود.

نسخه `sherpa-onnx` روی `1.12.39` ثابت شده است؛ این نسخه برای Python 3.11 و Linux
x86_64/ARM64 wheel آماده دارد و روی mirror نیز موجود است.

پنل در `http://localhost:8000/admin` است. کلید واردشده فقط در `sessionStorage`
مرورگر نگهداری و برای API به شکل Bearer token ارسال می‌شود. داده‌ها و SQLite در volume
پایدار `asr-data` و مدل‌ها و فایل‌های `.part` در مسیر `models/` ریشه پروژه ذخیره می‌شوند.

پنل نصب، pause/ادامه، پیشرفت، سرعت، خطا، انتخاب مدل، نمودار ۱۴ روزه و جدول صفحه‌بندی‌شده
درخواست‌ها را نمایش می‌دهد. دانلودر از HTTP Range، retry با backoff، بازیابی پس از restart،
اعتبارسنجی اندازه‌های قطعی، SHA-256 manifest و فعال‌سازی اتمی bundle پشتیبانی می‌کند.

در بخش «پراکسی دانلود Hugging Face» می‌توان میزبان، پورت و اطلاعات ورود SOCKS5H را
تنظیم کرد. گزینه «ذخیره و تست» اتصال واقعی به Hugging Face، زمان پاسخ، HTTP status،
زمان آخرین بررسی و استفاده از DNS سمت پراکسی را نشان می‌دهد. رمز در پاسخ API یا پنل
بازگردانده نمی‌شود. پس از تغییر وابستگی‌ها image را دوباره build کنید.

## مدل‌ها

- Silero VAD (برای Shenava اجباری)
- GTCRN denoiser (اختیاری)
- Shenava Koochik CTC و RNNT
- Shenava Rizeh و Rizeh-Pizeh CTC
- Shenava Rizeh v1.5 روی موتور TinyASR (کتابخانهٔ native در ایمیج ساخته می‌شود)
- Faster Whisper Large v3
- Whisper Persian v4 (CTranslate2 INT8)
- BuzzASR Persian با tokenizer اختصاصی (CTranslate2 INT8)
- Dorna Llama3 8B در سه نسخه Q4_K_M، Q3_K_M و Q2_K

شناسه دقیق مدل در پنل و `GET /api/models` دیده می‌شود. مدل‌های CTC و RNNT با نقش‌های
صحیح فایل به sherpa-onnx داده می‌شوند. مدل‌ها به‌صورت lazy و تنها هنگام اولین درخواست load
می‌شوند؛ cache بارگذاری نیز حداکثر دو مدل را در RAM نگه می‌دارد. تمام مدل‌های نصب‌شده
همیشه قابل درخواست‌اند و مدل هر کار باید در همان درخواست مشخص شود. خارج شدن یک مدل از
cache فقط RAM را آزاد می‌کند و آن مدل را غیرفعال نمی‌کند.

وزن‌های Whisper Persian v4 و BuzzASR با revision ثابت و SHA-256 رسمی دریافت و هنگام نصب
به CTranslate2 INT8 تبدیل می‌شوند. فایل‌های pickle آموزشی دانلود نمی‌شوند. نصب تنها پس از
تطبیق tokenizer، بررسی artifact و load شدن موفق مدل به شکل اتمی کامل اعلام می‌شود. برای
تبدیل امن حداقل ۴۰GB فضای آزاد و ۳۲GB RAM برای کانتینر توصیه می‌شود.

## صف پایدار و API غیرهمگام

رونویسی صوت و پردازش متن به‌صورت مستقیم در چرخه درخواست HTTP اجرا نمی‌شوند. ورودی صوت
ابتدا در volume پایدار spool و سپس رکورد تسک و سابقه مصرف در یک transaction اتمیک ثبت
می‌شود. API با وضعیت `202 Accepted`، هدرهای `Location` و `Retry-After` و یک شناسه تصادفی
۱۲۸ بیتی پاسخ می‌دهد. workerها فقط به اندازه ظرفیت تنظیم‌شده کار claim می‌کنند؛ در نتیجه
موج درخواست باعث اجرای بی‌حد مدل‌ها و اشباع CPU/RAM نمی‌شود.

وضعیت‌های ممکن: `queued`، `running`، `retrying`، `succeeded`، `failed` و `cancelled`.
صف از SQLite در حالت WAL استفاده می‌کند، claim تسک با `BEGIN IMMEDIATE` اتمیک است، خطاها
با backoff و jitter دوباره امتحان می‌شوند و lease تسک‌های نیمه‌کاره پس از restart بازیابی
می‌شود. فایل ورودی پس از پایان حذف و نتیجه‌ها طبق TTL پاک می‌شوند.

### اجرای چند GPU NVIDIA

اجرای CPU پیش‌فرض باقی می‌ماند. برای ساخت و اجرای تصویر CUDA از NVIDIA Container Toolkit
و Docker Compose سازگار با رزرو GPU استفاده کنید:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

اگر تصویر ساخته شد ولی Docker خطای `could not select device driver "nvidia"` داد،
NVIDIA Container Toolkit باید روی **میزبان** نصب و برای Docker ثبت شود. ابتدا
`nvidia-smi` را روی میزبان اجرا کنید؛ اگر این دستور خطا داد، درایور NVIDIA را
پیش از ادامه نصب یا تعمیر کنید. روی Ubuntu/Debian:

```bash
bash <<'SH'
set -euo pipefail
nvidia-smi
sudo apt-get update
sudo apt-get install -y --no-install-recommends ca-certificates curl gnupg2
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
  | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
  | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker info --format '{{json .Runtimes}}'
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --no-build
SH
```

اگر `nvidia-ctk` از قبل نصب است، از دستور `sudo nvidia-ctk runtime configure`
به بعد اجرا کنید.

بسته‌های Ubuntu در تصویر GPU ابتدا از آینه ایرانی ArvanCloud و در صورت خطا از
آینه‌های USTC و Tsinghua نصب می‌شوند. برای تغییر ترتیب یا افزودن آینه دیگر،
`APT_UBUNTU_MIRRORS` را در `.env` با نشانی‌های جداشده با فاصله تنظیم کنید.
این مرحله فقط مخازن Ubuntu را می‌خواند تا خطای 403 مخزن NVIDIA موجود در تصویر پایه
مانع نصب بسته‌های سیستم نشود.

تصویر GPU از PyTorch 2.7.1/CUDA 12.6/cuDNN 9 و llama.cpp با CUDA استفاده می‌کند؛
CTranslate2 فقط وقتی CUDA را فعال می‌کند که کتابخانه و درایور داخل کانتینر قابل‌استفاده
باشند. پیش از deploy، خروجی دستور زیر و دسترسی Docker به `nvidia-smi` را بررسی کنید:

```bash
nvidia-smi --query-gpu=index,uuid,name,memory.total,memory.free,utilization.gpu --format=csv
```

`nvidia-smi -L` فقط فهرست کارت‌ها را نشان می‌دهد و به‌تنهایی دسترسی کانتینر یا VRAM آزاد
را تأیید نمی‌کند. workerهای محلی، ASR مبتنی بر faster-whisper، مدل‌های شنوا با معماری NeMo CTC، مدل GGUF، Laya و embeddingهای
PyTorch را در صورت پشتیبانی runtime روی GPU اجرا می‌کنند. سایر معماری‌ها روی CPU می‌مانند؛
درخواست‌های 9Router از worker محلی جدا هستند.

در `auto`، کار GPU تا ۳۰ ثانیه برای ظرفیت می‌ماند و سپس فقط با پذیرش کنترل فشار CPU به مسیر
CPU می‌رود. `gpu` این fallback را برای مدل‌های GPU-capable خاموش می‌کند و `cpu` همهٔ کارهای
محلی را به CPU می‌فرستد. در **تنظیمات ← زمان‌بند GPU** دستگاه‌ها، حداقل VRAM آزاد، انتظار CPU
و سقف هم‌زمانی را مدیریت کنید. سقف از یک کار برای هر GPU شروع می‌شود؛ پس از ده اجرای موفق
یک پله بالا می‌رود تا به سقف تنظیم‌شده برسد و OOM آن را کاهش می‌دهد. پنل `/admin` و
`GET /api/system-metrics` مصرف، ظرفیت مؤثر و خطای اخیر هر دستگاه را نمایش می‌دهند؛
`GET/PUT /api/gpu-runtime` تنظیمات را می‌خواند و ذخیره می‌کند.

#### مدیریت حافظه GPU (VRAM)

- شنوا (Sherpa CUDA) و تحلیل چت ناهمگام در پردازهٔ جداگانه اجرا می‌شوند؛ با پایان هر درخواست
  VRAM آن‌ها کاملاً آزاد می‌شود.
- Whisper، مدل‌های Embedding/Decision و GGUF هم‌زمان برای سرعت داخل سرویس resident می‌مانند.
  پس از `ASR_GPU_IDLE_TRIM_SECONDS` (پیش‌فرض `10`) بی‌کاری GPU، کش PyTorch به درایور برگردانده می‌شود
  (نه بعد از هر درخواست، تا درخواست‌های پشت‌سرهم کند نشوند).
- وقتی کاری روی GPU نیست، هر ثانیه بررسی می‌شود و پس از `ASR_GPU_IDLE_UNLOAD_SECONDS` (پیش‌فرض `5`، مقدار `0` یعنی خاموش) همهٔ مدل‌های resident بی‌کار از GPU برداشته می‌شوند. هزینه: اولین درخواست بعدی چند ثانیه برای بارگذاری مجدد مدل صبر می‌کند.
- اگر کار تازه روی GPU جا نشود، مدل‌های resident **بی‌کار** (در حال استفاده نیستند) همان GPU آزاد
  می‌شوند؛ مدل در حال استفاده هرگز لمس نمی‌شود. حذف یک مدل فقط همان مدل را از کش ASR خارج می‌کند.
- برای خاموش‌کردن: `ASR_GPU_MEMORY_MANAGER=0` و سپس راه‌اندازی مجدد کانتینر.
- ⚠ نیازمند تأیید آزمایشگاهی روی GPU واقعی: بازگشت `memory.used` به مقدار پایه پس از ۵۰ درخواست و
  بی‌کاری، و تأخیر p50/p95 نسبت به قبل (نباید بیش از ۳٪ بدتر شود).

#### اجرای شنوا روی GPU

تصویر GPU بسته `sherpa-onnx==1.12.39+cuda12.cudnn9` را از
[فهرست رسمی wheelها](https://k2-fsa.github.io/sherpa/onnx/cuda.html) نصب می‌کند.
شنوا کوچک v1، شنوا ریزه و شنوا ریزه‌پیزه با حالت `auto` یا `gpu` و کارت انتخاب‌شده
از زمان‌بند مشترک استفاده می‌کنند. شنوا کوچک v1.5 RNNT نیز با فایل‌های FP32 همین مسیر
GPU را دارد و نسخه INT8 برای اجرای CPU نگه داشته می‌شود. با نبود runtime سازگار، حالت `auto` روی CPU اجرا می‌شود؛
در حالت `gpu` کار تا فراهم شدن ظرفیت GPU منتظر می‌ماند. حالت `cpu` اجرای CPU را حفظ می‌کند.

طبق [راهنمای Sherpa](https://k2-fsa.github.io/sherpa/onnx/python/install.html)، provider پیش‌فرض
CPU است و CUDA در Python دستگاه صفر را هدف می‌گیرد. سرویس هر اجرای شنوا را با
`provider="cuda"` در پردازش جدا و `CUDA_VISIBLE_DEVICES` برابر UUID کارت رزروشده اجرا
می‌کند؛ بنابراین چند کارت تداخل ندارند و حافظه مدل پس از هر اجرا آزاد می‌شود.
برای RNNT، بارگذار از `from_transducer` با `model_type="nemo_transducer"` و سه فایل
`encoder.onnx`، `decoder.onnx` و `joiner.onnx` استفاده می‌کند؛ فایل‌های `*.int8.onnx`
فقط در مسیر CPU استفاده می‌شوند. هر دو مجموعه در
[مخزن رسمی مدل](https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx)
منتشر شده‌اند.
بارگذاری مدل برای هر درخواست تکرار می‌شود. سقف زمان هر اجرای CUDA با
`ASR_SHERPA_GPU_TIMEOUT_SECONDS` در محیط استقرار قابل تنظیم است؛ پیش‌فرض `900` ثانیه.

**خطای `SS-SVC-0001`:** کرش، اتمام مهلت، پاسخ نامعتبر یا بازگشت داخلی Sherpa به CPU
به‌عنوان شکست CUDA ثبت می‌شود. ابتدا بررسی بارگذاری cuDNN زیر را اجرا کنید، VRAM آزاد
و زمان اجرای صوت را بررسی کنید و در صورت نیاز سقف زمان را تغییر دهید یا در تنظیمات GPU
حالت CPU را انتخاب کنید. بعد از اصلاح، درخواست تازه بفرستید و در نتیجه تسک
`device_type="cuda"`، UUID کارت و متن خروجی را بررسی کنید.

برای تشخیص دقیق‌تر، خطای تسک و خطای اخیر کارت شامل `reason`، آخرین `stage` و در صورت
خروج پردازش، `exit_code` و نام سیگنال مانند `SIGABRT` یا `SIGKILL` است. خروجی خام پردازش،
مسیر صوت، متن تشخیص‌داده‌شده و مقادیر محیط در این پیام منتشر نمی‌شوند؛ فقط الگوهای شناخته‌شده
به دستهٔ خطا تبدیل می‌شوند. `stage=load_model` به بارگذاری مدل، `stage=read_audio` به خواندن
صوت و `stage=decode_audio` به اجرای مدل اشاره دارد. مرحله، آخرین نقطهٔ ثبت‌شده است و علت
قطعی شکست نیست.

- `reason=cuda_out_of_memory`: طول صوت یا هم‌زمانی GPU را کاهش دهید و درخواست تازه بفرستید؛
  این دسته در شمارندهٔ OOM کارت نیز ثبت می‌شود.
- `reason=library_load_failed`، `cudnn_failure` یا `cublas_failure`: وابستگی‌های ایمیج GPU و
  سازگاری نسخه‌ها را بررسی کنید؛ موفقیت تست کتابخانه‌های پایه، اجرای واقعی مدل را تضمین نمی‌کند.
- `reason=device_unavailable`: UUID کارت رزروشده و دسترسی کانتینر به همان کارت را بررسی کنید.
- `reason=audio_read_failed`: بازشدن و فشرده‌گشایی صحیح فایل صوتی همان تسک را بررسی کنید.
- `reason=timeout`: طول صوت یا `ASR_SHERPA_GPU_TIMEOUT_SECONDS` را بررسی کنید.
- `stage=decode_audio` فقط روی صوت‌های طولانی: worker صوت را در تکه‌های حداکثر ۳۰ ثانیه
  (`ASR_SHERPA_GPU_CHUNK_SECONDS`، برش در کم‌صداترین نقطه) رمزگشایی می‌کند؛ رمزگشایی یک‌جای
  کل تماس حافظهٔ GPU را با طول صوت بالا می‌برد. اگر باز هم شکست خورد، `exception=` نوع
  خطای داخلی را نشان می‌دهد؛ مقدار را کمتر کنید (مثلاً `15`) و تسک تازه بفرستید.
- `reason=worker_failed`: همان صوت اصلی و همان UUID کارت را با تست کوتاه موفق مقایسه کنید؛
  موفقیت دو ثانیه سکوت، موفقیت فایل اصلی یا کارت دیگر را ثابت نمی‌کند. `SIGKILL` به‌تنهایی
  اثبات کمبود VRAM نیست؛ محدودیت حافظهٔ کانتینر و رویدادهای سیستم را نیز بررسی کنید.

برای تأیید اصلاح، یک تسک تازه بفرستید و در صورت شکست، این فیلدها را در گزارش آن ببینید.
برای پیشگیری، پس از تغییر مدل یا ایمیج علاوه بر صوت کوتاه، یک صوت واقعی با طول متعارف را
روی هر کارت فعال آزمایش کنید. پیام‌های قدیمی تسک‌ها پس از به‌روزرسانی تغییر نمی‌کنند.

**خطای `SS-DEP-0002` و نصب‌های قدیمی RNNT:** اگر قبلاً فقط INT8 نصب شده باشد، فعال شدن
کارت به‌تنهایی کافی نیست. پس از به‌روزرسانی ایمیج، در صفحه «مدل‌ها» روی «تکمیل فایل‌های GPU»
در کارت شنوا کوچک v1.5 RNNT بزنید و تا پایان نصب صبر کنید. فایل‌های FP32 به بسته دانلود
افزوده شده‌اند و نصب قبلی تا پایان آماده‌سازی بسته جدید باقی می‌ماند. پس از پایان، دکمه
«آماده استفاده» برمی‌گردد. نیازی به حذف دستی مدل یا دیتای سرویس نیست.
در حالت `auto` تا قبل از تکمیل فایل‌ها CPU قابل استفاده است و دلیل
`gpu_artifacts_missing` در جزئیات تسک نشان داده می‌شود. در حالت `gpu` تسک منتظر
فایل‌ها و ظرفیت GPU می‌ماند. برای تأیید، بعد از پایان نصب و با runtime آماده، یک تسک
تازه بفرستید و `device_type="cuda"` و UUID کارت را بررسی کنید؛ کارِ شروع‌شده روی CPU
در میانه پردازش به GPU منتقل نمی‌شود. برای جلوگیری از تکرار، بسته کامل مدل را هنگام
انتقال سرور حفظ کنید. اجرای واقعی RNNT روی کارت میزبان باید پس از استقرار تأیید شود.

#### شاخص‌های زنده منابع

گیج پردازش GPU درصد واقعی گزارش‌شده توسط `nvidia-smi` را نشان می‌دهد؛ گیج VRAM درصد
حافظه مصرف‌شده را مستقل نمایش می‌دهد. صفر شدن پردازش پس از تسک طبیعی است و ماندن مدل‌های
دیگر در حافظه می‌تواند VRAM را اشغال نگه دارد. دما، توان و فن در صورت پشتیبانی کارت
نمایش داده می‌شوند؛ داده پشتیبانی‌نشده صفر فرض نمی‌شود.
پردازنده، RAM، دیسک و شبکه با نمونه‌برداری مستقل هر ثانیه به‌روز می‌شوند. شبکه نرخ دریافت
و ارسال و سقف خودکار مقیاس را نمایش می‌دهد؛ درصد پهنای باند فیزیکی محاسبه نمی‌شود.
این مقادیر نمونه‌های دوره‌ای هستند و پیک‌های کوتاه‌تر از فاصله نمونه‌برداری ممکن است دیده نشوند.

**خطای `SS-SYS-0001`:** اگر دریافت آمار قطع شود، گیج‌ها کم‌رنگ و زمان آخرین نمونه حفظ
می‌شود. اتصال سرویس و ورود پنل را بررسی کنید؛ با برقراری اتصال، به‌روزرسانی خودکار ادامه
می‌یابد. پس از بازگشت به تب مرورگر نیز نمونه تازه دریافت می‌شود.

#### خطای بارگذاری cuDNN — `SS-DEP-0001`

**نشانه‌ها:** کارت‌ها شناسایی می‌شوند، ولی اجرای Whisper با پیام
`Unable to load any of {libcudnn_ops.so...}` یا
`Cannot load symbol cudnnCreateTensorDescriptor` قطع می‌شود. سرویس ممکن است دوباره
راه‌اندازی شود و تسک پس از تمام شدن تلاش‌ها `Worker interrupted on final attempt` بگیرد.

**علت:** شناسایی کارت به معنی بارگذاری موفق cuDNN نیست. کتابخانه‌های NVIDIA نصب‌شده
در بسته‌های Python ممکن است در مسیر جست‌وجوی بارگذار سیستم نباشند؛ پیام بارگذاری همچنین
می‌تواند ناشی از وابستگی مفقود یا نسخه ناسازگار باشد.

**رفع:** تصویر GPU مسیرهای واقعی `nvidia/*/lib` و `torch/lib` را بعد از نصب بسته‌ها
در تنظیمات بارگذار ثبت می‌کند، `ldconfig` را اجرا می‌کند و بارگذاری cuBLAS و cuDNN،
از جمله نماد موردنیاز در `libcudnn_ops.so.9`، را در یک پردازش تازه بررسی می‌کند.
اگر این بررسی شکست بخورد، ساخت با کد `SS-DEP-0001` متوقف می‌شود.
پس از دریافت نسخه اصلاح‌شده، در پوشه `aiservice` اجرا کنید:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml build persian-asr
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --no-build persian-asr
docker compose -f docker-compose.yml -f docker-compose.gpu.yml exec persian-asr \
  python /usr/local/bin/configure-gpu-libraries.py --check
```

**تأیید:** دستور آخر باید با کد خروج `0` تمام شود. سپس یک درخواست جدید تبدیل صوت
با همان مدل ارسال کنید و موفقیت نتیجه و ثابت ماندن تعداد restartها را بررسی کنید؛
تسک‌هایی که قبلاً شکست خورده‌اند خودکار دوباره اجرا نمی‌شوند.

**پیشگیری:** همیشه هر دو فایل Compose را در دستورهای build و up نگه دارید و بعد از
تغییر نسخه بسته‌های CUDA بررسی بالا و یک تبدیل واقعی صوت را تکرار کنید.
مرجع: [راهنمای رسمی faster-whisper](https://github.com/SYSTRAN/faster-whisper/blob/master/README.md#gpu).

تنظیمات مهم:

- `ASR_TASK_WORKERS`: تعداد workerهای صف پایدار.
- `ASR_LLM_MAX_CONCURRENT`: سقف سراسری contextهای مستقل llama.cpp (پیش‌فرض `2`). context بیکار یک مدل هنگام نیاز مدل دیگر تخلیه می‌شود تا مجموع نسخه‌های مقیم RAM از این سقف عبور نکند.
- `ASR_MAX_CONCURRENT`: سقف مشترک inference برای صف و Chat Completions؛ افزایش آن throughput را بیشتر ولی RAM هر مدل را نیز بیشتر مصرف می‌کند.
- مقدار `0` برای `ASR_MAX_CONCURRENT` و `ASR_TASK_WORKERS` سقف را از CPU محاسبه می‌کند. scheduler از `ASR_INITIAL_CONCURRENT` (پیش‌فرض `1`) شروع می‌کند، در وضعیت سالم تدریجی بالا می‌رود و هنگام عبور CPU/RAM از آستانه یا مشاهدهٔ Linux PSI کاهش می‌یابد.
- `ASR_ADMISSION_CPU_PERCENT` و `ASR_ADMISSION_MEMORY_PERCENT`: آستانهٔ توقف شروع job جدید (پیش‌فرض هر دو `80`). jobهای در حال اجرا قطع نمی‌شوند.
- `ASR_MIN_THREADS_PER_JOB`: حداقل سهم thread هر ASR موازی در محاسبهٔ سقف خودکار (پیش‌فرض `4`).
- `ASR_AUTO_MAX_CONCURRENT`: سقف ایمنی حالت خودکار (پیش‌فرض `8`)؛ سقف واقعی می‌تواند بر اساس CPU و حداقل thread هر job کمتر باشد.
- `ASR_CPU_THREADS`: سقف threadهای داخلی هر inference؛ مقدار `0` آن را از CPU affinity و سهمیه cgroup محاسبه می‌کند و مقدار صریح نیز برای جلوگیری از oversubscription محدود می‌شود.
- `ASR_CPU_BUDGET_PERCENT`: بودجهٔ threadهای native inference بر حسب درصد CPU قابل مشاهده؛ پیش‌فرض `90` است.
- `ASR_WHISPER_BEAM_SIZE`: beam پیش‌فرض Whisper (پیش‌فرض `2`)؛ مقدار `1` سریع‌تر است و `5` برای دقت بیشتر، اما روی CPU بسیار پرهزینه‌تر است.
- `ASR_WHISPER_TEMPERATURE`: دمای decoding Whisper (پیش‌فرض `0`)؛ از temperature fallback چندمرحله‌ای و کند در فایل‌های دشوار جلوگیری می‌کند.
- `ASR_ENABLE_DENOISER`: به‌صورت پیش‌فرض `0` است. با مقدار `1`، GTCRN فقط پس از شکست فایل اصلی با VAD روشن و خاموش اجرا می‌شود؛ هیچ‌گاه جایگزین بی‌قیدوشرط فایل اصلی نیست. اگر هر دو مسیر segment ندهند، task با خطای قابل‌تشخیص پایان می‌یابد، نه با خروجی خالیِ موفق.
- Chat Completions و taskهای ASR/Text از یک ظرفیت مشترک استفاده می‌کنند. Chatهای پذیرفته‌شده به‌ترتیب ورود (FIFO) در حالت `queued` می‌مانند؛ پس از پر شدن سقف صف، درخواست جدید با `503` رد می‌شود.
- `ASR_QUEUE_PER_KEY_LIMIT` (پیش‌فرض ۰ = نامحدود): سقف taskهای فعال هر API key؛ برای جلوگیری از پر کردن کل صف توسط یک مشتری. `ASR_QUEUE_LIMIT` اکنون پیش‌فرض ۱۰۰۰ است.
- `ASR_REMOTE_WORKERS` (پیش‌فرض ۲): تعداد workerهای 9Router. `ASR_DRAIN_SECONDS` (پیش‌فرض ۲۵): هنگام توقف سرویس، claim جدید متوقف می‌شود و taskهای در حال اجرا این‌قدر فرصت پایان دارند؛ `/ready` در این مدت `draining` برمی‌گرداند.
- `ASR_GPU_UNAVAILABLE_TTL_SECONDS` (۲۱۶۰۰)، `ASR_TASK_MAX_INTERRUPTIONS` (۵)، `ASR_CAPACITY_REQUEUE_MAX_SECONDS` (۸۶۴۰۰)، `ASR_CAPACITY_MAX_REQUEUES` (۳۰)، `ASR_GPU_SUPERVISOR_SECONDS` (۱۵)، `ASR_MAINTENANCE_SECONDS` (۱۰)، `ASR_GPU_QUARANTINE_THRESHOLD` (۳)، `ASR_OOM_SPLIT_TTL_SECONDS` (۱۸۰۰)، `ASR_CUDA_COMPUTE_TYPE` (پیش‌فرض برابر `ASR_COMPUTE_TYPE`): ⚠ مقدار مناسب `ASR_CUDA_COMPUTE_TYPE` (مثلاً `float16`) باید روی GPU واقعی تأیید شود.
- `GET /metrics` (فقط مدیر): متریک Prometheus برای عمق صف، قدیمی‌ترین task منتظر و وضعیت GPUها.
- `ASR_QUEUE_LIMIT`، `ASR_QUEUE_MAX_AUDIO_MB` و `ASR_QUEUE_MAX_MODEL_RUNS`: سقف تعداد task، مجموع فایل صوتی فعال و تعداد model-runهای فعال.
- `ASR_HTTP_MAX_IN_FLIGHT`، `ASR_SYNC_CHAT_MAX_IN_FLIGHT` و `ASR_HTTP_ADMISSION_WAIT_SECONDS`: سقف کل درخواست‌های HTTP، سقف اتصال‌های همگام Chat و مهلت کوتاه ورود قبل از پاسخ کنترل‌شدهٔ `503`. اندازهٔ multipart و بدنه‌های JSON نیز جداگانه با `ASR_HTTP_MAX_BODY_MB` و `ASR_HTTP_MAX_JSON_BODY_MB` محدود می‌شود.
- `ASR_MAX_CONCURRENT_UPLOADS`: سقف uploadهای عبوری هم‌زمان از API. برای فایل بزرگ، upload مستقیم MinIO ترجیح دارد.
- `ASR_SPOOL_MAX_MB`، `ASR_SPOOL_MIN_FREE_MB` و `ASR_SPOOL_MIN_FREE_PERCENT`: بودجه و حداقل فضای آزاد spool؛ قبل و حین upload کنترل می‌شوند.
- `ASR_SYNC_CHAT_WAIT_SECONDS`: بیشترین زمان بازماندن اتصال `/v1/chat/completions` (پیش‌فرض ۱۲۰ ثانیه). task پس از timeout در صف می‌ماند و از `Location` قابل پیگیری است.
- `ASR_TASK_MAX_ATTEMPTS`: تعداد کل تلاش‌ها (پیش‌فرض ۲).
- `ASR_CHAT_TASK_TIMEOUT_SECONDS`: سقف اجرای هر تلاش تحلیل چت ناهمگام، شامل بارگذاری مدل (پیش‌فرض ۹۰۰ ثانیه، حداقل ۱۲۱). پس از اتمام زمان، فرایند inference همان تلاش متوقف می‌شود؛ پس از آخرین تلاش وضعیت `failed` با `error_code: "task_timeout"` است. این تنظیم بر Chat Completions قدیمی، ASR و Text اثری ندارد.
- `ASR_MAX_MODELS_PER_TASK`: حداکثر تعداد مدل مرتب در هر درخواست (پیش‌فرض ۵).
- `ASR_TASK_STALE_SECONDS`: مهلت lease برای بازیابی پس از crash.
- `ASR_TASK_RESULT_TTL_HOURS`: عمر نتیجه و metadata تسک (پیش‌فرض ۷ روز).

### تحلیل متنی سفارشی بدون اتصال HTTP طولانی

این API علاوه بر `/v1/chat/completions` ارائه می‌شود و مسیر پیشنهادی برای کار طولانی است. درخواست زیر فقط پس از ثبت در SQLite روی volume پایدار `/data` پاسخ می‌دهد، نه پس از بارگذاری/اجرای مدل. مدل باید از پیش نصب شده باشد و کلید دسترسی `chat` (یا `inference`) به آن داشته باشد. متن system آزاد است؛ خروجی JSON مورد نظر باید در همین متن درخواست شود و محتوای `message.content` نتیجه به همان شکل متن مدل تحویل می‌شود (JSON درونی خودکار parse یا تضمین نمی‌شود).

```http
POST /v1/chat/tasks
Authorization: Bearer YOUR_KEY
Idempotency-Key: call-analysis-123
Content-Type: application/json

{"model":"dorna-8b-q4_k_m","messages":[{"role":"system","content":"تماس را تحلیل کن؛ فقط JSON با کلیدهای summary و sentiment برگردان."},{"role":"user","content":"متن مکالمه فارسی..."}],"temperature":0.2,"max_tokens":1024}
```

پاسخ `202` شامل `Location: /v1/tasks/TASK_ID` و `Retry-After: 2` است؛ نمونهٔ فیلدهای اصلی:

```json
{"task_id":"a1b2c3","kind":"chat_async","status":"queued","status_url":"/v1/tasks/a1b2c3","result_url":"/v1/tasks/a1b2c3/result","attempts":0,"max_attempts":2,"error_code":null}
```

با همان کلید API، `GET /v1/tasks/TASK_ID` وضعیت‌های `queued`، `running`، `succeeded`، `failed` و `cancelled` را برمی‌گرداند (زمان backoff تلاش مجدد به‌صورت `queued` نمایش داده می‌شود). `GET /v1/tasks/TASK_ID/result` قبل از موفقیت `409` با `{"error":{"code":"result_not_ready","message":"Task is queued"}}` و بعد از موفقیت خود پاسخ کامل `chat.completion` مانند `{"id":"chatcmpl-...","object":"chat.completion","model":"dorna-8b-q4_k_m","choices":[{"index":0,"message":{"role":"assistant","content":"{\"summary\":\"...\"}"},"finish_reason":"stop"}]}` را برمی‌گرداند. وضعیت شکست `error_code` برابر `task_timeout` یا `model_failure` دارد؛ در دریافت نتیجه نیز `409` با همین کد بازگردانده می‌شود. `DELETE /v1/tasks/TASK_ID` کار صف‌شده را لغو می‌کند یا لغو کار جاری را درخواست می‌کند؛ فرایند کار جاری حداکثر طی چند ثانیه متوقف می‌شود. نتیجهٔ لغو قابل دریافت نیست (`409 task_cancelled`).

ثبت درخواست با کلید تکراری و بدنهٔ برابر همان `task_id` را حتی پس از restart می‌دهد؛ تغییر محتوا `409 idempotency_conflict` است. کلید برای هر API key جداست؛ پس از حذف دادهٔ منقضی‌شده، می‌توان همان کلید را برای کار تازه استفاده کرد. کدهای دیگر: `400 invalid_request`/`invalid_idempotency_key`، `401 authentication_failed`، `403 access_denied`، `404 model_unavailable` (یا برای task متعلق به کلید دیگر `task_not_found`)، `503 queue_full` همراه `Retry-After: 10`. خطاها قالب `{"error":{"code":"...","message":"..."}}` دارند. prompts و کلیدهای API در log ثبت نمی‌شوند؛ فقط صاحب همان کلید به محتوای task و نتیجه دسترسی دارد.

تعداد تلاش‌ها `ASR_TASK_MAX_ATTEMPTS` (پیش‌فرض ۲) است. کار صف‌شده پس از restart از SQLite بازیابی می‌شود؛ کار نیمه‌تمام، پس از توقف فرایند inference قبلی، با همان task ID در صورت باقی‌بودن تلاش‌ها دوباره اجرا می‌شود و در غیر این صورت شکست می‌خورد. این سیاست at-least-once برای تلاش قطع‌شده است، نه تضمین اجرای دقیقاً یک‌بارهٔ native inference؛ کار موفق دوباره اجرا نمی‌شود. نتیجه و idempotency تا `ASR_TASK_RESULT_TTL_HOURS` ساعت پس از پایان باقی می‌مانند و پاک‌سازی هنگام راه‌اندازی و سپس تقریباً هر ساعت انجام می‌شود. فقط یک instance سرویس روی volume SQLite پشتیبانی می‌شود.

این backend برای یک instance طراحی شده و بدون Redis/RabbitMQ نیز پایدار است. برای اجرای
چند سرور روی چند میزبان، queue باید با broker مشترک مانند Redis/RabbitMQ و worker مستقل
جایگزین شود؛ SQLite روی filesystem شبکه‌ای انتخاب مناسبی برای آن سناریو نیست.

## Upload مستقیم و قابل‌ادامه با MinIO

مسیر قدیمی `POST /v1/audio/transcriptions` برای سازگاری باقی می‌ماند، اما فایل را از
طریق HTTP سرویس ASR دریافت می‌کند. برای ترافیک بالا، profile اختیاری `object-storage`
یک MinIO خصوصی اجرا می‌کند و کلاینت partهای فایل را مستقیماً با URL امضاشده upload می‌کند.
در نتیجه ASR فقط metadata دریافت می‌کند و worker فایل را تنها وقتی ظرفیت inference آزاد
شد دانلود می‌کند.

پیش از اجرا، در `.env` مقادیر یکتا و امن زیر را قرار دهید:

```env
MINIO_ROOT_USER=asr-storage-admin
MINIO_ROOT_PASSWORD=a-long-random-secret-at-least-20-characters
ASR_S3_ENDPOINT=http://minio:9000
ASR_S3_PUBLIC_ENDPOINT=https://uploads.example.com
ASR_S3_BUCKET=asr-uploads
MINIO_API_CORS_ALLOW_ORIGIN=https://aiservice.voicesanj.ir
```

`ASR_S3_PUBLIC_ENDPOINT` باید یک hostname مستقل HTTPS باشد که Nginx Proxy Manager آن را
به پورت API MinIO (`9000`) forward می‌کند. از path زیر دامنهٔ اصلی استفاده نکنید؛ امضای
S3 به hostname و path حساس است. در NPM یک Proxy Host با `uploads.example.com` بسازید و
آن را فقط به MinIO:9000 متصل کنید؛ console پورت `9001` را عمومی نکنید. اگر NPM و این
compose روی یک Docker host هستند، هر دو را به یک network مشترک وصل کنید و در NPM upstream
را `minio:9000` قرار دهید. اگر روی دو میزبان هستند، فقط IP خصوصی MinIO:9000 را در firewall
برای IP سرور NPM مجاز کنید.

سپس اجرا کنید:

```bash
docker compose --profile object-storage up -d --build
```

فایل [`docker/minio/cors.json`](docker/minio/cors.json) origin پنل فعلی را مجاز می‌کند؛
اگر کلاینت وب شما روی دامنهٔ دیگری است، آن origin را پیش از deploy تغییر دهید. bucket خصوصی
است و URLهای part تنها ۱۵ دقیقه اعتبار دارند. MinIO روی همان VPS، پردازش ASR را از ترافیک
upload جدا می‌کند اما ظرفیت اینترنت آن VPS را افزایش نمی‌دهد؛ برای رفع اشباع لینک، همین API
را با endpoint عمومی R2/S3 یا MinIO روی یک سرور upload جدا استفاده کنید.

گردش کار کلاینت جدید:

1. `POST /v1/uploads` با `filename`، `audio_bytes`، `content_type` و در صورت امکان `sha256`.
2. برای هر part، `POST /v1/uploads/{upload_id}/parts/{part_number}` و سپس `PUT` مستقیم bytes
   به `url` پاسخ. مقدار header `ETag` هر پاسخ PUT را نگه دارید.
3. `POST /v1/uploads/{upload_id}/complete` با `parts: [{part_number, etag}]` به‌ترتیب صعودی.
4. `POST /v1/uploads/{upload_id}/transcriptions` با تنظیمات مدل. پاسخ همان `202` و `task_id`
   قرارداد قبلی را دارد.

برای ارسال اختیاری فایل gzip، در upload معمولی فیلد multipart `audio_encoding=gzip` را
ارسال کنید. در upload مستقیم، همراه `audio_encoding: "gzip"` مقدار دقیق
`uncompressed_audio_bytes` نیز الزامی است؛ `audio_bytes` همچنان حجم فایل فشرده و مبنای
partها است. سرویس gzip را پیش از پذیرش بررسی می‌کند و سقف ASR بر اساس حجم بازشده اعمال
می‌شود.

نمونهٔ ایجاد upload مستقیم gzip:

```json
{
  "filename": "sample.mp3",
  "audio_bytes": 124000,
  "audio_encoding": "gzip",
  "uncompressed_audio_bytes": 480000
}
```

part پیش‌فرض ۱۶MB است؛ برای فایل ۵۰۰MB، ۳۲ PUT قابل retry خواهید داشت. `sha256` اختیاری در
هنگام اجرای worker روی فایل دانلودشده اعتبارسنجی می‌شود تا کلاینت نتواند محتوای دیگری را با
metadata معتبر وارد صف کند.

## API رونویسی

```bash
curl -i http://localhost:8000/v1/audio/transcriptions \
  -H 'Authorization: Bearer YOUR_KEY' \
  -H 'Idempotency-Key: upload-42' \
  -F file=@sample.mp3 \
  -F model=shenava-koochik \
  -F response_format=verbose_json
```

نمونهٔ gzip:

```bash
curl -i http://localhost:8000/v1/audio/transcriptions \
  -H 'Authorization: Bearer YOUR_KEY' \
  -F file=@sample.mp3.gz \
  -F audio_encoding=gzip \
  -F model=shenava-koochik
```

برای تعریف failover روی همان فایل، فیلد multipart به نام `models` را به ترتیب دلخواه
تکرار کنید. هر مدل retryهای خودش را کامل می‌کند؛ فقط پس از شکست نهایی مدل بعدی اجرا
می‌شود و اولین موفقیت، مدل‌های باقی‌مانده را با دلیل `failover_not_needed` رد می‌کند:

```bash
curl -i http://localhost:8000/v1/audio/transcriptions \
  -H 'Authorization: Bearer YOUR_KEY' \
  -H 'Idempotency-Key: multi-upload-42' \
  -F file=@sample.mp3 \
  -F models=shenava-koochik \
  -F models=whisper-persian-v4 \
  -F models=buzzasr-persian \
  -F response_format=verbose_json
```

درخواست باید دقیقاً یکی از `model` یا `models` را داشته باشد. شناسه‌های تکراری مجاز
نیستند و ترتیب آرایه/فیلدها، ترتیب قطعی failover است. پاسخ درخواست چندمدلی یک JSON شامل
`results` مرتب، تلاش‌های ناموفق، اولین خروجی موفق و مدل‌های اجرا‌نشده است. وضعیت کلی با
اولین نتیجه معتبر `succeeded` می‌شود و فقط وقتی همه مدل‌ها شکست بخورند `failed` است؛
نتیجه batch کاملاً ناموفق نیز برای حفظ جزئیات خطای هر مدل قابل دریافت است. برای درخواست
تک‌مدلی، قرارداد و media typeهای قبلی بدون تغییر باقی مانده‌اند.

پاسخ شامل `task_id` و `status_url` است. کلاینت وضعیت را poll و پس از موفقیت نتیجه را دریافت می‌کند:

```bash
curl -H 'Authorization: Bearer YOUR_KEY' http://localhost:8000/v1/tasks/TASK_ID
curl -H 'Authorization: Bearer YOUR_KEY' http://localhost:8000/v1/tasks/TASK_ID/result
```

ارسال دوباره همان `Idempotency-Key` همان تسک را برمی‌گرداند و کار تکراری ایجاد نمی‌کند.
اگر همان کلید با ترتیب مدل‌ها، تنظیمات یا محتوای متفاوت استفاده شود، سرویس `409 Conflict`
برمی‌گرداند.
ارسال دقیقاً یکی از فیلدهای `model` یا `models` اجباری است؛ مفهوم مدل منتخب یا فعال وجود ندارد و همه مدل‌های نصب‌شده آماده
استفاده هستند. فرمت‌های `json`،
`verbose_json`، `text`، `srt` و `vtt` در endpoint نتیجه حفظ شده‌اند. مستندات تعاملی
Swagger در `/docs` قرار دارد. مستندات ReDoc کاربران در `/redoc/user` (با alias قدیمی
`/redoc`) و مستندات ReDoc مدیران در `/redoc/admin` در دسترس است. schemaهای تفکیک‌شده
نیز به‌ترتیب از `/openapi/user.json` و `/openapi/admin.json` قابل دریافت‌اند و
`/openapi.json` قرارداد کامل سرویس را برمی‌گرداند. لینک هر دو ReDoc در پنل مدیریت نیز
نمایش داده می‌شود.

## ساختار API

- `app.py`: entrypoint کوچک و ثابت ASGI
- `asr_service/api/`: endpointها، مدل‌های request/response و اسناد OpenAPI/ReDoc
- `asr_service/domain/`: کاتالوگ و تعریف مدل‌های دامنه
- `asr_service/services/`: صف، inference، پردازش متن، دانلود و آماده‌سازی مدل‌ها
- `asr_service/infrastructure/`: دیتابیس و تنظیمات شبکه
- `asr_service/web/`: رابط پنل مدیریت

## API مدیریت

- `GET /api/models`
- `POST /api/models/{id}/install|pause|resume`
- `GET /api/models/{id}/status`
- `GET /api/stats`
- `GET /api/usage?page=1&page_size=20` و `GET /api/usage/{id}` برای جزئیات و لاگ مدل‌ها
- `GET /v1/tasks/{task_id}` و `GET /v1/tasks/{task_id}/result`
- `DELETE /v1/tasks/{task_id}` برای لغو (اجرای جاری در نزدیک‌ترین نقطه امن متوقف می‌شود)
- `GET|PUT /api/proxy` و `POST /api/proxy/test`
- `POST /api/inference/interrupt-all` فقط برای مدیر: همهٔ taskهای فعال را لغو و process سرویس را restart می‌کند تا اجرای native فوراً متوقف شود.

کلید اصلی `ASR_API_KEY` تنها کلیدی است که به endpointهای مدیریتی `/api/*` دسترسی دارد.
کلیدهای کاربری از پنل ساخته می‌شوند، فقط یک‌بار نمایش داده می‌شوند و در دیتابیس صرفاً
به‌صورت SHA-256 (بهتر است همراه `ASR_API_KEY_PEPPER`) نگهداری می‌شوند. برای هر کلید می‌توان
مدل‌های مجاز، scope، سقف درخواست در دقیقه، انقضا و وضعیت فعال/مسدود را تعیین کرد. کلیدهای
کاربری به پنل یا API مدیریت دسترسی ندارند و هر کلید فقط taskهای خودش را می‌بیند.
`/health` عمومی است.

اگر GTCRN نصب باشد، پیش از هر موتور ASR به‌صورت خودکار اجرا می‌شود. برای Shenava وجود
Silero VAD کنترل می‌شود؛ segmentation اختصاصی Silero در این نسخه هنوز به worker پردازش
قطعه‌ای متصل نشده و Shenava فایل کامل را با resampling داخلی sherpa-onnx پردازش می‌کند.

## اصلاح متن و صورت‌جلسه با Dorna

پس از نصب یکی از نسخه‌های Dorna:

```bash
curl http://localhost:8000/v1/text/process \
  -H 'Authorization: Bearer YOUR_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"model":"dorna-8b-q4_k_m","operation":"correction","text":"متن خام رونویسی"}'
```

برای اجرای ترتیبی چند مدل Dorna از `models` استفاده کنید:

```json
{
  "models": ["dorna-8b-q4_k_m", "dorna-8b-q3_k_m"],
  "operation": "correction",
  "style": "formal",
  "text": "متن خام رونویسی"
}
```

در تاریخچه پنل، هر درخواست یک سطر خلاصه در خود جدول دارد. با بازکردن همان سطر، مدل‌ها
به ترتیب اجرا همراه با وضعیت، تعداد تلاش، زمان پردازش، خطا و لاگ مستقل نمایش داده می‌شوند.
اطلاعات جزئی فقط هنگام بازشدن آکاردئون دریافت می‌شود تا تاریخچه‌های بزرگ سبک بمانند.

برای صورت‌جلسه، `operation` را `minutes` و `style` را یکی از `formal`،
`semi_formal` یا `action` قرار دهید. دقیقاً یکی از `model` یا `models` اجباری است. اجرای GPU
مدل‌های GGUF از زمان‌بند مشترک و تنظیمات GPU پنل ادمین کنترل می‌شود.

## API سازگار با OpenAI برای مدل‌های متنی

هر مدل GGUF نصب‌شده با همان سه ورودی متداول قابل استفاده است: آدرس پایه، API key و نام
مدل. آدرس پایه برای SDKهای OpenAI برابر `http://localhost:8000/v1` است:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H 'Authorization: Bearer YOUR_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"model":"dorna-8b-q4_k_m","messages":[{"role":"user","content":"سلام"}]}'
```

پاسخ non-streaming از نوع `chat.completion` و پاسخ `stream:true` به‌صورت SSE و
`chat.completion.chunk` با پیام پایانی `[DONE]` است. `GET /v1/models` به‌صورت پیش‌فرض فقط مدل‌های متنی
را برمی‌گرداند. برای مدل‌های صوتی از `GET /v1/models?kind=asr` و برای هر دو از
`GET /v1/models?kind=all` استفاده کنید. خروجی فقط مدل‌های نصب‌شده و مجاز برای همان کلید
را با فیلد `kind` در قالب OpenAI برمی‌گرداند؛ مدل‌های صوتی
فقط در مسیر تبدیل صوت و مدل‌های متنی فقط در مسیر چت قابل استفاده‌اند. ثبت مدل در پنل به‌تنهایی
کافی نیست و نصب موفق (ایجاد `.complete`) نیز لازم است. قابلیت فعلی برای پیام متنی
و پارامترهای `temperature`، `top_p`، `max_tokens`/`max_completion_tokens`، `stop`،
`seed` و penaltyها پیاده شده است؛ ورودی multimodal و tool calling برای مدل‌های GGUF
فعلی تضمین نشده است.

## مدل‌های تصمیم‌گیری CPU

مدل‌های تصمیم‌گیری از مسیر `POST /v1/decisions` اجرا می‌شوند و از endpointهای chat یا
text-processing استفاده نمی‌کنند. فقط modelهای نصب‌شده با `kind=decision` پذیرفته می‌شوند.
کلید API باید scope `decision` یا `inference` و دسترسی به همان model را داشته باشد. هر پاسخ
شامل confidence، margin و `abstained` است و در confidence پایین هیچ fallback مولدی اجرا نمی‌شود.

در پنل مدل‌ها، Decision را انتخاب کنید. برای Hugging Face، repository عمومی و commit دقیق
۴۰ کاراکتری وارد کنید؛ سرور manifest و SHA-256 فایل‌ها را پیش از ثبت resolve می‌کند. برای
manifest مستقیم، هر خط به شکل `filename | https://... | sha256` است. دانلود پس از checksum و
offline smoke به‌صورت atomic نصب می‌شود. URL دارای credential و HTTP پذیرفته نمی‌شود.

نمونهٔ درخواست:

```bash
curl http://localhost:8000/v1/decisions \
  -H 'Authorization: Bearer YOUR_KEY' \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: decision-001' \
  -d '{"model":"support-router","state":"مشتری درخواست بازپرداخت دارد","questions":{"intent":{"type":"choice","instructions":"Choose one intent","criteria":["refund","billing","other"]}}}'
```

اگر نتیجه در زمان `ASR_DECISION_SYNC_WAIT_SECONDS` آماده باشد پاسخ `200` می‌گیرد؛ در غیر این
صورت `202` با `task_id` و header `Location` برای polling بازمی‌گردد. تنظیمات پایهٔ production
برای تصمیم‌گیری `ASR_DECISION_MAX_CONCURRENT=2`، `ASR_DECISION_CPU_THREADS=7`،
`ASR_DECISION_QUEUE_LIMIT=256`، `ASR_DECISION_TIMEOUT_SECONDS=20` و
`ASR_DECISION_CONFIDENCE_THRESHOLD=0.72` هستند.

## مدل سفارشی، API key و CORS

## 9Router

از بخش «تنظیمات» پنل ادمین می‌توان 9Router را برای ASR و Text/Chat به‌صورت مستقل فعال کرد. ابتدا `ASR_9ROUTER_SECRETS_KEY` را با یک Fernet key پایدار در محیط سرویس قرار دهید؛ کلید API 9Router پس از ثبت در SQLite رمزگذاری می‌شود و فقط وضعیت ثبت‌شدن آن در پنل نمایش داده می‌شود. آدرس پیش‌فرض `http://127.0.0.1:20128` است و می‌تواند به استقرار خصوصی یا Cloud تغییر کند.

دکمه «آزمایش اتصال» مسیرهای `/api/health` و `/v1/models` را بررسی می‌کند؛ «بازیابی مدل‌ها» فهرست Chat و STT را جداگانه می‌خواند. 9Router باید با API key و نسخهٔ امن پشت reverse proxy اجرا شود. هنگام فعال‌بودن، مدل انتخاب‌شده برای همان قابلیت تنها مدل قابل‌استفاده از API سرویس است و خطاهای شبکه، timeout، `429` و `5xx` طبق retry پایدار task تکرار می‌شوند.

در پنل مدیریت، مدل متنی GGUF با شناسه، نام نمایشی، URL مستقیم دانلود، نام فایل، اندازه
اختیاری و SHA-256 اختیاری ثبت می‌شود و سپس با همان دکمه نصب مدل‌های داخلی دانلود خواهد شد.
ثبت متناظر APIها با `POST /api/models` نیز ممکن است.

بخش «امنیت و شبکه» پنل، ساخت و مسدودسازی کلیدها و allowlist مربوط به CORS و IP را مدیریت
می‌کند. Origin باید کامل باشد (برای نمونه `https://app.example.com`). IP می‌تواند یک آدرس
یا CIDR باشد. Originهای خالی یعنی پاسخ CORS صادر نشود؛ IPهای خالی یعنی محدودیت IP روی
`/v1/*` اعمال نشود. سیاست جدید بدون restart اعمال می‌شود. توجه کنید CORS فقط مرورگر را
کنترل می‌کند، در حالی‌که IP allowlist در سمت سرور enforce می‌شود.


## خطای صف `gpu_unavailable`

اگر کاری در حالت «فقط GPU» با این کد متوقف شد، در داشبورد AISERVICE فعال بودن
دستگاه، پشتیبانی CUDA برای موتور مدل و نصب فایل‌های GPU مدل را بررسی کنید. اگر
اجرای CPU مجاز است، حالت اجرا را روی «خودکار» بگذارید. سپس درخواست ناموفق را دوباره
بفرستید و در تاریخچه، شروع پردازش و دستگاه انتخاب‌شده را بررسی کنید. پیش از انتخاب
حالت «فقط GPU»، یک کار آزمایشی با هر مدل اجرا کنید.
