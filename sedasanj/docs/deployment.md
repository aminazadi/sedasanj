# استقرار روی Ubuntu 24.04

## پیش‌نیاز سخت‌افزار

**با VoiceSanj (ASR/LLM ریموت):** حداقل ۴ هسته و ۸ گیگ RAM کافی است؛ سرویس‌های
`llm1`/`llm2` به‌صورت پیش‌فرض بالا نمی‌آیند.

**با مدل محلی (Dorna روی CPU):** CPU با AVX2 و حداقل ۱۶ هسته، ۶۴ گیگابایت RAM
(۲ نمونه llama-server)، و SSD با حداقل ۵۰۰ گیگابایت. در `.env` مقدار
`COMPOSE_PROFILES=local-llm` را بگذارید و محدودیت‌های `LLM_CPUS` / `LLM_MEMORY` را
با سخت‌افزار هماهنگ کنید.

## گام‌ها

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 ffmpeg
echo 'vm.overcommit_memory=1' | sudo tee /etc/sysctl.d/99-sedasanj-redis.conf
sudo sysctl --system
sudo mkdir -p /srv/cbi/models /srv/backup
# Place the models in /srv/cbi/models:
#   dorna-llama3-8b-instruct-q4_k_m.gguf
#   shenava-koochik-int8.bin
git clone https://github.com/aminazadi/cbi-voice-analytics.git /srv/cbi
cd /srv/cbi/sedasanj/deploy      # در monorepo پوشهٔ deploy زیر sedasanj/ است
cp .env.example .env && ${EDITOR:-nano} .env      # همه رمزها و تنظیمات شبکه را پر کنید
docker compose config --quiet
../scripts/deploy.sh                    # هر ایمیج را یک‌بار می‌سازد و چیزی pull نمی‌کند
docker compose logs -f migrate
```

`scripts/deploy.sh` هر ایمیج را با تگ هش محتوا می‌سازد: کد تغییرنکرده دوباره ساخته نمی‌شود و
هنگام `up` هیچ ایمیجی pull نمی‌شود. کش BuildKit را پاک نکنید (`docker builder prune`,
`docker system prune`) وگرنه اولین دیپلوی بعدی همهٔ وابستگی‌ها را دوباره نصب می‌کند.

### بررسی APK جلسه‌نگار

اگر هنگام ثبت نسخه خطای `apk_inspection_unavailable` دیده می‌شود، در فایل
`.env` استقرار مقدار `JALASE_NEGAR_APK_CERT_SHA256` را روی اثر انگشت عمومی
گواهی امضای APK رسمی تنظیم کنید. ایمیج API ابزارهای بررسی را هنگام ساخت نصب می‌کند.
از پوشهٔ `sedasanj/deploy` سرویس را بازسازی کنید و اجرای ابزارها را بررسی کنید.

```bash
../scripts/deploy.sh up -d api
docker compose exec -T api aapt2 version
docker compose exec -T api apksigner version
```

پس از نمایش نسخهٔ هر دو ابزار، APK رسمی را دوباره در پنل بارگذاری کنید.

### توقف مایگریشن میز پیگیری

اگر لاگ سرویس `migrate` در مرحلهٔ `0091_task_workspace` شامل
`AmbiguousParameterError` و `character varying versus text` است، نسخهٔ اصلاح‌شدهٔ
کد را دریافت کنید. علت، استفاده از یک پارامتر مشترک برای عنوان مقاله از نوع
`VARCHAR` و متن‌های راهنما از نوع `TEXT` است. سپس از پوشهٔ `sedasanj/deploy`
تصویرها را بازسازی و استقرار را دوباره اجرا کنید:

```bash
git pull --ff-only
../scripts/deploy.sh
docker compose logs --tail=100 migrate
docker compose ps -a
```

برای تأیید، سرویس `migrate` باید با کد `0` تمام شود و سرویس‌های وابسته شروع شوند.
اگر خطا باقی ماند، نام مایگریشن و نوع خطای جدید را بررسی کنید. برای عبور از خطا،
نسخهٔ Alembic را دستی تغییر ندهید و volume دیتابیس را حذف نکنید. در تست‌های
مایگریشن نیز نوع ستون‌ها را مطابق دیتابیس اصلی نگه دارید تا این ناسازگاری
پیش از استقرار شناسایی شود.

پیش از هر اجرای Redis، سرویس `redis-aof-repair` صحت AOF پایدار را بررسی می‌کند. اگر AOF
ناقص باشد، ابتدا یک کپی کامل در `aof-repair-backups` همان volume می‌سازد و سپس repair رسمی
Redis را اجرا می‌کند. فایل سالم بدون هیچ تغییری عبور داده می‌شود.

در `.env` این دو مقدار اجباری‌اند:

- `PUBLISH_ADDRESS`: آدرس IP متعلق به همین VPS که سرور Nginx Proxy Manager می‌تواند به آن برسد.
  از `0.0.0.0` استفاده نکنید. اگر بین دو VPS شبکه خصوصی یا WireGuard دارید، IP همان شبکه بهترین گزینه است.
- `NPM_PROXY_IP`: آدرس مبدأ اتصال‌های Nginx Proxy Manager به این VPS. Uvicorn فقط هدرهای
  `X-Forwarded-*` رسیده از این IP و شبکه داخلی اختصاصی `APP_PROXY_SUBNET` را معتبر می‌داند.

پورت‌های production به‌صورت پیش‌فرض چنین‌اند:

| مقصد | پورت VPS | کاربرد |
| --- | ---: | --- |
| `client` | 3000 | پنل مشتری و proxy داخلی مسیر `/v1/` به API |
| `admin` | 3001 | پنل کارکنان و proxy داخلی مسیر `/v1/` به API |
| `api` | 8000 | API عمومی برای agentها و یکپارچه‌سازی‌ها |
| `minio` | 9000 | لینک‌های کوتاه‌عمر فایل صوتی |
| `grafana` | 3002 | داشبورد عملیاتی |

PostgreSQL، Redis، Prometheus، Loki، workerها، llama-serverها، node-exporter و کنسول مدیریتی
MinIO روی پورت 9001 هیچ port mapping عمومی ندارند.

نکته امنیتی: API و ورکرها با نقش `cbi_app` (بدون superuser) به Postgres وصل می‌شوند تا سیاست‌های RLS
واقعاً اعمال شود؛ این نقش در اولین راه‌اندازی از `deploy/postgres/init/10-app-role.sh` با
`APP_DB_PASSWORD` ساخته می‌شود و فقط سرویس `migrate` با نقش مالک (`cbi`) اجرا می‌شود. اگر Postgres
از قبل راه‌اندازی شده بود، این اسکریپت را یک بار دستی اجرا کنید:

```bash
docker compose exec -e APP_DB_PASSWORD="$APP_DB_PASSWORD" postgres \
  sh /docker-entrypoint-initdb.d/10-app-role.sh
```

`METRICS_TOKEN` نیز `/metrics` را می‌بندد و Prometheus با همان توکن از شبکه داخلی scrape می‌کند.

## تنظیم Nginx Proxy Manager

رکوردهای DNS مربوط به `API_DOMAIN`، `APP_DOMAIN`، `ADMIN_DOMAIN`، `AUDIO_DOMAIN` و
`GRAFANA_DOMAIN` باید به IP عمومی سرور Nginx Proxy Manager اشاره کنند، نه IP این VPS.

در NPM پنج Proxy Host بسازید. Scheme همه مقصدها `http` و Forward Hostname همان
`PUBLISH_ADDRESS` است:

| Domain | Forward port | SSL |
| --- | ---: | --- |
| `API_DOMAIN` | 8000 | Force SSL + HTTP/2 |
| `APP_DOMAIN` | 3000 | Force SSL + HTTP/2 |
| `ADMIN_DOMAIN` | 3001 | Force SSL + HTTP/2 |
| `AUDIO_DOMAIN` | 9000 | Force SSL + HTTP/2 |
| `GRAFANA_DOMAIN` | 3002 | Force SSL + HTTP/2 + WebSocket Support |

نشانی MCP برابر `https://<APP_DOMAIN>/mcp` یا `https://<ADMIN_DOMAIN>/mcp` است؛ وب‌سرور
پنل آن را به کانتینر MCP هدایت می‌کند و نیازی به Custom Location یا تنظیم Advanced در NPM
برای این مسیر نیست. مقدار `MCP_INTERNAL_TOKEN` در `deploy/.env` به هر دو کانتینر API و MCP
داده می‌شود؛ `MCP_PASSWORD_HASH` نیز برای احراز هویت اتصال MCP لازم است. پس از تغییر `.env`
هر دو کانتینر را با Compose بازسازی کنید تا تنظیمات جدید دریافت شوند. رمزها را در لاگ یا چت ننویسید.
اگر از دامنه جداگانه استفاده می‌کنید، Proxy Host آن را به پورت پنل مشتری یا ادمین هدایت کنید.

### عیب‌یابی MCP

- اگر ابزارهای لاگ با خطای `401` و پیام `missing bearer token` روبه‌رو می‌شوند، نسخهٔ API
  را بررسی کنید. نسخه‌های قدیمی برای مسیرهای داخلی لاگ پس از تأیید توکن داخلی، توکن ورود
  ادمین را هم درخواست می‌کردند. تصویر اصلاح‌شدهٔ API را مستقر کنید و از کلاینت MCP ابتدا
  `logs_meta` و سپس `recent_errors` و `diagnostics` را اجرا کنید.
- اگر پاسخ `unauthorized` به `MCP_INTERNAL_TOKEN` اشاره می‌کند، مطمئن شوید هر دو سرویس
  `api` و `mcp` مقدار یکسانی از `deploy/.env` می‌خوانند و پس از تغییر فایل کانتینرها را بازسازی کنید.
- خطای `mcp_unavailable`: وضعیت کانتینر `mcp` و شبکه Compose را بررسی کنید.
- خطای احراز هویت اتصال MCP: رمز ارسالی کلاینت را با `MCP_PASSWORD_HASH` تطبیق دهید.
  برای تأیید، ابزار `logs_meta` را از کلاینت MCP اجرا کنید.

برای میزبان‌های API و پنل مشتری، بخش Advanced را با این مقادیر تنظیم کنید تا آپلود WAV بزرگ
در NPM متوقف یا buffer نشود. مقدار `MAX_UPLOAD_BYTES` در `.env` نیز باید با این سقف هماهنگ باشد:

```nginx
client_max_body_size 512m;
proxy_request_buffering off;
proxy_read_timeout 3600s;
proxy_send_timeout 3600s;
```

برای `AUDIO_DOMAIN` در بخش Advanced، Host عمومی را حفظ و buffering را غیرفعال کنید تا امضای
لینک MinIO و دانلود فایل بدون تغییر باقی بماند:

```nginx
proxy_http_version 1.1;
proxy_set_header Host $http_host;
proxy_buffering off;
proxy_request_buffering off;
```

گواهی TLS در NPM صادر می‌شود. گزینه‌های `Block Common Exploits` و `Force SSL` را فعال کنید؛
برای `AUDIO_DOMAIN` هیچ access-list مبتنی بر login نگذارید، چون دسترسی فایل با امضای کوتاه‌عمر
MinIO کنترل می‌شود.

## محدودسازی شبکه

در فایروال ارائه‌دهنده VPS یا security group، پورت‌های `3000`، `3001`، `3002`، `8000` و
`9000/TCP` را فقط برای `NPM_PROXY_IP` مجاز کنید. SSH را پیش از تغییر قواعد جداگانه مجاز نگه دارید.
صرفاً تنظیم UFW همیشه برای پورت‌های publish‌شده Docker کافی نیست؛ اگر فایروال بالادستی ندارید،
قواعد معادل را در زنجیره `DOCKER-USER` اعمال و ماندگار کنید. قبل و بعد از اعمال قواعد، اتصال SSH
جداگانه و دسترسی NPM را آزمایش کنید.

سپس اولین مشتری و کاربر کارکنان را بسازید. با `SEED_*` در `.env` سرویس
`seed` هنگام `docker compose up` خودش حساب‌های نبوده را می‌سازد.

برای اجرای دستی:

```bash
docker compose run --rm seed
```

برای اجبار به ست‌کردن مجدد رمزها یک‌بار `SEED_RESET_PASSWORDS=true` بگذارید، compose را
بالا بیاورید، بعد دوباره `false` کنید.

پنل کارکنان: `https://admin.<domain>` با `/v1/admin/auth/login`  
پنل مشتری: `https://app.<domain>` با `/v1/auth/login`

توجه: `SEED_API_KEY` فقط با همان `API_KEY_PEPPER` کار می‌کند که موقع seed استفاده شده؛
pepper را عوض نکنید.

## سرویس‌ها

| سرویس | نقش | پورت داخلی |
| --- | --- | --- |
| client / admin | سرو استاتیک پنل‌ها و proxy مسیر `/v1/` | 80 ← پورت‌های 3000/3001 VPS |
| api | FastAPI | 8000 |
| migrate | اجرای Alembic و خروج | — |
| worker-asr / worker-emotion / worker-llm / worker-notify / worker-dispatch | ورکرهای ARQ و تحویل پایدار صف | — |
| llm1 / llm2 | llama-server روی مدل Dorna (پروفایل `local-llm`) | 8081 |
| postgres / redis / minio | داده، صف، آبجکت استوریج | 5432 / 6379 / 9000؛ فقط MinIO روی VPS publish است |
| prometheus / grafana / loki / promtail / node-exporter | مشاهده‌پذیری | فقط Grafana روی پورت 3002 VPS publish است |

## کنسول لاگ (`/logs`)

صفحهٔ «کنسول لاگ» در پنل ادمین فقط برای `super_admin` است و خطوط واقعی
`stdout`/`stderr` کانتینرها را نشان می‌دهد، نه یک نمای ساختگی:

- منبع «کانتینرهای صداسنج» از Loki خوانده می‌شود. promtail همان خطوطی را که Docker در
  `json-file` نگه می‌دارد به `http://loki:3100` می‌فرستد؛ API فقط از شبکهٔ داخلی Compose
  پرس‌وجو می‌کند و `docker.sock` را mount نمی‌کند. `LOKI_URL` پیش‌فرض
  `http://loki:3100` است.
- منبع «سرویس هوش مصنوعی (ریموت)» از بافر درون‌حافظه‌ای همان سرویس در
  `/api/logs` خوانده می‌شود و از همان آدرس پایه و کلید مدیریتی تنظیمات مدل‌ها استفاده می‌کند.
  اگر سرویس هوش مصنوعی روی همان Docker host باشد، با تنظیم
  `LOGS_AISERVICE_CONTAINER_REGEX` منبع `aiservice_loki` هم در دسترس است.
- دکمهٔ «تحلیل گلوگاه» شمارش صف‌ها، تماس‌ها، جلسه‌ها، اسناد خروجی و outbox را با خطاهای لاگ
  ترکیب می‌کند و گزارش Markdown کپی‌شدنی می‌دهد.
- خروجی لاگ به‌صورت پایانهٔ واقعی نمایش داده می‌شود (زمان محلی با میلی‌ثانیه، رنگ سطح،
  فیلدها و استثناها زیر همان خط). دکمهٔ «خروجی کامل» همان بازه و فیلترها را از سرور می‌گیرد و
  یک فایل `.txt` با سربرگ زمان ساخت، بازه، منبع و تعداد خطوط ذخیره می‌کند.
- درخواست‌های خود کنسول (`/v1/admin/logs`، `/api/logs` و `/admin/logs`) در لاگ ثبت نمی‌شوند؛
  هم در لایهٔ access logger و هم هنگام نرمال‌سازی خطوط ذخیره‌شده حذف می‌شوند.

محدودیت‌های حافظه: مرورگر حداکثر ۳۰۰۰ خط را نگه می‌دارد و فقط ۸۰۰ خط آخر را رندر می‌کند؛
`LOGS_MAX_LINES` سقف هر پاسخ و سقف خروجی کامل، و `LOGS_MAX_WINDOW_HOURS` سقف بازهٔ پرس‌وجو
است. پاک‌کردن در صفحه فقط بافر مرورگر را خالی می‌کند و به فایل‌های لاگ کانتینر دست نمی‌زند.

## حذف نویز و بهبود کیفیت صوت

این مرحله در `worker-asr` و پیش از ارسال صوت به مدل ASR اجرا می‌شود. برای صوت استریو، کانال
مشتری و کارشناس جداگانه پردازش می‌شوند و سپس هر WAV نهایی با مشخصات mono، 16 kHz و PCM16 از
طریق مسیر انتخاب‌شده در پنل به AISERVICE ارسال می‌شود. WAV همیشه با gzip قطعی،
`audio_encoding=gzip`، نوع `application/gzip` و اندازۀ اصلی صوت ارسال می‌شود. هیچ فیلد اختصاصی
یا مستندنشدۀ denoiser به سرویس فرستاده نمی‌شود.

تنظیم اصلی از صفحه «تنظیمات مدل‌ها» در پنل کارکنان انجام می‌شود و در `platform_settings` ذخیره
می‌گردد. مقادیر `.env` فقط fallback اولیه هستند:

```dotenv
AUDIO_PREPROCESSING_ENABLED=false
AUDIO_DENOISER_MODEL=speech-afftdn-balanced
AUDIO_ENHANCEMENT_MODEL=speech-clarity-balanced
```

پروفایل‌های `balanced` برای شروع پیشنهاد می‌شوند. حالت `strong` را فقط پس از مقایسه روی چند
نمونۀ واقعی پرنویز فعال کنید، چون پردازش شدید می‌تواند بخش‌هایی از گفتار ضعیف را نیز کاهش دهد.
نسخۀ اعمال‌شده همراه با `asr_version` متن ذخیره می‌شود تا نتیجۀ هر تماس قابل ردیابی باشد.

## تحلیل لحن روی CPU

`worker-emotion` پس از ASR و پیش از تحلیل متن اجرا می‌شود. کانال مشتری و اپراتور را مستقل، بر
اساس زمان‌بندی utteranceها، به پنجره‌های محدود تقسیم می‌کند و emotion2vec+ base را فقط روی CPU
اجرا می‌کند. شناسه و revision مدل همراه پروفایل صوت ذخیره می‌شود. مدل در نخستین اجرای واقعی در
`models/emotion-cache` ریشه پروژه دریافت می‌شود. این مسیر در Git نادیده گرفته شده و در
استقرارهای بعدی مستقیماً استفاده می‌شود. در اولین استقرار پس از این تغییر، cache موجود در
volume قدیمی به‌صورت خودکار به مسیر جدید منتقل می‌شود.

```dotenv
VOICE_SENTIMENT_ENABLED=true
VOICE_SENTIMENT_MODEL=iic/emotion2vec_plus_base
VOICE_SENTIMENT_MODEL_REVISION=b318240bfe67db81a8c572ecb37ce9c3759b81c9
VOICE_SENTIMENT_HUB=hf
VOICE_SENTIMENT_CPU_THREADS=2
VOICE_SENTIMENT_WINDOW_SECONDS=8
VOICE_SENTIMENT_MIN_SECONDS=1
VOICE_SENTIMENT_MAX_WINDOWS=720
VOICE_SENTIMENT_TIMEOUT_SECONDS=900
MAX_CONCURRENT_EMOTION_JOBS=1
TORCH_INDEX_URLS="https://mirror.sjtu.edu.cn/pytorch-wheels/cpu/ https://download.pytorch.org/whl/cpu"
```

wheel سبک `+cpu` پایتورچ فقط روی index رسمی PyTorch و آینه‌های آن هست و هیچ mirror عمومی
PyPI آن را ندارد. `TORCH_INDEX_URLS` فهرستی مرتب است و build اولین آینه‌ای را که wheel را
بدهد انتخاب می‌کند؛ اگر هیچ‌کدام پاسخ ندهند، ساخت با `SS-DEP-0001` متوقف می‌شود.

revision پیش‌فرض به نسخۀ اصلاح‌شدۀ رسمی مدل pin شده است. تغییر مدل یا revision ابتدا باید روی
نمونه‌های تماس فارسی ارزیابی شود. مجوز وزن‌های FunASR الزام انتساب منبع و حفظ نام مدل را دارد؛
پیش از انتشار تجاری متن جاری `MODEL_LICENSE` نیز بازبینی شود. اگر مدل پس از سه تلاش در دسترس
نباشد، job با وضعیت نهایی ثبت می‌شود ولی تماس به‌صورت degraded وارد تحلیل متن می‌شود.

## قرارداد پردازش AISERVICE و اتصال مستقیم 9Router

- اتصال AISERVICE و اتصال مستقیم 9Router مستقل هستند. مسیر ASR، تحلیل، دستیار،
  تصمیم‌گیری و embedding در تب مدل‌ها و مسیر تصحیح متن در تب تصحیح انتخاب می‌شود.
  انتخاب 9Router مستقیم به کلید AISERVICE نیاز ندارد.
- آدرس پایه را به صورت `https://domain` یا `http://ip:port` وارد کنید؛ مسیرهای `/v1/...`
  را برنامه اضافه می‌کند. در Docker، `127.0.0.1` به همان کانتینر اشاره می‌کند؛ آدرس 9Router
  باید از API و workerها قابل دسترسی باشد.
- پیش از ذخیرهٔ کلید مستقیم، `PLATFORM_SECRETS_KEY` را یک‌بار با فرمان زیر بسازید و
  مقدار یکسان و پایدار آن را در محیط API و workerها قرار دهید. Compose این مقدار را از
  فایل محیط دریافت می‌کند؛ پس از تنظیم، سرویس‌های مربوط را بازسازی کنید. این کلید باید
  همراه پشتیبان تنظیمات نگهداری شود و نباید در هر راه‌اندازی دوباره تولید شود.

  ```sh
  python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
  ```

- آدرس، API key، timeout، مدل و پرامپت هر قابلیت از تنظیمات ادمین مدیریت می‌شوند.
  آزمایش اتصال و دریافت مدل‌ها با مقادیر واردشده پیش از ذخیره امکان‌پذیر است؛ این عملیات
  تنظیمات را تغییر نمی‌دهد. خالی‌گذاشتن API key کلید ذخیره‌شده را حفظ می‌کند.
- اتصال مستقیم از `/v1/audio/transcriptions`، `/v1/chat/completions` و `/v1/embeddings`
  استفاده می‌کند. تصمیم‌گیری و تصحیح متن، پاسخ ساختاریافتهٔ Chat را اعتبارسنجی می‌کنند.
  شکست مسیر مستقیم باعث انتقال خودکار درخواست به AISERVICE نمی‌شود.
- تصحیح خودکار طبق تنظیمات تصحیح متن اجرا می‌شود و نسخه‌ها و timestampهای متن حفظ
  می‌شوند. قرارداد صف پایدار و endpointهای زیر مربوط به مسیر AISERVICE است.
- endpoint مستند `POST /v1/text/process` فقط عملیات `correction` و `minutes` را می‌پذیرد؛
  استخراج JSON اختصاصی تحلیل تماس از آن قابل درخواست نیست.
- استخراج اختصاصی با `POST /v1/chat/tasks` ثبت می‌شود، وضعیت از
  `GET /v1/tasks/{task_id}` و خروجی نهایی از `GET /v1/tasks/{task_id}/result` دریافت می‌شود.
  درخواست استریم نیست؛ شناسه تکرارپذیر مبتنی بر اجرای تحلیل و محتوای درخواست از ثبت تکراری
  همان کار در تلاش‌های مجدد جلوگیری می‌کند. مهلت polling از حداقل
  `VOICESANJ_POLL_TIMEOUT_SECONDS` و `ANALYSIS_TIMEOUT_SECONDS - 30` به دست می‌آید.
- تحویل بین مراحل از جدول پایدار `job_outbox` انجام می‌شود. PostgreSQL منبع حقیقت است و
  قطع موقت Redis باعث گم‌شدن کار نمی‌شود. درخواست‌های VoiceSanj پس از ثبت، با jobهای کوتاه
  و زمان‌بندی‌شده پیگیری می‌شوند تا worker هنگام انتظار provider اشغال نماند.

## اتصال مستقیم Bifrost (مسیر دوم)

Bifrost (ایمیج `maximhq/bifrost`، پورت پیش‌فرض `8080`) یک گیت‌وی OpenAI-compatible است و در کنار
9Router به‌عنوان مسیر مستقیم دوم پشتیبانی می‌شود. تنظیمات آن در همان تب «مدل‌ها» ذخیره می‌شود
(آدرس پایه، کلید مجازی، مهلت اتصال/خواندن، مدل هر قابلیت) و کلید با `PLATFORM_SECRETS_KEY`
رمز می‌شود؛ جدول جداگانه‌ای برای اتصال‌ها ساخته نمی‌شود.

- آدرس پایه فقط شامل scheme و host (و پورت اختیاری) است؛ مسیرهای `/v1/...` را برنامه اضافه
  می‌کند. برای Bifrost داخل Docker از نام سرویس یا IP میزبان استفاده کنید، نه `127.0.0.1`
  کانتینر API.
- آزمون اتصال از `GET /health` استفاده می‌کند؛ Bifrost برخلاف 9Router مسیر `/api/health` و
  شماره نسخه ندارد، بنابراین بررسی نسخهٔ حداقل روی آن اعمال نمی‌شود. پاسخ واقعی نسخهٔ ۲.۷:
  `{"status":"ok","components":{"db_pings":"ok"}}` و `GET /api/version` مقدار `"v2.7.0"` را
  برمی‌گرداند؛ پلتفرم به هیچ‌کدام از این دو وابسته نیست و فقط `status` را می‌خواند.
- پیش از هر درخواست، شناسهٔ مدل بررسی می‌شود؛ Bifrost مدل بدون پیشوند را با خطای
  «could not auto resolve a provider» رد می‌کند و پلتفرم آن را با پیام فارسی `bifrost_model_format`
  زودتر و شفاف‌تر گزارش می‌کند.
- کاتالوگ با پیکربندی خالی، `{"data":[]}` برمی‌گرداند (خطا نمی‌دهد)؛ مسیرهای `/v1/models/stt` و
  `/v1/models/embedding` وجود ندارند و نباید صدا زده شوند.
- شناسهٔ مدل باید `provider/model` باشد (`openai/gpt-4o-mini`، `openai/whisper-1`). شناسهٔ
  بدون پیشوند با کد `bifrost_model_format` رد می‌شود.
- کاتالوگ مدل از `GET /v1/models` خوانده و بر اساس قابلیت فیلتر می‌شود (`/models/chat`,
  `/models/stt`, `/models/embedding` در Bifrost وجود ندارند).
- Bifrost کلید پروایدرها را از خودش ندارد؛ برای هر پروایدر باید در Bifrost کلید تعریف شود.
  پس این مسیر جانشین دسترسی اشتراکی 9Router نیست و فقط یک مسیر اضافی است.
- زنجیرهٔ پشتیبان: برای هر قابلیت (تبدیل صوت، تحلیل، دستیار، تصحیح، مربی، صورت‌جلسه، تصمیم)
  می‌توانید در بخش «زنجیرهٔ اجرا و مسیرهای پشتیبان» تا سه ردیف تعریف کنید؛ ردیف اول اصلی و بقیه
  پشتیبان به ترتیب. شکست مسیر اصلی (شبکه، مهلت، محدودیت نرخ، کلید نامعتبر، نبود مدل، پاسخ نامعتبر)
  ردیف بعدی را اجرا می‌کند، اما خطای درخواست نامعتبر (400/422) و پاسخ ناقص زنجیره را متوقف می‌کند و
  مهلت کل بین ردیف‌ها تقسیم می‌شود. Embedding زنجیره ندارد، چون بردارهای دو مدل قابل مقایسه نیستند.
  هر شکست در `jobs.ai_attempts` ثبت می‌شود و شکست همهٔ ردیف‌ها کد `llm_chain_exhausted` می‌دهد.
- دکمهٔ «بررسی مسیرها» وضعیت همهٔ ردیف‌های هر قابلیت را جداگانه گزارش می‌کند؛ پیش از قطعی، ردیف
  پشتیبان مرده را همین‌جا پیدا کنید.

## پس از استقرار

1. `curl -fsS https://api.<domain>/healthz` و `/readyz`
2. ورود به `https://admin.<domain>` و ساخت مشتری
3. نصب `cbi-agent` روی سرور Asterisk (<../apps/agent/README.md>)
4. فعال‌سازی پشتیبان‌گیری شبانه (ابتدا رمز بسته‌ی اسرار را بسازید و یک کپی از آن را جدا از سرور نگه دارید: `umask 077; openssl rand -base64 32 > /root/.cbi-backup-passphrase`؛ جزئیات و تمرین بازیابی در [runbook](runbook.md)):
   ```
   0 2 * * * BACKUP_DIR=/srv/backup BACKUP_PASSPHRASE_FILE=/root/.cbi-backup-passphrase BACKUP_OFFSITE_TARGET=backup@other-host:/srv/cbi /srv/cbi/sedasanj/scripts/backup.sh >> /var/log/cbi-backup.log 2>&1
   ```
5. تعریف داشبورد Grafana (`pipeline.json` به‌صورت خودکار provision می‌شود) و بررسی هشدارها.

اگر این استقرار قبلاً با reverse proxy داخلی اجرا شده است، `--remove-orphans` کانتینر قدیمی را
حذف می‌کند. پس از اطمینان از کارکرد NPM، volumeهای گواهی قدیمی را با بررسی نام دقیق در
`docker volume ls` حذف کنید؛ این volumeها دیگر توسط Compose تعریف یا استفاده نمی‌شوند.
