# دستور کار سشن مستقل — حذف پچ core از مسیر ضبط تماس (فاز ۵)

> این آیتم از پلن جاری (فازهای ۰–۴) حذف شد و در یک سشن جداگانه اجرا می‌شود.
> متن زیر را به‌عنوان پرامپت آغازین همان سشن استفاده کنید.

---

## نقش

تو مالک فاز ۵ هستی: مسیر ضبط تماس را طوری بازطراحی کن که دیگر برای کار کردن به پچ‌کردن ماژول امضاشدهٔ `callrecording` نیاز نباشد، بدون اینکه ضبط دوطرفه/استریو، نام‌گذاری فایل‌ها یا آپلود به سرور از دست برود.

## زمینهٔ تأییدشده (۲۹ نوامبر ۲۰۲۶)

- `freepbx-module/patch-callrecording.php` دو الگوی MixMonitor را در `/var/www/html/admin/modules/callrecording/functions.inc.php` جایگزین می‌کند و `EVAL()` را دور `${MONITOR_REC_OPTION}` و `${MIXMON_POST}` اضافه می‌کند؛ برای هر الگو هش «قبل» و «بعد» ثابت دارد و بکاپ checksum-verified را در `/var/lib/asterisk-recording-uploader` نگه می‌دارد (`core-patch.json`، `callrecording.functions.inc.php.backup`).
- اکشن‌های اسکریپت: `status` / `apply` / `verify` / `restore`. `install.sh` در حدود L175 `verify`، در L203 `restore` و در L393 `apply` را صدا می‌زند.
- بلوک مدیریت‌شده در `/etc/asterisk/globals_custom.conf` از `freepbx-module/dialplan/globals-custom-mixmon.conf` می‌آید: `MONITOR_REC_OPTION` و `MIXMON_POST` را تعریف می‌کند؛ `MIXMON_POST` یک `bash -c` است که `bin/mix-stereo.php` را با ۸ آرگومان (همه با `FILTER()` محدودشده) اجرا می‌کند.
- `module-engine/src/CorePatch.php` هنگام start سرویس و در هر چرخهٔ diagnostics، هم پچ و هم بلوک globals را چک می‌کند و در صورت drift کد `SS-HOOK-1005` را گزارش می‌دهد.
- نتیجهٔ فعلی: FreePBX فایل ماژول امضاشده را `TAMPERED` می‌بیند؛ این ریسک اصلی فاز ۵ است.
- `freepbx-module/module.xml` وابستگی `<module>callrecording ge 15.0</module>` دارد.
- تست‌های مرتبط: `freepbx-module/tests/PatchCallrecordingTest.php`، `CorePatchTest.php` و fixtureهای `callrecording-15/16/17.functions.inc.php`.

## گزینه‌هایی که باید ارزیابی شوند (حداقل)

1. **فقط dialplan**: بدون پچ، با قلاب‌هایی که خود ماژول مالکشان است (`extensions_custom.conf`، `[macro-dialout-trunk-predial-hook]`، `globals_custom.conf`) آیا می‌شود MixMonitor را با گزینه‌های درست و `MIXMON_POST` اجرا کرد؟ ⚠ باید روی lab اثبات شود که `callrecording` رشته را چگونه می‌سازد و آیا متغیرها پیش از رسیدن به MixMonitor باز می‌شوند.
2. **sidecar روی AMI/ARI**: یک daemon (PHP یا Python) به AMI وصل شود، رویدادهای تماس را ببیند و خودش `MixMonitor` را روی کانال اجرا کند؛ در این حالت `callrecording` می‌تواند خاموش بماند. مزیت: صفر پچ. ریسک: پروسهٔ اضافه، هم‌زمانی، مجوزها و تفاوت رفتار نسخه‌های Asterisk (⚠).
3. **AGI در ابتدای تماس**: اجرای AGI و صدا زدن MixMonitor؛ نیازمند تغییر dialplan مسیر تماس‌ها و پوشش همهٔ سناریوها (ورودی، خروجی، داخلی، صف، ترنسفر) ⚠.
4. **ضبط بومی استریو در یک فایل**: بررسی اینکه آیا می‌توان بدون `mix-stereo.php` و فقط با گزینه‌های MixMonitor خروجی استریو گرفت. ⚠ این ادعا باید با مستند رسمی Asterisk تأیید شود؛ فعلاً فرض نکن.

## معیار انتخاب

- صفر تغییر در فایل‌های امضاشده.
- پوشش کامل انواع تماس فعلی (in / out / internal / queue / transfer).
- هزینهٔ عملیاتی (پروسهٔ جدید، مجوز، پایش، مصرف CPU).
- مهاجرت بدون شکستن نصب‌های موجودی که همین حالا پچ دارند.
- قابلیت بازگشت تمیز.

## الزامات پیاده‌سازی

- پیش از هر تغییر، سورس/مستند رسمی FreePBX و Asterisk را بخوان؛ هر ادعای تأییدنشده را `⚠ needs lab confirmation` علامت بزن و به‌عنوان واقعیت بیان نکن.
- هیچ پچ جدیدی روی ماژول امضاشده نزن. هدف حذف پچ است، نه جابه‌جایی آن. تا پایان مهاجرت، مسیر `restore` فعلی باید سالم بماند.
- هر مقدار ورودی که در dialplan به پوسته می‌رسد با `FILTER()` یا کوتیشن امن محدود شود؛ command injection ممنوع.
- PHP موتور 7.4؛ لایهٔ وب عملاً 7.4+ است (`Recuploader` زیر آن throw می‌کند)، پس نحو 5.6 لازم نیست.
- فایل‌های state/config به‌صورت اتمیک نوشته شوند.
- هر تغییر رفتاری = تست + کد خطا در `ErrorCatalog` + مقالهٔ راهنما + ورودی changelog در `CHANGELOG.md` ریشه (حوزهٔ ماژول).
- کامیت‌های کوچک با پیام conventional انگلیسی؛ فایل‌های dirty دیگران را stage نکن.

## خروجی‌های مورد انتظار

1. ADR کوتاه در `docs/plans/phase5-decision.md`: گزینه‌ها، معیار، انتخاب، ریسک‌ها و کارهای lab.
2. پیاده‌سازی گزینهٔ انتخاب‌شده + مسیر مهاجرت برای نصب‌های پچ‌شده (در upgrade یک‌بار `restore` و سپس حذف پچ).
3. تست‌ها: unit tests پی‌اچ‌پی، تست fixture برای dialplan، و سناریوهای end-to-end روی lab (تماس ورودی/خروجی، ضبط دوطرفه، آپلود، بررسی drift).
4. پس از تأیید lab: حذف `patch-callrecording.php` و بخش پچ از `CorePatch.php`؛ watchdog فقط اگر بلوک globals باقی می‌ماند.
5. به‌روزرسانی changelog، مقالهٔ راهنما و کدهای خطا.

## نقشهٔ فایل‌ها

- `freepbx-module/patch-callrecording.php` — پچر و rollback فعلی.
- `freepbx-module/dialplan/globals-custom-mixmon.conf` — بلوک مدیریت‌شدهٔ globals.
- `module-engine/src/CorePatch.php` — watchdog پچ/globals.
- `module-engine/bin/mix-stereo.php` — پردازش پس از ضبط.
- `module-engine/src/IssabelRecording.php` — مسیر ضبط Issabel.
- `issabel-module/lib/Dialplan.php` — قلاب‌های dialplan ایزابل.
- `freepbx-module/module.xml`, `install.sh`, `uninstall.sh`, `README.md`, `RIGHTS.md`.
- `freepbx-module/tests/` — تست‌ها و fixtureها.

## اجرا و تست

```bash
# تست ماژول FreePBX (روی این مک باید mount root در HOME باشد)
SEDA_SANJ_MOUNT_ROOT="$HOME" sh scripts/test-freepbx-module.sh 7.4
SEDA_SANJ_MOUNT_ROOT="$HOME" sh scripts/test-freepbx-module.sh 8.2

# تست ماژول Issabel
SEDA_SANJ_MOUNT_ROOT="$HOME" sh scripts/test-issabel-module.sh
```

اسکیل‌های مرتبط که باید بخوانی: `skills/freepbx-core-integrity`، `skills/asterisk-recording-pipeline`، `skills/freepbx-module-lifecycle`، `skills/freepbx-php-compat`، `skills/sedasanj-error-codes`، `skills/sedasanj-help-center`، `skills/sedasanj-changelog-commits`.

## خارج از محدوده

- تغییرات بک‌اند SedaSanj، رمزنگاری secretها، متریک‌ها و CI (فازهای ۳/۴).
- حذف رمز zip از argv هفت‌زیپ؛ آن یک آیتم مستقل در فاز جداسازی موتور است.
- تغییر سیاست پشتیبانی FreePBX 15 / Issabel.

## تعریف Done

- نصب تازه روی FreePBX 16 و 17 (و 15 به‌صورت best-effort) و Issabel: ضبط استریو و آپلود موفق، بدون هشدار `TAMPERED` در `fwconsole ma list`/`refresh`.
- ارتقا از نسخهٔ پچ‌شده: پچ تمیز برگردد و ضبط بدون وقفه ادامه پیدا کند.
- دیگر پچی برای drift وجود نداشته باشد؛ watchdog یا حذف شود یا فقط globals را بپاید.
- تست‌های ماژول روی PHP 7.4/8.2 و Issabel روی 5.6/7.4/8.2 سبز باشند و CI سبز بماند.
