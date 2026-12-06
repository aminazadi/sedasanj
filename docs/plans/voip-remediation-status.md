# وضعیت بررسی و اصلاح اتصال VoIP

تاریخ بررسی: `2026-12-06`. ستون «مسئول» تیم پیشنهادی برای پیگیری موارد باز را مشخص می‌کند.

| قابلیت | مسیر اجرا | شواهد |
|---|---|---|
| ضبط FreePBX | `MixMonitor`، `CorePatch` یا `DialplanHook`، سپس `mix-stereo.php` | آزمون PHP. مهاجرت و ضبط روی میزبان واقعی باز است. |
| ضبط Issabel | `SedaSanjDialplan` و `IssabelRecording` | fixture. نصب و بازیابی روی Issabel 4 و 5 باز است. |
| ادغام استریو و بارگذاری | `mix-stereo.php`، `Pipeline`، `Queue` | WAV و سرویس HTTP آزمایشی. استریوی صف روی PBX باز است. |
| طرفین تماس و داخلی‌ها | `CallPartyEvidence`، `AnsweredExtension`، `ExtensionSync` | آزمون PHP. سیاست مشترک داخلی و CDR با منطقهٔ زمانی دیگر باز است. |
| تماس بی‌پاسخ | `MissedCallPoller` و `CdrSource` | آزمون تنظیمات CDR. رفتار انتقال و تماس با چند پاسخ باز است. |
| پیام‌گیر | `VoicemailSweeper` و `VoicemailMessage` | آزمون مرز زمانی و گزارش. پوشه‌ها و قالب‌های دیگر باز هستند. |
| عامل Python | `sedasanj/apps/agent` | آزمایشی، خارج از ماتریس پشتیبانی تولید. |
| کنفرانس | `ConfBridge` | ضبط کنفرانس از مسیر `MIXMON_POST` نمی‌گذرد. |

## پیگیری اصلاحات

| مورد | تغییر یا کار باز | آزمون، کد و راهنما | مسئول |
|---|---|---|---|
| F-01 | ⚠ lab-required. اجرای L1–L4، سپس تغییر پیش‌فرض؛ حذف وصله پس از یک چرخهٔ انتشار | [تصمیم مهاجرت](phase5-decision.md) | تیم PBX |
| F-02 | context کامل برای جهت تماس. در `from-internal` پیشوند خروجی حفظ می‌شود و context صف به‌تنهایی جهت را تعیین نمی‌کند. ⚠ lab-required | `RecordingDirectionTest.php`، `HookPipelineTest.php`، `SS-HOOK-1003`، [تغییرات](../../CHANGELOG.md) | تیم PBX |
| F-03 | نسخه‌های 15 تا 17 مجازند. نبود هر tag مانع اعمال هر دو تغییر می‌شود. ⚠ lab-required | `DialplanHookTest.php`، `SS-HOOK-1005` | تیم PBX |
| F-04 | اعمال مجدد بدون تکرار legs و گزارش دقیق محل drift روی fixtureهای موجود نسخهٔ 4 و 5. ⚠ lab-required | `DialplanTest.php`، `SS-HOOK-1010`، [تغییرات](../../CHANGELOG.md) | تیم Issabel |
| F-05 | کپی اتمی، محدود کردن تطبیق به uniqueid و ارجاع نام مبهم به CDR. آستانه‌های mtime و باز بودن فایل روی PBX باز هستند. ⚠ lab-required | `RecordingRecoveryTest.php`، `SS-DEP-1002`، `SS-STG-1001`، [تغییرات](../../CHANGELOG.md) | تیم Issabel |
| F-06/F-07 | سیاست شناسهٔ داخلی، انتخاب ردیف پایه و تعریف تماس بی‌پاسخ در انتقال باز هستند. ⚠ lab-required | `ExtensionSyncTest.php`، `SS-MCP-1001` | تیم محصول و PBX |
| F-08 | نشست مشترک CDR با `SYSTEM`. تشخیص انحراف ساعت و تطابق زمان ذخیره‌شده باز هستند. ⚠ lab-required | `CdrSourceTest.php`، `SS-CDR-1003`، راهنمای `SS-MCP-1001`، [تغییرات](../../CHANGELOG.md) | تیم PBX |
| F-09/F-11 | دامنهٔ قالب‌ها و سیاست پوشه‌های سفارشی و حذف‌شده باز هستند. ⚠ lab-required | `SS-VMX-1003` | تیم PBX |
| F-10 | توقف پویش بدون مرز معتبر و ذخیرهٔ اتمی. ⚠ lab-required | `VoicemailCutoffTest.php`، `SS-SVC-1006`، [بازیابی](../../freepbx-module/docs/module-upload-recovery.md)، [تغییرات](../../CHANGELOG.md) | تیم PBX |
| F-12/F-13/F-18 | تا زمان تصمیم دربارهٔ عامل آزمایشی به تعویق افتاد. | ماتریس آزمایشی پس از تصمیم پشتیبانی | تیم محصول |
| F-14 | نام فایل هر دو سمت در FreePBX و Issabel فیلتر می‌شود. استریوی صف و بررسی فایل هسته باز هستند. ⚠ lab-required | `HookSecurityTest.php`، `DialplanTest.php`، `SS-HOOK-1002`، [بازیابی](../../freepbx-module/docs/module-upload-recovery.md) | تیم PBX |
| F-15 | اعتبارسنجی نام جدول در ورودی مشترک و نمایش تنظیم CANCEL در diagnostics. سازگاری با schema بدون `recordingfile` باز است. ⚠ lab-required | `CdrSourceTest.php`، راهنمای `SS-MCP-1001`، [تغییرات](../../CHANGELOG.md) | تیم PBX |
| F-16 | قالب نام فایل قدیمی و تقدم sidecar باز هستند. ⚠ lab-required | `IngestDestinationTest.php` | تیم PBX |
| F-17 | خطای sidecar خراب در مقداردهی اولیه ثبت می‌شود. بررسی فایل صوتی درحال‌نوشتن باز است. ⚠ lab-required | `VoicemailCutoffTest.php`، `SS-VMX-1003`، [بازیابی](../../freepbx-module/docs/module-upload-recovery.md) | تیم PBX |
| F-19 | قالب‌های مجاز، اعتبارسنجی پروفایل میزبان و وابستگی‌های Issabel باز هستند. ⚠ lab-required | `DependencyCheckTest.php` | تیم PBX و Issabel |
| F-20 | زمان مقداردهی MixMonitor و خواندن مدت از WAV مستند و آزمایش شد. ⚠ lab-required | `HookPipelineTest.php`، راهنمای `SS-HOOK-1003`، [تغییرات](../../CHANGELOG.md) | تیم PBX |
| F-21/F-22 | پشتیبانی کنفرانس و سرنوشت حالت رزروشدهٔ `ami` نیازمند تصمیم محصول است. | [تصمیم مهاجرت](phase5-decision.md)، `SS-HOOK-1006` | تیم محصول |

## وضعیت آزمون پایه

- FreePBX و Issabel با تصاویر PHP 7.4 و 8.2، هر نسخه 41 آزمون موفق.
- `mypy apps`، بدون خطا در 436 فایل.
- `pytest -q`، 2208 موفق، 335 ردشده، 3 شکست و 4 خطای آماده‌سازی.
- `ruff check .`، 15 خطا. `ruff format --check .`، 14 فایل نیازمند قالب‌بندی.
- ⚠ lab-required — FreePBX 15/16/17، Issabel 4/5، ارتقا از نصب وصله‌شده، وضعیت امضا، انتقال و پارک تماس، تغییر ساعت تابستانی و بازیابی پیام‌گیر روی دیسک پر.

## وضعیت آزمون اصلاحات

- مجموعهٔ FreePBX و Issabel، 43 آزمون موفق در هر نسخهٔ PHP 7.4 و 8.2. بررسی syntax فایل‌های PHP تغییرکرده در هر دو نسخه موفق بود.
- مرکز راهنما، 36 آزمون موفق. SQL مهاجرت `0189_voip_remediation_help` در PostgreSQL 16 موقت، شامل اعمال مجدد و بازگشت با حفظ ورودی قبلی، بررسی شد.
- آزمون‌های پلتفرم در سطح کل مخزن همچنان مشکلات خط پایهٔ بالا را دارند. اجرای آزمون روی PBX واقعی شرط تغییر پیش‌فرض hook و انتشار است.

[مستند MixMonitor](https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MixMonitor/) · [مستند FILTER](https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/FILTER/) · [پیاده‌سازی extensions در Issabel](https://github.com/IssabelFoundation/issabelPBX/blob/master/framework/amp_conf/htdocs/admin/libraries/extensions.class.php) · [مستند زمان MariaDB](https://mariadb.com/docs/server/reference/sql-functions/date-time-functions/unix_timestamp)
