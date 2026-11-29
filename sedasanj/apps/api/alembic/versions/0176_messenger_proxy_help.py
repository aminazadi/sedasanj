"""Help for the messenger proxy: why Telegram needs one, and what to check when it fails.

The two codes differ in what they tell an operator to fix — a rejected setting versus a proxy that
will not carry traffic — so the article separates them rather than offering one generic paragraph.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0176_messenger_proxy_help"
down_revision = "0175_messenger_tables"
branch_labels = None
depends_on = None

SLUG = "messenger-proxy"
TITLE = "تنظیم پروکسی برای اتصال به پیام‌رسان‌ها"
SUMMARY = (
    "در ایران دسترسی به تلگرام معمولاً فقط از طریق پروکسی ممکن است. سرور صداسنج از پروکسی "
    "SOCKS5 تعریف‌شده در تنظیمات مدیر استفاده می‌کند و اگر پروکسی درست تنظیم نشده باشد، "
    "ارسال گزارش و گفتگو با دستیار به تلگرام انجام نمی‌شود."
)
BODY = (
    "<h2>نشانه</h2>"
    '<p>خطای <code dir="ltr">messenger_proxy_invalid</code> یعنی تنظیمات پروکسی ناقص یا نامعتبر است '
    "و ذخیره یا آزمایش اتصال پذیرفته نشد. "
    '<code dir="ltr">messenger_proxy_unreachable</code> یعنی تنظیمات ذخیره شده، اما اتصال به '
    "سرور پروکسی برقرار نشد.</p>"
    "<h2>علت</h2><ul>"
    '<li>آدرس پروکسی با <code dir="ltr">http://</code> یا <code dir="ltr">https://</code> وارد شده باشد؛ آدرس باید فقط نام میزبان باشد.</li>'
    "<li>پورت خالی یا خارج از بازهٔ ۱ تا ۶۵۵۳۵ باشد.</li>"
    "<li>پروکسی خراب، خاموش، یا از شبکهٔ سرور صداسنج در دسترس نباشد.</li>"
    "<li>نام کاربری یا رمز پروکسی اشتباه باشد.</li>"
    "<li>مسیر مدت‌ها پاسخی نگرفته باشد؛ پروکسی روی مسیر خروجی سرور فیلتر شده است.</li>"
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>در صفحهٔ «اتصال پیام‌رسان‌ها» مسیر تلگرام را باز کنید و نوع پروکسی را روی "
    '<code dir="ltr">socks5</code> بگذارید؛ این حالت نام دامنه را در خود پروکسی حل می‌کند و '
    "برای شبکهٔ فیلترشده مناسب‌تر است.</li>"
    '<li>آدرس را بدون پیشوند پروتکل وارد کنید (مثلاً <code dir="ltr">proxy.example.com</code>) '
    'و پورت را کامل بنویسید (پیش‌فرض <code dir="ltr">1080</code>).</li>'
    "<li>اگر پروکسی رمز دارد، نام کاربری و رمز را وارد کنید. رمز ذخیره می‌شود و دیگر نمایش داده "
    "نمی‌شود؛ برای تغییر آن باید مقدار جدید بنویسید.</li>"
    "<li>دکمهٔ «تست اتصال» را بزنید و نتیجه را بخوانید. پاسخ «اتصال برقرار است» یعنی مسیر سالم است.</li>"
    "<li>اگر تست ناموفق بود، پروکسی را روی رایانهٔ دیگری با همان آدرس آزمایش کنید و از در دسترس "
    "بودن سرور پروکسی مطمئن شوید.</li>"
    "<li>اگر بله، روبیکا یا سروش به‌صورت مستقیم در دسترس‌اند، مسیر «بله، روبیکا و سروش» را "
    "غیرفعال بگذارید تا ترافیک آن‌ها از پروکسی عبور نکند.</li>"
    "</ol>"
    "<h2>بررسی درستی</h2>"
    "<p>پس از ذخیره، همان مسیر باید نشان «فعال» بگیرد و تست اتصال با زمان پاسخ (میلی‌ثانیه) "
    "موفق شود. سپس یک ارسال آزمایشی به یک گفتگوی متصل انجام دهید.</p>"
    "<h2>پیشگیری</h2>"
    "<p>آزمایش اتصال را بعد از هر تغییر در شبکه یا سرور پروکسی تکرار کنید. اعتبارنامهٔ پروکسی را "
    "با نام کاربری و رمز مخصوص همین سرویس بسازید تا در صورت لو رفتن، فقط همین مسیر قطع شود.</p>"
)

CODES = (
    (
        "messenger_proxy_invalid",
        "warning",
        "تنظیمات پروکسی ناقص یا نامعتبر است.",
        "آدرس، پورت و نوع پروکسی را در صفحهٔ «اتصال پیام‌رسان‌ها» اصلاح کنید و دوباره ذخیره کنید.",
    ),
    (
        "messenger_proxy_unreachable",
        "error",
        "اتصال به سرور پروکسی برقرار نشد.",
        "در دسترس بودن سرور پروکسی و صحت نام کاربری و رمز را بررسی کنید، بعد تست اتصال را تکرار کنید.",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',176,now()) "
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
