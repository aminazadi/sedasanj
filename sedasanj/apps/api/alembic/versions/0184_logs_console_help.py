"""Help for the admin log console, which reads Loki and the AI service ring buffer.

The console is diagnostic tooling: when a source is unreachable the operator must know which
setting or service to check instead of seeing a generic 503. This article backs every code the
``/v1/admin/logs`` endpoints can return.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0184_logs_console_help"
down_revision = "0183_diarization_provider_help"
branch_labels = None
depends_on = None

SLUG = "logs-console-unavailable"
TITLE = "کنسول لاگ منبع خود را پیدا نمی‌کند"
SUMMARY = (
    "صفحهٔ کنسول لاگ خطوط واقعی کانتینرهای صداسنج را از Loki و خطوط سرویس هوش مصنوعی را "
    "از بافر درون‌حافظه‌ای همان سرویس می‌خواند. اگر یکی از این دو منبع در دسترس نباشد، "
    "کد خطای مشخصی نشان داده می‌شود که مسیر رفع را می‌گوید."
)
BODY = (
    "<h2>نشانه</h2><p>در صفحهٔ «کنسول لاگ» یکی از این کدها دیده می‌شود: "
    '<code dir="ltr">logs_source_unavailable</code>، '
    '<code dir="ltr">aiservice_logs_unconfigured</code>، '
    '<code dir="ltr">aiservice_logs_unauthorized</code>، '
    '<code dir="ltr">aiservice_logs_unsupported</code> یا '
    '<code dir="ltr">aiservice_logs_unavailable</code>. کدهای '
    '<code dir="ltr">logs_source_invalid</code> و <code dir="ltr">logs_query_invalid</code> '
    "یعنی درخواست صفحه معتبر نبوده است.</p>"
    "<h2>علت</h2><p>کنسول کانتینرها را از Loki می‌خواند؛ Loki همان خطوطی را دارد که promtail از "
    'Docker دریافت می‌کند. اگر <code dir="ltr">LOKI_URL</code> تنظیم نشده باشد یا سرویس '
    '<code dir="ltr">loki</code> بالا نباشد، منبع پلتفرم خالی می‌ماند. سرویس هوش مصنوعی '
    "ممکن است روی سرور دیگری باشد؛ در آن حالت آدرس پایه و کلید مدیریتی باید در تنظیمات مدل‌ها "
    'ذخیره شده باشد و نسخهٔ سرویس باید مسیر <code dir="ltr">/api/logs</code> را داشته باشد.</p>'
    "<h2>رفع مشکل</h2><ol>"
    '<li>روی سرور، وضعیت سرویس‌ها را ببینید: <code dir="ltr">docker compose ps</code>.</li>'
    '<li>اگر <code dir="ltr">loki</code> یا <code dir="ltr">promtail</code> متوقف است، آن را '
    'با <code dir="ltr">docker compose up -d loki promtail</code> بالا بیاورید.</li>'
    '<li>مقدار <code dir="ltr">LOKI_URL</code> را در محیط سرویس API بررسی کنید؛ پیش‌فرض '
    '<code dir="ltr">http://loki:3100</code> است.</li>'
    '<li>برای منبع ریموت، آدرس پایه و کلید اصلی <code dir="ltr">ASR_API_KEY</code> را در '
    "«تنظیمات مدل‌ها» وارد کنید؛ کلیدهای صادرشده دسترسی مدیریتی ندارند.</li>"
    "<li>اگر سرویس هوش مصنوعی به‌روز نیست، آن را با نسخهٔ جدید بازراه‌اندازی کنید.</li>"
    "</ol>"
    "<h2>تأیید</h2><p>پس از رفع، دکمهٔ «بازخوانی» را بزنید؛ فهرست کانتینرها در انتخابگر منبع "
    "پر می‌شود و خطوط با زمان و سطح نمایش داده می‌شوند. دکمهٔ «تحلیل گلوگاه» هم باید گزارش "
    "کپی‌شدنی بسازد.</p>"
    '<h2>پیشگیری</h2><p>سرویس‌های <code dir="ltr">loki</code> و <code dir="ltr">promtail</code> '
    "را زیر پایش بگذارید و بازهٔ نگه‌داری را با فضای دیسک هماهنگ کنید. اگر سرویس هوش مصنوعی "
    "روی سرور دیگری است، دسترسی شبکه از API به آن آدرس را در پایش بگنجانید.</p>"
)

CODES = (
    (
        "logs_source_unavailable",
        "error",
        "مخزن لاگ یا مسیر پرس‌وجوی آن در دسترس نیست.",
        "وضعیت سرویس loki و مقدار LOKI_URL را بررسی کنید.",
    ),
    (
        "logs_source_invalid",
        "warning",
        "منبع لاگ انتخاب‌شده برای این پرس‌وجو معتبر نیست.",
        "منبع را از فهرست صفحه انتخاب کنید.",
    ),
    (
        "logs_query_invalid",
        "warning",
        "بازه یا فیلتر پرس‌وجوی لاگ معتبر نیست.",
        "بازهٔ کوتاه‌تر یا زمان شروع و پایان درست بفرستید.",
    ),
    (
        "aiservice_logs_unconfigured",
        "warning",
        "آدرس یا کلید سرویس هوش مصنوعی تنظیم نشده است.",
        "آدرس پایه و کلید اصلی را در تنظیمات مدل‌ها وارد کنید.",
    ),
    (
        "aiservice_logs_unauthorized",
        "error",
        "کلید سرویس هوش مصنوعی دسترسی مدیریتی ندارد.",
        "کلید اصلی ASR_API_KEY را در تنظیمات وارد کنید.",
    ),
    (
        "aiservice_logs_unsupported",
        "warning",
        "نسخهٔ سرویس هوش مصنوعی مسیر فهرست لاگ را ندارد.",
        "سرویس هوش مصنوعی را به نسخهٔ جدید به‌روزرسانی کنید.",
    ),
    (
        "aiservice_logs_unavailable",
        "error",
        "سرویس هوش مصنوعی پاسخ نداد یا خطا برگرداند.",
        "دسترسی شبکه و وضعیت سرویس را بررسی کنید.",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',184,now()) "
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
            {"slug": SLUG, "code": code, "severity": severity, "title": title, "action": action},
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code, *_ in CODES:
        bind.execute(sa.text("DELETE FROM help_error_codes WHERE code=:code"), {"code": code})
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
