import 'package:flutter/material.dart';

enum TourStep {
  welcome(
    '/',
    Icons.mic_none,
    'به جلسه‌نگار خوش آمدید',
    'در چند قدم یاد می‌گیرید چطور جلسه‌ای را ضبط کنید، متن آن را روی گوشی '
        'ببینید و برای ساخت صورت‌جلسه به صداسنج بفرستید. برای پیش‌رفتن روی '
        'بخش مشخص‌شده یا «مرحلهٔ بعد» بزنید.',
  ),
  models(
    '/settings',
    Icons.download_outlined,
    'مدل‌های رونویسی را نصب کنید',
    'تا نصب نشوند، بالای فهرست جلسات یا در تب «مدل‌ها»ی تنظیمات این صفحه '
        'را باز می‌کنید. روی «شروع» بزنید؛ همهٔ موارد لازم یک‌جا دانلود، '
        'نصب و فعال می‌شوند تا رونویسی فارسی روی گوشی و بدون اینترنت انجام شود.',
  ),
  setup(
    '/record',
    Icons.checklist_outlined,
    'حاضران و نوع خروجی را مشخص کنید',
    'پیش از ضبط می‌توانید در این کارت حاضران جلسه و نوع خروجی درخواستی '
        '(مثل «صورت جلسه عمومی») را مشخص کنید؛ هر دو اختیاری‌اند.',
    panelAtTop: true,
  ),
  recording(
    '/record',
    Icons.mic_none,
    'اولین جلسه را ضبط کنید',
    'روی دکمهٔ لوزی «شروع ضبط» بزنید و در صورت درخواست، دسترسی میکروفون را '
        'بدهید. بعد از شمارش معکوس و بوق پایانی صحبت کنید. می‌توانید ضبط را '
        'موقتاً متوقف یا ادامه دهید و در پایان روی «پایان و ذخیره» بزنید.',
    panelAtTop: true,
  ),
  live(
    '/record',
    Icons.closed_caption_outlined,
    'متن زنده را هنگام ضبط ببینید',
    'اگر مدل‌های رونویسی نصب باشند، همین که ضبط را شروع کنید، متن زنده '
        'بدون نیاز به روشن کردن چیزی در صفحهٔ ضبط ظاهر می‌شود و با هر مکث '
        'به‌روز می‌شود؛ این متن همراه جلسه ذخیره خواهد شد. اگر مدل‌ها نصب '
        'نباشند، به‌جایش راهنمای نصب از بخش «مدل‌ها» را می‌بینید.',
  ),
  microphone(
    '/record',
    Icons.mic_external_on_outlined,
    'میکروفون‌ها به‌طور خودکار مدیریت می‌شوند',
    'نیازی به انتخاب دستی میکروفون نیست: همهٔ میکروفون‌های متصل (ازجمله '
        'گیرنده‌های USB) به‌طور خودکار با هم ترکیب می‌شوند. در حین ضبط، '
        'برای هر ورودی می‌توانید از دکمه‌های پایین صفحه آن را بی‌صدا کنید یا '
        'صاحبش را مشخص کنید. برای بهترین کیفیت از میکروفون‌های یقه‌ای باکیفیت '
        'مانند RØDE، BOYA و هالی‌لند (Holyland) استفاده کنید و آن را نزدیک '
        'دهان کسی که صحبت می‌کند ببندید؛ نرم‌افزار صدای قوی‌تر را در اولویت '
        'می‌گذارد.',
  ),
  meetings(
    '/',
    Icons.folder_open_outlined,
    'جلسه‌های ذخیره‌شده را مرور کنید',
    'از تب «جلسات» با نام، تاریخ یا فیلتر وضعیت، جلسهٔ موردنظر را پیدا کنید. '
        'در جزئیات جلسه می‌توانید صدا را پخش کنید و متن را بخوانید یا کپی کنید. '
        'برای تغییر عنوان، منوی سه‌نقطهٔ جلسه را باز کنید.',
    panelAtTop: true,
  ),
  connection(
    '/account',
    Icons.qr_code_scanner,
    'به پنل صداسنج وصل شوید',
    'راهنمای اتصال به صداسنج:\n'
        '۱. در پنل صداسنج وارد «تنظیمات حساب ← اتصال‌ها» شوید.\n'
        '۲. بخش «اتصال اپ جلسه‌نگار» را باز کنید تا QR نمایش داده شود.\n'
        '۳. در همین صفحه QR را اسکن کنید یا فایل یا متن تنظیمات اتصال را '
        'وارد کنید.\n'
        '۴. وضعیت بالای کارت باید «متصل» شود.\n'
        'ضبط و رونویسی روی گوشی بدون اتصال هم کار می‌کند.',
  ),
  upload(
    '/settings',
    Icons.cloud_upload_outlined,
    'ارسال و ساخت صورت‌جلسه',
    'پس از اتصال، در تب «ضبط و ارسال» همین صفحه، سوییچ «ارسال جلسه» را '
        'برای ضبط‌های بعدی تنظیم کنید. در جلسه‌های دارای متن، صدا برای '
        'پخش و متن برای ساخت صورت‌جلسه ارسال می‌شود. پیشرفت ارسال را در '
        'فهرست جلسه‌ها و صورت‌جلسه را در پنل صداسنج ببینید.',
  ),
  done(
    '/',
    Icons.check,
    'برای ضبط آماده‌اید',
    'اگر می‌خواهید جلسه را به متن تبدیل کنید، ابتدا مدل‌ها را دانلود کنید. '
        'هر زمان خواستید، «راهنمای تعاملی» را از تب «راهنما» در نوار پایین '
        'دوباره باز کنید.',
  );

  const TourStep(
    this.path,
    this.icon,
    this.title,
    this.body, {
    this.panelAtTop = false,
  });

  final String path;
  final IconData icon;
  final String title;
  final String body;
  final bool panelAtTop;

  static TourStep? fromUri(Uri uri) {
    final name = uri.queryParameters['tour'];
    for (final step in values) {
      if (step.name == name && step.path == uri.path) return step;
    }
    return null;
  }

  /// Whether a URI is a step of the guided tour.
  ///
  /// The router consults this before applying redirects that assume an
  /// ordinary visit — the tour deliberately lands a signed-out first-run user
  /// on screens such as `/account` just to explain them.
  static bool isTourLocation(Uri uri) => uri.queryParameters.containsKey('tour');

  String location({bool fromSettings = false}) => Uri(
    path: path,
    queryParameters: {'tour': name, if (fromSettings) 'from': 'settings'},
  ).toString();
}
