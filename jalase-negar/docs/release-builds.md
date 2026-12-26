# ساخت نسخه‌های انتشار جلسه‌نگار

همهٔ دستورها از ریشهٔ مخزن اجرا می‌شوند. خروجی‌ها در `jalase-negar/dist/<نسخه>/` ذخیره می‌شوند و در گیت نمی‌روند.

برای رونویسی آفلاین، پیش از ساخت اندروید مسیر `TINYASR_ANDROID_JNI_DIR` را به پوشه‌ای شامل `arm64-v8a/libtinyasr.so` تنظیم کنید. برای مک و iOS نیز به‌ترتیب `TINYASR_MACOS_DYLIB` و `TINYASR_IOS_FRAMEWORK` لازم‌اند. موتور باید از سورس ثابت و با ABI نسخهٔ 7 ساخته شده باشد؛ دریافت مدل به‌تنهایی موتور را نصب نمی‌کند. بدون کتابخانه، اسکریپت انتشار متوقف می‌شود. اگر خطای `JN-ASR-0003` پس از نصب نسخهٔ جدید باقی ماند، معماری دستگاه و کامل‌بودن مدل را بررسی کنید و با پشتیبانی تماس بگیرید.

```bash
scripts/build-jalase-negar-release.sh all      # اندروید + iOS + مک
scripts/build-jalase-negar-release.sh android  # فقط اندروید
```

متغیر `STORE` (با `--dart-define=STORE=…`) کانال توزیع را مشخص می‌کند: `direct`، `bazaar`، `myket`، `sibapp`، `anardooni` یا `desktop`. فقط نسخهٔ `direct` اندروید خودش را به‌روزرسانی می‌کند؛ در بقیه کارت «به‌روزرسانی» تنظیمات پنهان است و فروشگاه نسخهٔ جدید را می‌رساند.

## اندروید: مستقیم، بازار، مایکت

| فایل | کانال | به‌روزرسانی درون‌برنامه‌ای |
| --- | --- | --- |
| `JalaseNegar-direct-v<نسخه>.apk` | سرور خودمان | دارد (`REQUEST_INSTALL_PACKAGES`) |
| `JalaseNegar-bazaar-v<نسخه>.apk` | کافه‌بازار | ندارد |
| `JalaseNegar-myket-v<نسخه>.apk` | مایکت | ندارد |

- **پیش از انتشار، همیشه خروجی را بررسی کنید:** `scripts/check-jalase-negar-android-release.sh jalase-negar/dist/<نسخه>/*.apk`. این اسکریپت بررسی می‌کند هر activity/service/receiver/provider که `AndroidManifest.xml` با نام اعلام می‌کند در dex هم وجود دارد. علت وجودش یک کرش واقعی است: در `1.1.9+18` و اولین بیلد `1.1.10+19`، jar قدیمی و کش‌شدهٔ `share_plus` در `build/share_plus` کلاس `ShareFileProvider` را نداشت، ولی manifest آن را اعلام می‌کرد، و برنامه پیش از اجرای کد Dart با `ClassNotFoundException` در `ActivityThread.installProvider` بسته می‌شد. امضا، manifest، مجوزها و تراز همه سالم به‌نظر می‌رسیدند؛ فقط dex کم بود. اگر تغییر وابستگی یا ارتقای افزونه داشتید، قبل از بیلد `build/` را پاک کنید.
- امضا از `~/.sedasanj-secrets/jalase-negar/key.properties` (یا مسیر `JALASE_KEY_PROPERTIES`) خوانده می‌شود. بدون آن، بیلد منتشرشدنی نیست و اسکریپت متوقف می‌شود. کلید و رمز را در گیت یا چت نگذارید.
- هر سه نسخه `applicationId` و گواهی امضای یکسان دارند. پس از بیلد، نبودن مجوز نصب بسته در نسخه‌های فروشگاهی را بررسی کنید: `aapt2 dump permissions <apk> | grep INSTALL_PACKAGES` باید خالی باشد.
- ⚠ نیاز به تأیید در پنل فروشگاه: پذیرش APK با کلید امضای خودمان و سقف حجم/معماری. نسخه فقط `arm64-v8a` است (مدل شنوا).

## نسخه‌های فروشگاهی: پرداخت فقط از خود فروشگاه

کافه‌بازار و مایکت در قوانین انتشار، کانال پرداخت دیگری را نمی‌پذیرند؛ پس این دو نسخه درگاه بانکی ندارند و حتی صفحه‌های قدیمی («سفارش‌ها»، «رسید سفارش»، «نتیجهٔ پرداخت») دکمهٔ بانکی نشان نمی‌دهند. سرور هم درخواست پرداخت بانکی را وقتی هدر `X-Client-Channel` بگوید نسخهٔ فروشگاهی است با خطای `payment_store_only` رد می‌کند؛ ریز جزئیات در مقالهٔ «خرید از فروشگاه» در مرکز راهنما آمده است.

- **کلید مایکت:** پیش از بیلد، کلید لایسنس مایکت (از پنل توسعه‌دهنده) را در `~/.sedasanj-secrets/jalase-negar/myket-rsa-key.txt` بگذارید، یا مسیر را با `MYKET_RSA_KEY_FILE` بدهید. اسکریپت آن را فقط به flavor مایکت می‌دهد و اگر فایل نباشد بیلد را با پیام روشن متوقف می‌کند؛ بدون کلید، نسخهٔ مایکت نصب می‌شود ولی هیچ خریدی انجام نمی‌شود. کلید عمومی است، اما طبق `AGENTS.md` در گیت، لاگ، چت یا تصویر نمی‌آید.
- **چک‌لیست قیمت (الزام بازار: قیمت داخل برنامه = قیمت پنجرهٔ پرداخت):** قیمت محصول در پنل بازار/مایکت باید برابر قیمت همان پلن یا بسته در سرور **به‌علاوهٔ مالیات ارزش افزوده** باشد: سرور مبلغ سفارش را با VAT می‌سازد (`amount_toman = net + tax`) و پنجرهٔ فروشگاه فقط مبلغ SKU را می‌گیرد. برنامه در نسخهٔ فروشگاهی قیمت را از خود SDK می‌خواند (`getInAppSkuDetails` بازار و `queryInventory(querySkuDetails: true)` مایکت) و قیمت سرور فقط تا وقتی فروشگاه پاسخ نداده نمایش داده می‌شود؛ با این حال اختلاف دو عدد یعنی اختلاف واقعی مبلغ سفارش و مبلغ پرداختی و باید در پنل اصلاح شود.
- **محصول مایکت:** مایکت محصول اشتراکی ندارد؛ پلن ماهانه به‌صورت محصول یک‌بارهٔ غیرمصرفی فروخته می‌شود (مثل بازار) و تمدید یعنی خرید دوباره. مایکت بازیابی خریدهای پردازش‌نشده را هنگام هر اجرا الزامی می‌داند؛ برنامه در شروع، موجودی فروشگاه را می‌خواند، هر توکن را با `/store/verify` (ایدمپوتنت) تأیید و بعد مصرف می‌کند.
- **قواعد R8:** `android/app/proguard-rules.pro` کلاس‌های اعلام‌شده در manifest دو SDK (اکتیویتی پرداخت بازار، اکتیویتی‌ها و receiver مایکت) را نگه می‌دارد. اگر SDK ارتقا یافت و کلاس تازه‌ای به manifest آمد، همان اسکریپت `check-jalase-negar-android-release.sh` نبودنش در dex را می‌گیرد؛ `build/` را هم پاک کنید.
- **آزمون واقعی:** پس از انتشار، با یک حساب آزمایشی در هر دو فروشگاه یک خرید واقعی انجام دهید و برگشت وجه از پنل فروشگاه را هم یک بار ببینید. ⚠ این آزمایش در این مخزن قابل انجام نیست و باید روی گوشی و با حساب فروشگاه انجام شود.

## iOS: سیب‌اپ و اناردونی

بیلد iOS بدون گواهی اپل انجام می‌شود (فلاتر فقط پروژه را آماده می‌کند و `xcodebuild archive` با غیرفعال‌بودن امضا آرشیو می‌سازد؛ `flutter build ipa --no-codesign` در مرحلهٔ «Development Team» متوقف می‌شود) و دو خروجی دارد: `JalaseNegar-v<نسخه>.xcarchive` و `JalaseNegar-unsigned-v<نسخه>.ipa`.

- **سیب‌اپ:** طبق [مقالهٔ زومیت دربارهٔ SibApp Export](https://www.zoomit.ir/tech-iran/410578-sib-app-export) (مهر ۱۴۰۲) ابزار SibApp Export از آرشیو Xcode فایل IPA مناسب استورهای ادهاک می‌سازد و آن را در پنل توسعه‌دهندهٔ سیب‌اپ بارگذاری می‌کنید. ⚠ مقاله حدود سه سال قدمت دارد؛ روش فعلی را از پنل سیب‌اپ تأیید کنید.
- **اناردونی:** مستندات عمومی پیدا نشد؛ پنل `developer.anardoni.com` پشت ورود است. ⚠ نوع فایل (IPA امضاشده یا بدون امضا) و قوانین بررسی را از پنل یا پشتیبانی اناردونی بپرسید.
- حداقل iOS از نسخهٔ `1.1.9+18` به بعد برابر `14.0` است؛ افزونهٔ `file_picker_darwin` این حداقل را نیاز دارد. مقدار `platform` در `ios/Podfile`، مقدار `IPHONEOS_DEPLOYMENT_TARGET` پروژه و مقدار `MinimumOSVersion` در `ios/Flutter/AppFrameworkInfo.plist` باید هماهنگ باشند. اگر `pod install` خطای حداقل نسخه داد، این سه مقدار را با حداقل اعلام‌شده در فایل `podspec` افزونه تطبیق دهید و بیلد را دوباره اجرا کنید. شناسهٔ بسته: `app.jalasenegar.jalaseNegar`.
- `ios/Podfile` نام فریم‌ورک `sherpa-onnx` را به `SherpaOnnxC` اصلاح می‌کند؛ بدون آن لینک و embed شکست می‌خورد. بعد از ارتقای `sherpa_onnx` بررسی کنید هنوز لازم است.
- بیلد iOS به نصب «iOS platform» در Xcode نیاز دارد (`xcodebuild -downloadPlatform iOS`). در Xcode 26
  پوشهٔ `iPhoneOS.platform` و SDK داخل آن بودنشان به این معنا نیست که پلتفرم نصب شده است:
  `xcodebuild -showdestinations` و حتی آرشیو با `-destination generic/platform=iOS` تا وقتی مؤلفه
  رسماً نصب نشده با خطای «iOS is not installed» رد می‌شوند. نصب واقعی از `Xcode > Settings >
  Components` یا همین دستور انجام می‌شود.
- اگر `-downloadPlatform` روی درصدی (مثلاً `71.5%`) می‌ماند و `lsof` روی آن پروسه هیچ سوکت شبکه‌ای
  نشان نمی‌دهد، مشکل خودِ Xcode نیست: سرویس `com.apple.MobileAsset.DownloadService` (زیر
  `com.apple.mobileassetd`) که با کاربر `root` اجرا می‌شود قفل کرده است. کش `downloadDir` را
  پاک‌کردن یا اجرای دوباره کمکی نمی‌کند، چون ادامهٔ دانلود در آن سرویس نگه‌داری می‌شود. رفعش نیاز
  به دسترسی مدیر دارد (ری‌استارت `mobileassetd` یا اجرای `sudo xcodebuild -downloadPlatform iOS`).
  پوشهٔ نیمه‌کارهٔ `downloadDir/com_apple_MobileAsset_iOSSimulatorRuntime.*` هم فقط با `sudo` پاک
  می‌شود؛ فایل `AssetData/Restore/*.dmg` آن با UDRW و اندازهٔ کمتر از کل، تصویر ناقص است.

## مک

`JalaseNegar-macos-v<نسخه>.dmg` (پنجرهٔ نصب با پس‌زمینهٔ صداسنج و کشیدن به Applications؛ با `scripts/make-jalase-negar-dmg.sh`) و `…zip` شامل `Jalase-Negar.app` هستند. ساخت DMG به یک نشست دسکتاپ نیاز دارد، چون Finder چیدمان را با AppleScript می‌چیند. برنامه sandbox است و مجوز میکروفون، دوربین (اسکن QR)، شبکه و انتخاب فایل را دارد. امضای Developer ID و notarization هنوز انجام نشده است، پس مک روی دستگاه دیگر هشدار Gatekeeper می‌دهد (راست‌کلیک ← Open). ⚠ برای انتشار عمومی گواهی Developer ID لازم است.

## ویندوز

ویندوز روی مک ساخته نمی‌شود. workflow `.github/workflows/jalase-negar-windows.yml` را در GitHub Actions اجرا کنید (Run workflow، یا تگ `jalase-negar-v<نسخه>`)؛ خروجی‌ها در Artifacts هستند: نصب‌کنندهٔ `JalaseNegar-Setup-v<نسخه>.exe` (Inno Setup، اسکریپت `windows/installer/jalase_negar.iss`، با تصاویر برند) و zip پرتابل. زمان‌اجرای Visual C++ کنار برنامه بسته می‌شود.

- **اجرای دستی بدون `gh`:** اگر `gh` نصب نیست، با توکن ذخیره‌شده در `git credential` می‌توانید workflow را dispatch کنید و Artifacts را دانلود کنید (توکن را در خروجی چاپ نکنید):
  ```bash
  TOKEN=$(printf "protocol=https\nhost=github.com\n\n" | git credential fill | sed -n 's/^password=//p')
  curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" \
    -d '{"ref":"main"}' https://api.github.com/repos/aminazadi/sedasanj/actions/workflows/409186088/dispatches
  ```
  سپس شناسهٔ اجرا را از `/actions/runs` بردارید و با `/actions/runs/<id>/artifacts` شناسهٔ Artifact را پیدا کنید و فایل zip را از همان مسیر دانلود کنید.
- **نسخهٔ exe:** نسخه‌ای که برنامه در «درباره» نشان می‌دهد از `pubspec.yaml` می‌آید (`1.1.11+20`)، اما `-DAppVersion` پسوند `+20` را حذف می‌کند، پس نام نصب‌کننده `JalaseNegar-Setup-v1.1.11.exe` است. این طبیعی است.
- این workflow برای `1.1.6` تا `1.1.8` و `1.1.11` با موفقیت اجرا شده است؛ ولی ⚠ هیچ‌کدام روی ویندوز واقعی نصب و اجرا نشده است.

محدودیت‌های دسکتاپ: اسکن QR در ویندوز نیست (از فایل کانفیگ یا متن چسبانده‌شده استفاده کنید)؛ سرویس پیش‌زمینه و به‌روزرسانی خودکار فقط روی اندروید هستند؛ پایگاه داده در ویندوز با `sqflite_common_ffi` کار می‌کند.

آیکن‌ها و تصاویر نصب‌کننده با `scripts/generate-jalase-negar-icons.py` و `swift scripts/generate-jalase-negar-installer-art.swift` از هندسهٔ لوگو ساخته می‌شوند، نه از بزرگ‌کردن favicon ۶۴ پیکسلی.
