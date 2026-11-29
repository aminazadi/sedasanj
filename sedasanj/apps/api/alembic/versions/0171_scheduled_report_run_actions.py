"""Publish help for deleting and re-analysing scheduled report runs."""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0171_scheduled_report_run_actions"
down_revision = "0170_request_too_large_help"
branch_labels = None
depends_on = None

SLUG = "delete-and-reanalyze-reports"
TITLE = "حذف و تحلیل مجدد گزارش‌های زمان‌بندی‌شده"
SUMMARY = (
    "در آرشیو گزارش‌ها می‌توانید یک یا چند اجرا را حذف کنید یا همان بازه را با معیارهای "
    "فعلی گزارش دوباره تحلیل کنید."
)
BODY = (
    "<h2>حذف گزارش</h2>"
    "<p>در «گزارش‌های زمان‌بندی‌شده» به برگهٔ «آرشیو گزارش‌ها» بروید. کنار هر ردیف "
    "کادر انتخاب زده و از نوار پایین صفحه «حذف» را انتخاب کنید. برای یک گزارش تنها، "
    "کافی است آن را باز کنید و در سربرگ گزارش دکمهٔ حذف را بزنید.</p>"
    "<p>حذف، متن، نمودار و فهرست منابع همان اجرا را برای همیشه از آرشیو برمی‌دارد و "
    "قابل بازگشت نیست. تعریف زمان‌بندی و اجراهای دیگر دست‌نخورده می‌مانند.</p>"
    "<h2>تحلیل مجدد</h2>"
    "<p>دکمهٔ «تحلیل مجدد» در صفحهٔ جزئیات گزارش، همان بازهٔ زمانی اجرای قبلی را با "
    "معیارهای فعلی تعریف گزارش و حافظهٔ به‌روز سازمان دوباره بررسی می‌کند و یک اجرای "
    "تازه می‌سازد. اجرای قبلی حذف نمی‌شود.</p>"
    "<p>برای چند گزارش، در آرشیو آن‌ها را انتخاب کنید و از نوار پایین صفحه «تحلیل مجدد» "
    "را بزنید. هر اجرا جداگانه در صف پردازش قرار می‌گیرد و گزارش تازه در بالای آرشیو "
    "ظاهر می‌شود.</p>"
    "<h2>محدودیت‌ها</h2>"
    "<p>گزارشی که در صف یا در حال ساخت است حذف نمی‌شود؛ تا پایان پردازش صبر کنید. "
    "برای هر تعریف هم فقط یک اجرای فعال مجاز است، پس تا زمانی که اجرای قبلی تمام نشده "
    "تحلیل مجدد شروع نمی‌شود.</p>"
    "<p>تولید موفق گزارش تازه، مانند هر اجرای دیگر از سهمیهٔ دستیار سازمان استفاده "
    "می‌کند.</p>"
    "<h2>بررسی نتیجه</h2>"
    "<p>پس از تحلیل مجدد، برگهٔ «منابع و پوشش» را باز کنید و بازه، تعداد تماس‌های بررسی‌شده "
    "و هشدارهای پوشش را ببینید. اگر دلیل شکست گزارش تکرار شد، ابتدا تنظیمات مدل دستیار "
    "و اعتبار سازمان را بررسی کنید.</p>"
)


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',171,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )


def downgrade() -> None:
    op.get_bind().execute(sa.text("DELETE FROM help_articles WHERE slug = :slug"), {"slug": SLUG})
