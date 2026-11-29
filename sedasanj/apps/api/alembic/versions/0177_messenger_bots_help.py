"""Help for connecting a messenger bot and pairing a chat.

One article, because the codes it covers are the ones an operator meets in the same five minutes:
the token is wrong, the webhook will not register, the chat is not paired, or the send fails. The
article walks that order, which is also the order the panel asks for them.

`messenger_send_timeout` gets its own paragraph deliberately: the state after it is *unknown*, and
telling an operator "it failed" would invite a retry that can deliver the report twice.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0177_messenger_bots_help"
down_revision = "0176_messenger_proxy_help"
branch_labels = None
depends_on = None

SLUG = "messenger-bots"
TITLE = "اتصال ربات پیام‌رسان و اتصال گفتگو در صداسنج"
SUMMARY = (
    "برای ارسال گزارش به تلگرام، بله، روبیکا یا سروش و برای گفتگو با دستیار از داخل پیام‌رسان، "
    "ابتدا باید یک ربات به سازمان متصل شود و سپس گفتگوی مقصد با یک کد یک‌بارمصرف به سازمان وصل شود."
)
BODY = (
    "<h2>نشانه</h2>"
    '<p>خطای <code dir="ltr">messenger_bot_token_invalid</code> یعنی پلتفرم توکن ربات را نپذیرفت. '
    '<code dir="ltr">messenger_provider_unreachable</code> یعنی توکن پذیرفته شد اما سرور نتوانست به '
    "پلتفرم برسد. "
    '<code dir="ltr">messenger_pairing_invalid</code> یعنی کد اتصال نامعتبر، منقضی یا قبلاً مصرف شده است. '
    '<code dir="ltr">messenger_not_linked</code> یعنی این گفتگو هنوز به سازمان متصل نشده است. '
    '<code dir="ltr">messenger_chat_unreachable</code> یعنی گفتگو متصل است اما ربات دیگر اجازهٔ '
    "نوشتن در آن را ندارد. "
    '<code dir="ltr">messenger_file_too_large</code> یعنی فایل گزارش از سقف پیام‌رسان بزرگ‌تر است. '
    '<code dir="ltr">messenger_send_failed</code> یعنی پیام‌رسان درخواست را رد کرد و دلیلش در دستهٔ '
    "موارد بالا نبود. "
    '<code dir="ltr">messenger_webhook_secret_invalid</code> یعنی درخواست وبهوک از منبع معتبر نیامده '
    'و <code dir="ltr">messenger_update_invalid</code> یعنی پیام دریافتی قابل پردازش نبود. '
    '<code dir="ltr">messenger_platform_unsupported</code> یعنی این پیام‌رسان در این نسخهٔ صداسنج '
    "فعال نیست.</p>"
    "<h2>علت</h2><ul>"
    "<li>توکن ربات با توکن کاربر یا توکن یک ربات حذف‌شده اشتباه گرفته شده باشد.</li>"
    "<li>ربات از گفتگو حذف شده یا کاربر آن را مسدود کرده باشد.</li>"
    "<li>گزارش PDF از سقف حجم فایل پیام‌رسان بزرگ‌تر شده باشد.</li>"
    "<li>پیام‌رسان به‌خاطر ارسال‌های پیاپی، موقتاً درخواست‌ها را محدود کرده باشد "
    '(<code dir="ltr">messenger_rate_limited</code>).</li>'
    "<li>ربات قبلاً در سازمان دیگری ثبت شده باشد؛ هر ربات در هر لحظه فقط به یک سازمان تعلق دارد.</li>"
    "<li>کد اتصال بیش از ۱۵ دقیقه پیش ساخته شده یا یک‌بار استفاده شده باشد.</li>"
    "<li>کد برای پیام‌رسان دیگری ساخته شده باشد؛ کد تلگرام در بله کار نمی‌کند.</li>"
    "<li>برای تلگرام، پروکسی تنظیم نشده یا کار نمی‌کند.</li>"
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>در صفحهٔ «ربات‌های پیام‌رسان» پیام‌رسان را انتخاب کنید و توکن ربات را از BotFather همان "
    "پیام‌رسان بگیرید و وارد کنید. صداسنج پیش از ذخیره با پلتفرم بررسی می‌کند که توکن درست است.</li>"
    "<li>اگر پیام «این ربات قبلاً در سازمان دیگری ثبت شده است» دیدید، برای این سازمان یک ربات تازه "
    "بسازید؛ نمی‌توان ربات یک سازمان را به سازمان دیگر منتقل کرد.</li>"
    '<li>دکمهٔ «تنظیم وبهوک» را بزنید. اگر <code dir="ltr">PUBLIC_BASE_URL</code> در تنظیمات سرور '
    "خالی باشد، این مرحله انجام نمی‌شود؛ ابتدا آن را تنظیم کنید.</li>"
    "<li>دکمهٔ «ساخت کد اتصال» را بزنید، کد را کپی کنید و در همان پیام‌رسان به ربات بفرستید: "
    '<code dir="ltr">/start CODE</code></li>'
    "<li>اگر کد منقضی شد، کد تازه بسازید؛ هر کد فقط یک‌بار و برای یک گفتگو معتبر است.</li>"
    "<li>برای تلگرام، پیش از هر چیز مسیر پروکسی را در تنظیمات مدیر آزمایش کنید.</li>"
    "</ol>"
    "<h2>بررسی درستی</h2>"
    "<p>پس از اتصال، گفتگو در فهرست «گفتگوهای متصل» دیده می‌شود و با دکمهٔ «ارسال آزمایشی» یک پیام "
    "به آن می‌رسد. اگر ارسال آزمایشی موفق شد، مسیر توکن، پروکسی و گفتگو درست است.</p>"
    "<h2>خطای زمان اتمام</h2>"
    '<p>خطای <code dir="ltr">messenger_send_timeout</code> با بقیه فرق دارد: درخواست ارسال شده اما '
    "پاسخ نرسیده است، پس وضعیت ارسال نامعلوم است و معلوم نیست پیام رسیده یا نه. "
    "این حالت به‌طور خودکار تکرار نمی‌شود، چون "
    "تلگرام و بله کلید یکتاسازی درخواست ندارند و تکرار می‌تواند همان گزارش را دوبار بفرستد. "
    "وضعیت را در گفتگو بررسی کنید و اگر پیام نرسیده بود، از دکمهٔ «ارسال مجدد» استفاده کنید.</p>"
    "<h2>پیشگیری</h2>"
    "<p>برای هر سازمان ربات اختصاصی بسازید تا قطع یک ربات به بقیه آسیب نزند. توکن ربات را در "
    "گفتگو یا تیکت ننویسید؛ صداسنج پس از ذخیره فقط چهار کاراکتر آخر آن را نشان می‌دهد. "
    "هنگام تغییر توکن، همیشه پیش از حذف توکن قدیمی توکن جدید را ذخیره کنید.</p>"
)

CODES = (
    (
        "messenger_bot_token_invalid",
        "error",
        "توکن ربات پذیرفته نشد.",
        "توکن ربات را از BotFather همان پیام‌رسان دوباره بگیرید و در صفحهٔ «ربات‌های پیام‌رسان» ذخیره کنید.",
    ),
    (
        "messenger_chat_unreachable",
        "error",
        "ربات به این گفتگو دسترسی ندارد.",
        "ربات را به گفتگو اضافه یا از حالت مسدود خارج کنید، سپس ارسال آزمایشی را تکرار کنید.",
    ),
    (
        "messenger_not_linked",
        "warning",
        "این گفتگو به سازمان متصل نیست.",
        "در صفحهٔ «ربات‌های پیام‌رسان» کد اتصال بسازید و آن را به ربات بفرستید.",
    ),
    (
        "messenger_pairing_invalid",
        "warning",
        "کد اتصال نامعتبر یا منقضی است.",
        "کد تازه بسازید و آن را در همان پیام‌رسان و در همان ۱۵ دقیقه به ربات بفرستید.",
    ),
    (
        "messenger_file_too_large",
        "warning",
        "حجم فایل از حد مجاز پیام‌رسان بیشتر است.",
        "قالب خروجی را به «خلاصهٔ متنی» تغییر دهید یا گزارش را با بازهٔ کوتاه‌تری بسازید.",
    ),
    (
        "messenger_rate_limited",
        "warning",
        "پیام‌رسان موقتاً ارسال‌های پیاپی را محدود کرده است.",
        "چند دقیقه صبر کنید؛ ارسال خودکار در زمان اعلام‌شده توسط پیام‌رسان تکرار می‌شود.",
    ),
    (
        "messenger_provider_unreachable",
        "error",
        "اتصال به پیام‌رسان برقرار نشد.",
        "پروکسی و دسترسی شبکهٔ سرور به این پیام‌رسان را بررسی کنید و دوباره تلاش کنید.",
    ),
    (
        "messenger_send_timeout",
        "error",
        "پاسخ پیام‌رسان نرسید و وضعیت ارسال نامعلوم است.",
        "گفتگو را بررسی کنید؛ اگر پیام نرسیده بود از «ارسال مجدد» استفاده کنید، وگرنه کاری لازم نیست.",
    ),
    (
        "messenger_send_failed",
        "error",
        "پیام‌رسان ارسال را نپذیرفت.",
        "تنظیمات ربات و گفتگو را بررسی کنید و ارسال آزمایشی را تکرار کنید.",
    ),
    (
        "messenger_update_invalid",
        "warning",
        "پیامی از سمت پیام‌رسان قابل پردازش نبود.",
        "اگر تکرار شد، نوع پیام را در گفتگو بررسی کنید؛ پیام متنی معمولی پشتیبانی می‌شود.",
    ),
    (
        "messenger_webhook_secret_invalid",
        "error",
        "درخواست وبهوک از منبع معتبر نیامده است.",
        "دکمهٔ «تنظیم وبهوک» را دوباره بزنید تا کلید تازه ساخته و ثبت شود.",
    ),
    (
        "messenger_platform_unsupported",
        "warning",
        "این پیام‌رسان در این نسخهٔ صداسنج فعال نیست.",
        "یکی از پیام‌رسان‌های فهرست را انتخاب کنید یا با پشتیبانی برای فعال‌سازی تماس بگیرید.",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',177,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )
    for code, severity, title, action in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
                "SELECT :code,'api',:severity,id,:title,:action "
                "FROM help_articles WHERE slug=:slug ON CONFLICT (code) DO NOTHING"
            ),
            {
                "slug": SLUG,
                "code": code,
                "severity": severity,
                "title": title,
                "action": action,
            },
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code, *_ in CODES:
        bind.execute(sa.text("DELETE FROM help_error_codes WHERE code=:code"), {"code": code})
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
