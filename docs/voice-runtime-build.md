# ساخت بستهٔ اختیاری صوت برای `recuploader 1.5.17`

وجود `debian-12-x86_64.tar.gz` و جمع کنترلی آن در انتشارهای `1.5.16` و `1.5.17` الزامی است؛ فعال‌سازی صوت روی مرکز تلفن اختیاری است. نسخه‌های دیگر بدون ورودی صوت مانند قبل ساخته می‌شوند. ساخت را روی مرکز تلفن انجام ندهید.

۱. برای هر مقصد، محیط لینوکسی موقت با همان توزیع، نسخه و معماری (`x86_64` یا `aarch64`) بسازید. کاربر غیرریشه، شبکهٔ قطع‌شده (فقط `lo`) و مسیر خروجی اختصاصی خارج مخزن، بدون فاصله و قابل اجرا لازم است. روی Debian 12 ابزارهای پایه شامل `build-essential bash binutils pkg-config libedit-dev libjansson-dev libxml2-dev libsqlite3-dev uuid-dev libssl-dev libsrtp2-dev libncurses-dev zlib1g-dev bzip2 python3` هستند. وابستگی‌های دقیق را با نسخهٔ منتخب تطبیق دهید.

۲. بایگانی رسمی پایدار [Asterisk 20](https://downloads.asterisk.org/pub/telephony/asterisk/releases/) را با امضای انتشار و کلید مورد اعتماد مستقل بررسی کنید. نسخه و نام دقیق `pjproject-*.tar.bz2` را از `third-party/pjproject` همان منبع تعیین کنید. اصالت آن را نیز جداگانه بررسی کنید. هر دو SHA-256 را از فهرست تأییدشدهٔ ساخت بگیرید، نه از فایل ناشناس کنار دانلود. اسکریپت امضا را بررسی نمی‌کند. ورودی‌ها را پیش از قطع شبکه آماده کنید؛ اگر حافظهٔ محلی ناقص بود، شبکه را فعال نکنید.

۳. در ریشهٔ مخزن، متغیرهای زیر را با مسیرهای مطلق و دو SHA-256 تأییدشده تنظیم کنید. فایل `voice-tunnel` باید مطابق `freepbx-module/assets/vendor-binaries.sha256` در `freepbx-module/engine/bin/voice-tunnel/` یا زیرشاخهٔ `voice-tunnel/` از پوشهٔ `SEDA_SANJ_VENDOR_BIN` باشد. هنگام ساخت صوت، این متغیر نمی‌تواند فایل ZIP باشد.

```sh
bash scripts/build-voice-runtime.sh "$ASTERISK_ARCHIVE" "$ASTERISK_SHA256" \
  "$PJPROJECT_ARCHIVE" "$PJPROJECT_SHA256" /build/out
```

۴. جفت فایل‌های هر مقصد را از سازندهٔ مورد اعتماد به پوشهٔ انتشار منتقل کنید. جمع کنترلی فقط خرابی انتقال را تشخیص می‌دهد؛ جای احراز منشأ یا امضای انتشار نیست. پس از تطبیق نسخه، یادداشت‌ها و باینری‌های ماژول، در محیط انتشار اجرا کنید:

```sh
SEDA_SANJ_VOICE_RUNTIME_DIR=/build/out sh scripts/build-freepbx-module-release.sh
```

در ZIP، مسیر `recuploader/assets/voice-runtime/` شامل `<ID>-<VERSION_ID>-<arch>.tar.gz` و فایل متناظر `.tar.gz.sha256` است. داخل بایگانی فقط فایل عادی و پوشه مجاز است؛ `sbin/asterisk`، `bin/voice-tunnel`، کتابخانه‌های خصوصی با نام `SONAME` در `lib/` و ماژول‌های الزامی `engine/voice-agent/modules.conf` در `lib/asterisk/modules/`. ساخت، `make install` اجرا نمی‌کند. هیچ تنظیمات، داده، کلید یا خروجی ساخت را وارد مخزن نکنید.

⚠ needs lab confirmation: گزینه‌های ساخت و چیدمان کتابخانه‌های نسخهٔ منتخب، دسترسی به کتابخانه‌های سیستمی مقصد (از جمله `libsrtp2`، `libjansson` و OpenSSL)، بارگذاری تمام ماژول‌ها و تماس دوطرفهٔ SRTP در آزمایشگاه همسان بررسی شوند. بسته ایستا نیست. پیش از انتشار، روی محیط آزمایشی تمیز زیر `/opt/sedasanj-voice` بدون `LD_LIBRARY_PATH` خروجی `sbin/asterisk -V` و `ldd` روی برنامه و ماژول‌ها را بررسی کنید. با `not found` یا وابستگی به کتابخانهٔ خصوصی مرکز تلفن منتشر نکنید. منابع متناظر، مجوزها و اطلاعات ساخت را طبق تعهدات بازتوزیع همراه انتشار در دسترس قرار دهید.
