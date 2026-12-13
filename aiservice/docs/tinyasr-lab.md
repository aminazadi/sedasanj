# آزمون آفلاین TinyASR فارسی

این runner فقط برای آزمایش داخلی Linux است. موتور یا مدل تولید را تغییر نمی‌دهد. وزن‌ها و فایل صوتی را وارد Git یا تصویر منتشرشده نکنید. انتشار موتور و مدل `en-fa` به بررسی تعهدات `GPL-3.0-or-later` نیاز دارد؛ مجوز Silero در upstream برابر `MIT` است.

## ورودی

[Manifest آزمایش](../docker/tinyasr-smoke/manifest.json) منبع، نسخه، قالب، اندازه و SHA-256 آرشیو و وزن‌ها را ثبت می‌کند. در پوشه‌ای تازه، فقط `engine.tar`، `en-fa.tzf.gz` و `silero_vad.onnx.gz` را بگذارید. وزن‌ها را از نشانی ثابت manifest تهیه کنید؛ runtime هیچ فایل مدل دانلود نمی‌کند. این نشانی‌ها برای آماده‌سازی آزمایش‌اند، نه برای دانلود مدل در اپ.

برای ساخت قطعی `engine.tar`، فایل‌های `Cargo.toml`، `LICENSE` و همهٔ فایل‌های `src/` را از commit `5144cc9dc6251fc6f451d59f3431e1664ab07fc3` در یک پوشهٔ تازه بگیرید؛ هر فایل را با شناسهٔ blob ثبت‌شده در Git tree همان commit تطبیق دهید. اسکریپت زیر را خارج از پوشهٔ ورودی اجرا کنید. `TINYASR_SOURCE` پوشهٔ سورس تأییدشده و `TINYASR_ARTIFACTS_DIR` پوشهٔ سه ورودی آزمایش است.

```bash
python3 -I - "$TINYASR_SOURCE" "$TINYASR_ARTIFACTS_DIR/engine.tar" <<'PY'
import sys
import tarfile
from pathlib import Path

source = Path(sys.argv[1])
files = [source / "Cargo.toml", source / "LICENSE"]
files.extend(path for path in (source / "src").rglob("*") if path.is_file())
with tarfile.open(sys.argv[2], "x", format=tarfile.USTAR_FORMAT) as archive:
    for path in sorted(files):
        member = tarfile.TarInfo("tinyasr/" + path.relative_to(source).as_posix())
        member.mode = 0o644
        member.size = path.stat().st_size
        with path.open("rb") as stream:
            archive.addfile(member, stream)
PY
```

`TINYASR_FIXTURE` باید مسیر مطلق WAV مجاز و غیرخصوصی باشد: تک‌کاناله، `PCM16`، نرخ `16000 Hz` و حداکثر `60` ثانیه. برای تست اولیه می‌توان از راهنمای صوتی عمومی همین مخزن با یک ثانیه سکوت ابتدایی استفاده کرد. این نمونه مرجع کیفیت یا هم‌ترازی کلمات نیست.

```bash
ffmpeg -n -i sedasanj/web/client/public/quick-demo-instructions.mp3 -af adelay=1000 -ac 1 -ar 16000 -c:a pcm_s16le "$TINYASR_FIXTURE"
```

## اجرا و تفسیر

ابتدا ساخت را جدا انجام دهید؛ دریافت image پایه و wheel به شبکه نیاز دارد. به Compose مسیرهای مطلق را از طریق متغیرهای محیطی بدهید. هنگام اجرا، شبکهٔ container قطع است، فایل‌سیستم و مدل فقط‌خواندنی‌اند و GPU در اختیار runner نیست.

```bash
docker compose -f aiservice/compose.tinyasr-smoke.yml build
```

```bash
docker compose -f aiservice/compose.tinyasr-smoke.yml run --rm --no-deps --pull never tinyasr-smoke --threads 1
```

خروجی موفق، ABI، تعداد قطعه و کلمه، زمان بارگذاری و RTF را ثبت می‌کند؛ متن و صوت را چاپ نمی‌کند. موفقیت فقط وجود خروجی با حروف فارسی/عربی و اعتبار بازهٔ زمانی کلمات روی همین نمونه را نشان می‌دهد، نه دقت متن یا زمان‌بندی.

| خطا | اقدام |
| --- | --- |
| `tinyasr_checksum_mismatch` | بسته را از منبع ثابت manifest دوباره آماده کنید؛ هش را برای پذیرفتن فایل خراب تغییر ندهید. |
| `tinyasr_fixture_format` | فایل را به WAV با قالب بالا تبدیل کنید و طول را بررسی کنید. |
| `tinyasr_abi_mismatch` یا `tinyasr_invalid_word_timing` | نسخهٔ کتابخانه و وزن‌های ثبت‌شده در manifest را بررسی کنید. |
| `tinyasr_smoke_failed` | نمونهٔ فارسی و بازه‌های خروجی بومی را محلی بررسی کنید؛ زمان جایگزین نسازید. |
| کد خروج `124` یا `137` | توقف بر اثر سقف زمان یا `SIGKILL` را بررسی کنید؛ وضعیت OOM و محدودیت CPU را قبل از تغییر بودجه بررسی کنید. |

## نتیجهٔ آزمون

- **macOS ARM64:** سورس ثابت با Rust `1.97.1` و `--offline` ساخته شد. با Python `3.12.11` و اجرای بومی زیر `sandbox-exec` با `deny network*`، نمونهٔ عمومی `13.852` ثانیه‌ای روی یک ترد گذشت: ABI `7`، یک قطعه، `10` کلمه، بارگذاری `0.101 s`، پردازش `0.587 s` و `RTF=0.0424`. آزمون جداگانه تأیید کرد که sandbox هم bind و هم اتصال خروجی IPv4 را رد می‌کند.
- **Linux ARM64، آزمون مستقیم C ABI:** همان آرشیو سورس و وزن‌های تأییدشده با تصویر Rust محلی `sha256:e7e97f5b70b6b2ddad4aa07a235d2cf56863618ea254483aebf9e93fbac6f3bc` بدون کش مراحل ساخت کامپایل شدند. در کانتینر Debian با `--network none`، کاربر `10001`، فایل‌سیستم فقط‌خواندنی، سقف `512 MiB`، `2` CPU و `32` فرایند، نمونهٔ عمومی `13.852` ثانیه‌ای روی یک ترد با زبان صریح `fa` گذشت: ABI `7`، یک قطعه، `10` کلمه، بارگذاری `0.098 s`، پردازش `0.424 s` و `RTF=0.0306`. بازهٔ همهٔ کلمات غیرخالی داخل صوت بود. آزمون جداگانه فقط رابط `lo`، نبود دستگاه NVIDIA، صفر بودن قابلیت‌ها، فعال بودن `NoNewPrivs` و کد خروج `124` برای timeout را تأیید کرد.
- **Linux/Compose اصلی:** Docker Hub هنوز برای manifest هر دو تصویر پایهٔ ثابت `403 Forbidden` می‌دهد. آزمون بالا از C ABI مستقیم استفاده کرد، نه از تصویر Python این Compose؛ این مسیر و Linux x86-64 هنوز تأیید نشده‌اند.

تا اجرای موفق Compose اصلی و بررسی انسانی کیفیت متن و هم‌ترازی زمان کلمات روی نمونهٔ مرجع، این نتیجه مجوز جایگزینی شنوا در صداسنج یا جلسه‌نگار نیست.
