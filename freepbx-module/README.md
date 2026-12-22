# Seda Sanj FreePBX Module 1.5.13

## License and rights

This module is distributed under GPLv3+ as declared in `module.xml`; see [RIGHTS.md](RIGHTS.md) for third-party attribution, release-integrity status, and the distinction between code licensing and brand protection. Keep `assets/fonts/OFL.txt` and upstream binary license notices with distributed assets. The bundled release-signing public key is the real key the API signs releases with, so signed automatic updates work when the API holds the matching `MODULE_RELEASE_SIGNING_KEY` seed; automatic updates stay disabled on any PBX whose installed key file holds no valid 32-byte key.

Voicemail upload is disabled by default. Enable it in **Admin > Seda Sanj > Voicemail** after confirming the Asterisk service account can read `/var/spool/asterisk/voicemail`. The sweeper reads message metadata and audio without modifying mailbox files, skips `tmp`, and uploads only complete messages older than the recording settle interval. Existing messages are ignored on first activation unless backfill is explicitly enabled. GSM and wav49 inputs are converted to mono 8 kHz PCM in the private pending spool before upload; original voicemail files are never renamed, moved, or deleted.

Voicemail uses `POST /v1/ingest/voicemails`, shares the recording upload format and retry queue, and consumes no processing credit. To inspect or run one scan manually, use `php /var/lib/asterisk-recording-uploader/bin/sweeper.php --voicemail --once` or add `--report` for a dry run.

Inbound answered-extension attribution reads the completed FreePBX CDR by the recording's exact Asterisk unique ID. Only one unambiguous answered PJSIP/SIP numeric peer is sent as `agent_extension`; otherwise the field stays empty. The CDR may take several seconds to finalize, so the post-processing hook retries briefly. Existing calls already uploaded before this release are not modified.

Supported environments: FreePBX 16/17, PHP 7.4 through PHP 8.x, and Linux x86_64/aarch64.

## Install or upgrade

Supported: FreePBX 15, 16 and 17 with a command-line PHP 7.4 or newer (FreePBX 15 needs PHP 7.4 installed next to its default PHP). Module Admin refuses the install when `<depends>` are not met and lists what is missing; the **Health & Dependencies** tab of the module repeats the check and can install missing FreePBX modules (`callrecording`, `cdr`, `core`, optional `voicemail`) with one click.

### A. From the FreePBX panel (two steps)

1. **Admin > Module Admin > Upload modules**, upload the release ZIP, then install the module. Module Admin runs as the web user, so this step only registers the module and checks the requirements; it never fails for lack of root.
2. Open **Admin > Seda Sanj**. The *Activation required* notice shows the single command that finishes the installation (service, update helper, recording hook). Run it on the PBX as root and reload the page:

```bash
sudo bash /var/www/html/admin/modules/recuploader/activate.sh
```

### B. From SSH (one step)

1. Extract the release ZIP and run `sudo ./recuploader/install.sh`.
2. The installer creates a mandatory backup before its first mutation. It aborts if the backup cannot be completed or verified. The recording spool is not part of this backup.
3. Open **Admin > Seda Sanj > Import Configuration**.
4. Upload `sedasanj-freepbx-config.json`, review the masked preview, and apply it.
5. Place inbound and outbound canary calls and monitor the queue, disk space, and ingest status.

برای بازیابی پنل پس از خطای `stristr()` هنگام آپلود، [راهنمای بازیابی](docs/module-upload-recovery.md) را اجرا کنید.

### Diagnostics

Every failure carries a stable code such as `SS-UPL-0401`; the module page and logs link it to its help article (`https://sedasanj.ir/help/errors/<CODE>`). On the PBX:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/doctor.php
```

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/support-bundle.php --out=/tmp/sedasanj-support.tar.gz
```

The bundle contains the doctor report, redacted configuration, recent logs and versions; secrets are removed and phone numbers masked. The same bundle can be downloaded from **Health & Dependencies**.

### Behaviour worth knowing

- HTTP 401/403/404/405 and archive-key mismatches **pause** queued recordings ("Paused: key or account") instead of failing them; fix the key or account and they resume by themselves. Credit exhaustion (402) also pauses. Only per-recording data errors move a recording to `failed/`.
- If the stereo merge of a call fails, the mono mix is delivered instead and `SS-HOOK-1003` is logged.
- Updates refuse any release that is not newer than the installed one.

## Installation backup and restore

Every CLI or `fwconsole` installation creates a timestamped, root-only backup under `/var/backups/sedasanj-recuploader/`. The backup includes the existing module, the verified `callrecording` core file, managed Asterisk dialplan files, systemd and sudoers files, uploader binaries, configuration, state, queue, and logs. It also contains a manifest, present/absent path lists, and SHA-256 checksums.

To create the same backup manually before uploading or extracting a new release:

```bash
sudo ./recuploader/backup-installation.sh
```

Keep the printed backup directory. To verify it:

```bash
sudo sh -c 'cd /var/backups/sedasanj-recuploader/BACKUP_DIRECTORY && sha256sum -c SHA256SUMS'
```

To restore the exact pre-installation state, use the restore helper from the extracted release:

```bash
sudo ./recuploader/restore-installation-backup.sh /var/backups/sedasanj-recuploader/BACKUP_DIRECTORY
```

The restore helper verifies every checksum, rejects paths outside the fixed managed-path allowlist, stops the uploader, restores files and permissions, reloads FreePBX, and returns the service to its previous active/stopped state. Copy the backup off the PBX before production installation if the host itself is not covered by another backup system.

Upgrades from older module releases are supported when `callrecording/functions.inc.php` is already patched but the new rollback state is absent. The installer accepts that state only when a legacy `.orig` or state-directory backup reproduces the installed patched file exactly; it then imports the verified original into the new checksum-protected rollback state. Any mismatch aborts before installation changes.

### Recording hook modes

`hook_mode` selects how the module starts recordings. It lives in `/var/lib/asterisk-recording-uploader/hook-mode` and is inspected or changed with the module CLI on the PBX:

```bash
php /var/www/html/admin/modules/recuploader/hook-mode.php status
```

| Mode | What happens | Signed FreePBX files |
| --- | --- | --- |
| `patch` (default) | Two exact-string replacements in `callrecording/functions.inc.php` wrap the MixMonitor options and `MIXMON_POST` in `${EVAL(...)}` so the post-record command runs. Keeps working on installations that predate the setting. | `callrecording` shows **TAMPERED** in FreePBX and is reverted by module upgrades (the watchdog reports `SS-HOOK-1005`). |
| `dialplan` | The module's own FreePBX dialplan hook (`myDialplanHooks()`/`doDialplanHook()`) replaces the two MixMonitor lines in the *generated* `/etc/asterisk/extensions_additional.conf`. Nothing signed is touched, so `callrecording` stays verified across upgrades and `fwconsole reload` rebuilds the hook. | Byte-identical to upstream; no TAMPERED notice. |
| `off` | No recording hook is installed: the managed MixMonitor globals are removed and `callrecording` records to disk with its own settings only. Nothing is uploaded. | Byte-identical to upstream. |

Switching is opt-in and reversible, and the command does the whole transition atomically (mode file, checksum-verified rollback or re-apply of the core file, globals, `fwconsole reload`, then verification):

```bash
php /var/www/html/admin/modules/recuploader/hook-mode.php set dialplan
php /var/www/html/admin/modules/recuploader/hook-mode.php set patch
```

`set dialplan` restores the signed file through the existing checksum-verified rollback helper (it refuses when the core or backup hash changed) and fails with `SS-HOOK-1005` if the hook did not appear in the generated dialplan; a failed switch keeps the previous mode active. `install.sh` and `activate.sh` honour the stored mode: a `dialplan` install never patches the core file, and an install with the old patch keeps recording during the upgrade. The AMI and AGI designs from the decision memo are not implemented; `set ami` is reserved and rejected with `SS-HOOK-1006`. The patch-free mode is designed and tested against FreePBX 16/17 sources and the generated dialplan format; the full PBX lab matrix (fresh install, upgrade, each call type with stereo output) is listed in `TESTING.md` §7 and must pass before it becomes the default.

The watchdog (`Engine\CorePatch`, reported as `SS-HOOK-1005`) understands the mode: in `dialplan` it requires the generated hook and an unpatched core file, in `patch` it requires the verified patch, in `off` it reports the deliberate disabled state instead of drift. The MixMonitor globals block stays required in `patch`/`dialplan` and is removed in `off`.

The installer sets executable permissions on all bundled encoder directories, including GSM, in both the FreePBX module tree and the deployed runtime tree. Import validation also repairs a missing executable bit when permitted and checks the deployed runtime encoder as a fallback.

SQLite persistence uses legacy-compatible `INSERT OR IGNORE` plus `UPDATE` transactions rather than UPSERT syntax, so FreePBX distributions with older SQLite libraries can record state and queue jobs. Existing stereo recordings that stopped immediately after `Starting upload` remain in the monitor tree and are recovered by the first sweep after upgrade. Metadata for older inbound sidecars is completed from the stable FreePBX recording filename when destination or direction was not recorded.

Free-form configuration strings are stored in Base64 companion fields before PHP parses the INI file. This preserves regular-expression backslashes under `INI_SCANNER_RAW` and prevents parse-back mismatches. Installation verifies that the deployed runtime engine matches the module release before restarting the service.

The importer accepts only schema version 1 profiles targeted at `freepbx-module`. It validates the file, runtime, paths, regular expressions, binaries, API key, transport, and optional ZIP password before offering a ten-minute one-time apply token. Apply uses a parse-checked atomic configuration replacement and rolls back the KV store, file, and service when restart verification fails.

## Automatic updates

From 1.3.0 the module page checks the Seda Sanj API (`GET /v1/ingest/module/updates`, using the configured endpoint and API key) on every visit and shows a banner when a newer release is published. **Update** downloads the release, verifies its SHA-256 and Ed25519 signature, and hands it to the root-owned helper `/usr/local/sbin/sedasanj-recuploader-update` (allowed for the `asterisk` user in `/etc/sudoers.d/asterisk-recording-uploader`). The helper re-verifies the package against `/etc/sedasanj-recuploader-update/release-signing.pub`, takes the standard installation backup, swaps `/var/www/html/admin/modules/recuploader` (the old tree is kept as `.recuploader.prev`), runs `fwconsole ma install recuploader`, `fwconsole chown` and `fwconsole reload`, checks the service and registered version, and reports the result. Any failure after the swap restores the previous tree and backup and re-registers the previous version. Progress and logs are in `/var/lib/sedasanj-recuploader-update/jobs/<job>/`; the last two jobs are kept.

Requirements: the PHP sodium extension (`php-sodium`), and a root install of 1.3.0 (install.sh or `fwconsole ma install`) so the helper, key and sudoers entry exist. Installing only through the Module Admin GUI cannot provision them; the page then explains why automatic update is unavailable.

### Release signing

Releases are signed by the API with a detached Ed25519 signature over the lowercase SHA-256 hex digest of the release zip. Generate the key pair once, on a trusted machine:

```bash
openssl genpkey -algorithm ed25519 -outform DER -out release-signing.der
```

```bash
tail -c 32 release-signing.der | base64
```

```bash
openssl pkey -inform DER -in release-signing.der -pubout -outform DER | tail -c 32 | base64
```

The first base64 value (the 32-byte private seed) goes only into the API's `MODULE_RELEASE_SIGNING_KEY` environment variable; the second (the public key) is the single data line in `assets/release-signing.pub`, which must match that seed. Delete `release-signing.der` once both are stored safely. A file with no valid 32-byte key, or with the `REPLACE_WITH_BASE64_ED25519_PUBLIC_KEY` sentinel, disables automatic updates, and the release build refuses to package that artifact unless `SEDA_SANJ_ALLOW_UNSIGNED=1` is set for a local preview.

The vendored engine binaries (`7zip`, `ffmpeg`, `gsm`) are pinned by SHA-256 in `assets/vendor-binaries.sha256`. `scripts/verify-vendor-binaries.sh` runs inside the release build and refuses to package a file that does not match, so replacing an upstream build requires a reviewed manifest change:

```bash
sha256sum 7zip/7zzs-x86_64 7zip/7zzs-aarch64 ffmpeg/ffmpeg-x86_64 \
  ffmpeg/ffmpeg-aarch64 gsm/gsm-encode-x86_64
```

Line an optional entry with `?` (for example the `aarch64` `gsm` encoder, which older releases omit).

## Transport and local archive

`upload.format` controls the payload accepted by the API key: `gzip`, unencrypted `zip`, or AES-256 `zip` when `general.archive_password` is configured. `archive.format` is separate and controls only the local mono copy; its default is `gsm`.

HTTP 402 responses remain in `blocked_credit`, do not consume an attempt, and retry after `queue.credit_retry_seconds`. Pending and failed recordings are never removed by retention. Only successfully uploaded files in the configured `uploaded` directory are removed after `state.retention_days`.

## Uninstall

Run `sudo ./recuploader/uninstall.sh` to keep config, state, queue, and logs, or add `--purge` to remove them. Purge deletes pending and failed recordings and must only be used after a backup.

### رفع خطای `SS-UPL-0422` برای مقصد `recordcheck`

نشانه: فایل صوتی آماده می‌شود، اما پاسخ سرور `422` با پیام `caller_number and dialed_number are required` است و تماس به پوشهٔ `failed` منتقل می‌شود. علت می‌تواند ثبت برچسب dialplan (مانند `recordcheck`) به‌جای شمارهٔ مقصد باشد.

از نسخهٔ 1.5.6 ماژول برچسب dialplan را هرگز به‌عنوان شماره ارسال نمی‌کند. مقدار عددی `CDR(dnid)`/`CDR(dst)` استفاده می‌شود و برچسب فقط با نام `dst_label`/`src_label` برای عیب‌یابی در sidecar می‌ماند. اگر مقصد عددی نبود، داخلی پاسخ‌دهنده یا طرفین تماس از CDR خوانده می‌شوند و در صورت نبود CDR، DID ورودی به‌عنوان آخرین گزینه به کار می‌رود. اگر شماره‌ها هنوز مشخص نباشند، تماس با کد `SS-UPL-1004` تا ۳۰ دقیقه (`queue.metadata_grace_seconds`) در صف می‌ماند و سپس در `failed` نگه داشته می‌شود؛ حذف دائمی فوری انجام نمی‌شود.

برای فایل‌های قبلی، ابتدا نسخه را ارتقا دهید و یک تماس پاسخ‌داده‌شده بگیرید. سپس پیش‌نمایش بازیابی را ببینید:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/recover-unresolved.php --dry-run
```

و در صورت قابل‌حل بودن مقصد، اجرا کنید:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/recover-unresolved.php
```

این ابزار فقط تماس‌هایی را برمی‌گرداند که شماره‌شان با اطمینان از CDR یا DID خوانده شود؛ بقیه با کد `SS-SWP-1001` در `failed` می‌مانند و هیچ فایلی حذف نمی‌شود. پیش از اجرا از پوشهٔ `failed` نسخهٔ پشتیبان بگیرید. برای اجرای دوره‌ای می‌توانید همین دستور را با `--dry-run` در cron قرار دهید.

تأیید: شمارهٔ مقصد و داخلی پاسخ‌دهنده در پنل باید با تماس آزمایشی یکسان باشند. اگر CDR برای یک تماس چند پاسخ‌دهندهٔ متفاوت نشان دهد، ماژول شماره‌ای حدس نمی‌زند و تماس در `failed` می‌ماند؛ تنظیمات CDR و کانال پاسخ‌دهنده را بررسی کنید. ⚠ معنی دقیق `CDR(dnid)`/`CDR(dst)`/`FROM_DID` در dialplan و تأیید نسخه‌های 16/17 هنوز نیازمند lab است.

## ارتباط زندهٔ ماژول

در تنظیمات مقصد FreePBX، «ارتباط زنده با صداسنج» را روشن و ذخیره کنید. این گزینه به‌صورت پیش‌فرض خاموش است. سرویس آپلود، ارتباط را در پردازش جداگانه با همان کاربر اجرا می‌کند. پورت ورودی و سرویس جدید لازم نیست. در پنل سازمان، «سرورهای تلفنی» را بررسی کنید. «متصل» یعنی در ۴۰ ثانیهٔ گذشته پاسخ معتبر دریافت شده، نه اینکه تماس صوتی برقرار است.

برای توقف، گزینه را خاموش و ذخیره کنید. اگر `SS-SVC-1003` دیدید، مجوز اجرای `proc_open` در PHP خط فرمان، کلید و ثبت میزبان را بررسی کنید. پس از خروج پردازش، سرویس یک دقیقه بعد دوباره تلاش می‌کند. ⚠ اجرای چرخهٔ سرویس روی FreePBX 16 و 17 نیازمند تأیید آزمایشگاهی است.

### نمایش وضعیت داخلی‌ها با AMI (آزمایشی)

ارتباط زنده از همان کلید API ماژول با مجوز `module:sync` استفاده می‌کند. مطابق تنظیمات ماژول، فقط یکی از دو هدر `Authorization: Bearer` یا `X-API-Key` را بفرستید؛ ارسال هم‌زمان هر دو رد می‌شود. با ذخیرهٔ تنظیمات در FreePBX، ماژول از طریق Asterisk Managers حساب محلی `sedasanj_presence` را با رمز تصادفی مستقل می‌سازد. نسخهٔ مورد استفادهٔ سرویس در `ami.sealed` رمزگذاری می‌شود. پس از فعال یا غیرفعال کردن، `Apply Config` را بزنید. غیرفعال‌سازی فقط حساب ساخته‌شده با مشخصات بدون تغییر را حذف می‌کند. اگر حساب هم‌نام وجود دارد یا Asterisk Managers در دسترس نیست، خطای `SS-AMI-1001` را بررسی کنید؛ اتصال به صداسنج به این حساب وابسته نیست. از حساب مدیر FreePBX استفاده نکنید. دسترسی را فقط به `127.0.0.1` محدود کنید؛ پورت `5038` را روی اینترنت باز نکنید. برای دریافت رویداد و فهرست اولیه، مجوزهای `read=call` و `write=reporting` را بررسی کنید. مجوز گزارش‌گیری می‌تواند فراتر از مشاهدهٔ وضعیت داخلی‌ها باشد. ماژول فقط `Login`، `ExtensionStateList` و `Ping` می‌فرستد.

فقط برای نصب‌های دستی قدیمی: اگر از قبل فایل `/etc/sedasanj-ami.ini` دارید، حساب خودکار ساخته نمی‌شود. در این فایل با مالک `root`، گروه `asterisk` و مجوز `0640`، دو فیلد `username` و `secret` را بدون بخش وارد کنید. رمز ۱۶ تا ۱۲۸ نویسهٔ ASCII قابل چاپ بدون فاصله باشد. فایل را به پشتیبانی نفرستید. پس از تغییر حساب، تنظیمات ماژول را ذخیره کنید تا سرویس دوباره اجرا شود.

ماژول از `ext-local` فقط شماره و وضعیت حداکثر ۱۰۰۰ داخلی عددی را می‌فرستد؛ نه شمارهٔ تماس‌گیرنده و نه رمز AMI. پنل مدیر فقط داخلی‌های مجاز را نمایش می‌دهد. وضعیت داخلی معادل ثبت قطعی تماس یا آمادگی تلفن مرورگر نیست. در خطای `SS-AMI-1001` حساب، مجوز فایل، دسترسی محلی و وجود hintها را بررسی کنید. تلاش بعدی پس از یک دقیقه است. ⚠ سازگاری مجوزها و `ext-local` روی FreePBX 16 و 17 نیازمند تأیید آزمایشگاهی است.

### اتصال ترانک صوتی به درگاه صداسنج (آزمایشی)

وقتی «ارتباط زنده با صداسنج» روشن باشد، سرویس تنظیمات ترانک را از سرور می‌گیرد و آن را در `/etc/asterisk/pjsip_custom_post.conf` و `/etc/asterisk/extensions_custom.conf` داخل بلوک `; BEGIN SedaSanj voice (managed)` می‌نویسد. پیش از هر تغییر، نسخهٔ قبلی در `/var/lib/asterisk-recording-uploader/voice-backups/` با مجوز `0600` نگهداری می‌شود (۱۰ نسخهٔ آخر هر فایل). پس از تغییر، `module reload res_pjsip.so` و `dialplan reload` از طریق CLI محلی Asterisk اجرا می‌شود. خاموش کردن گزینه، بلوک را حذف می‌کند. بلوک را دستی ویرایش نکنید؛ اگر فایل خراب شود، از پشتیبان بازگردانی کنید. خطای `SS-VOICE-0004` یعنی فایل نوشته شد ولی reload انجام نشد: مجوز `/etc/asterisk` برای کاربر `asterisk` و دسترسی سوکت کنترل را بررسی کنید. تماس مرورگر از طریق ترانک وارد context `sedasanj-voice-in` می‌شود: فقط شماره‌های داخلی موجود (کاربران FreePBX) پذیرفته و سپس مانند تماس داخلی از `from-internal` مسیریابی می‌شوند؛ شماره‌های بیرونی و کدهای سرویس از این مسیر بسته‌اند. ترانک با `type=identify` روی `voice.sedasanj.ir` شناسایی می‌شود و برای مسیر برگشت یک مقصد ثابت TLS دارد. ثبت موفق به‌تنهایی کافی نیست؛ در `pjsip show aor sedasanj-voice` دسترسی به مقصد را بررسی کنید. در صورت شکست reload، سرویس در همگام‌سازی بعدی دوباره تلاش می‌کند. هم‌زمان با زنگ تلفن رومیزی، مرورگر اپراتور هم زنگ می‌خورد: ماژول در `macro-dial-one` (و در FreePBX 17 در `dialOne-with-exten`) یک شاخهٔ اضافی به ترانک صوتی اضافه می‌کند، هر کدام زودتر پاسخ دهد برنده است و شاخهٔ دیگر قطع می‌شود. این کار فقط زمانی انجام می‌شود که مقصد ترانک در دسترس باشد و تنظیمات هیچ ماژول FreePBX را تغییر نمی‌دهد؛ اگر ترانک در دسترس نباشد، مسیر تماس دست‌نخورده می‌ماند. ⚠ نوشتن در `/etc/asterisk`، reload آن و هم‌زنگی روی FreePBX 16 و 17 نیازمند تأیید آزمایشگاهی است.

### آزمون دستی اتصال پل صوتی

ابتدا صفحهٔ ماژول را باز کنید تا میزبان ثبت شود. در پنل سازمان بررسی کنید که همین میزبان منبع داخلی‌ها باشد و کلید ثبت‌شدهٔ ماژول دسترسی `module:sync` داشته باشد. با کاربر سرویس اجرا کنید:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/voice-bridge.php --once
```

خروجی `bridge:ok` یعنی سرور پاسخ آزمون را تأیید کرده است. بدون `--once` اتصال در پیش‌زمینه می‌ماند و پس از خطای گذرا با تأخیر تصادفی دوباره تلاش می‌کند. توقف با `Ctrl+C` است. این آزمون تنظیم اجرای خودکار را تغییر نمی‌دهد و شامل انتقال صدا یا اجرای فرمان نیست.

کد خروج `1`: دسترسی HTTPS و پشتیبانی پراکسی از `GET` و `POST` روی `/socket.io/` در همان میزبان و پورت مقصد آپلود را بررسی کنید. کد `2`: تنظیمات، ثبت `host_uuid` و افزونهٔ `curl` در PHP خط فرمان را بررسی کنید. کد `3`: دسترسی رد شده؛ کلید ماژول و ثبت میزبان را اصلاح و فرمان را دوباره اجرا کنید. کلید را در خط فرمان وارد نکنید.

## نگهداری اتصال VoIP

فرمان `MIXMON_POST` پس از پایان ضبط اجرا می‌شود. Asterisk متغیرهای فرمان را در آغاز ضبط مقداردهی می‌کند و ماژول برای مدت واقعی تماس از سربرگ WAV استفاده می‌کند. بررسی CDR در FreePBX و Issabel به MariaDB و تطابق منطقهٔ زمانی سیستم پایگاه داده با `calldate` وابسته است.

وضعیت ضبط صف، تغییر مسیر تماس، کنفرانس و مهاجرت به hook بدون وصله در [ماتریس آزمون](../docs/plans/voip-remediation-status.md) ثبت شده است.
