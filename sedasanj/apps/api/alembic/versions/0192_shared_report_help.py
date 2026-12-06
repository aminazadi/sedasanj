"""Publish help for links to shared scheduled reports."""

import sqlalchemy as sa

from alembic import op

revision = "0192_shared_report_help"
down_revision = "0191_call_audio_streaming_help"
branch_labels = None
depends_on = None

CODE = "scheduled_report_link_unavailable"
SLUG = "error-scheduled-report-link-unavailable"
TITLE = "باز کردن لینک گزارش زمان‌بندی‌شده"
ACTION = "لینک کامل را در پیام باز کنید و اگر باز نشد از فرستنده کمک بگیرید."
BODY = (
    "<h2>مشاهدهٔ گزارش</h2>"
    "<p>لینک انتهای پیام ربات یا پیامک را باز کنید. متن، نمودارها، پوشش داده و معیارهای "
    "گزارش بدون ورود قابل مشاهده‌اند. می‌توانید گزارش را چاپ یا به صورت PDF ذخیره کنید.</p>"
    "<h2>رفع مشکل لینک</h2>"
    "<p>اگر گزارش در دسترس نیست، لینک کامل را از همان پیام باز کنید. حذف گزارش از آرشیو "
    "دسترسی به آن را قطع می‌کند. از فرستنده بخواهید وجود گزارش را بررسی کند.</p>"
    "<h2>تنظیم پیامک</h2>"
    "<p>در سامانهٔ پیامک، دامنهٔ پنل کاربران را در قالب تأییدشده ثابت بنویسید و نشانی را "
    'به این شکل قرار دهید <code dir="ltr">'
    "https://app.example.com/report#PART1#.#PART2#.#PART3#</code>. "
    "سپس سه پارامتر را در قالب آماده‌شدن گزارش زمان‌بندی‌شده در پنل مدیریت نگاشت کنید "
    "و ارسال پیامک به مدیران را در تنظیمات همان گزارش فعال کنید.</p>"
    "<h2>بررسی و اشتراک‌گذاری</h2>"
    "<p>پس از آماده‌شدن یک گزارش، لینک را در پنجرهٔ ناشناس باز کنید و متن و نمودارها را "
    "بررسی کنید. هرکس لینک کامل را داشته باشد می‌تواند گزارش را بخواند؛ "
    "آن را فقط برای گیرندگان موردنظر بفرستید.</p>"
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles "
            "(slug, title, summary, body_html, body_plain, kind, status, published_at) "
            "VALUES (:slug, :title, :action, :body, :action, 'error', 'published', now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "action": ACTION, "body": BODY},
    )
    bind.execute(
        sa.text(
            "INSERT INTO help_error_codes "
            "(code, article_id, source, severity, title, quick_action) "
            "SELECT :code, id, 'api', 'warning', :title, :action FROM help_articles "
            "WHERE slug = :slug ON CONFLICT (code) DO NOTHING"
        ),
        {"code": CODE, "slug": SLUG, "title": TITLE, "action": ACTION},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM help_error_codes WHERE code = :code AND article_id = "
            "(SELECT id FROM help_articles WHERE slug = :slug AND body_html = :body)"
        ),
        {"code": CODE, "slug": SLUG, "body": BODY},
    )
    bind.execute(
        sa.text("DELETE FROM help_articles WHERE slug = :slug AND body_html = :body"),
        {"slug": SLUG, "body": BODY},
    )
