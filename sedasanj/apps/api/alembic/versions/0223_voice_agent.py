"""Document browser voice agent activation and control failures."""

import html
import re

import sqlalchemy as sa

from alembic import op

revision = "0223_voice_agent"
down_revision = "0222_voice_presence"
branch_labels = None
depends_on = None

_BODY = (
    "این خطا یعنی پنل نتوانست عامل تماس مرورگر را نصب یا کنترل کند؛ شماره داخلی یا ترانک "
    "به‌تنهایی مشکل نیست.\n"
    "۱. روی سرور FreePBX با کاربر root دوباره فعال‌سازی را اجرا کنید: "
    "sudo bash /var/www/html/admin/modules/recuploader/activate.sh\n"
    "۲. مجوز sudo کاربر asterisk را برای دستورهای دقیق پنل بررسی کنید: sudo -l -U asterisk\n"
    "۳. وجود رانتایم امضاشده و مناسب سیستم‌عامل و پردازنده (برای انتشار فعلی Debian 12 روی "
    "x86_64) و فایل‌های /etc/sedasanj-voice و /opt/sedasanj-voice را بررسی کنید. این فایل‌ها "
    "را دستی ویرایش نکنید.\n"
    "۴. وضعیت سرویس را ببینید: systemctl status sedasanj-voice-agent.service و "
    "journalctl -u sedasanj-voice-agent.service -n 50\n"
    "۵. اگر عامل تماس دستی نصب شده است، آن را جدا مدیریت کنید؛ نصب خودکار آن را جایگزین نمی‌کند. "
    "مالکیت فایل پیکربندی باید root باشد و دسترسی گروه و دیگران نداشته باشد.\n"
    "پس از رفع علت دوباره «فعال‌سازی تماس» را بزنید و با یک تماس داخلی و یک تماس خروجی "
    "آزمایش کنید. اگر وضعیت «Gateway registered» شد ولی تماس برقرار نشد، ثبت ترانک، مسیر "
    "خروجی و مجوز داخلی را بررسی کنید. هیچ رمز یا فایل .env را با پشتیبانی به اشتراک نگذارید."
)


def upgrade() -> None:
    body = re.sub(
        r"[A-Za-z0-9./:=_-]+[A-Za-z0-9]", r'<bdi dir="ltr">\g<0></bdi>', html.escape(_BODY)
    )
    op.get_bind().execute(
        sa.text(
            "INSERT INTO help_articles (slug, title, summary, body_html, body_plain, kind, "
            "status, position, published_at) VALUES ('voice-agent', 'راه‌اندازی عامل تماس مرورگر', "
            "'رفع خطای نصب یا کنترل عامل تماس', :html, :body, 'article', 'published', 165, now())"
        ),
        {"html": "<p>" + body.replace("\n", "</p><p>") + "</p>", "body": _BODY},
    )
    op.execute(
        "INSERT INTO help_error_codes (code, article_id, source, severity, title, quick_action) "
        "SELECT 'SS-VOICE-0007', id, 'module', 'error', 'نصب یا کنترل عامل تماس ناموفق بود', "
        "'فعال‌سازی را با دسترسی root دوباره اجرا کنید و sudo، رانتایم امضاشده و سرویس را "
        "بررسی کنید.' FROM help_articles WHERE slug = 'voice-agent'"
    )


def downgrade() -> None:
    op.execute("DELETE FROM help_error_codes WHERE code = 'SS-VOICE-0007'")
    op.execute("DELETE FROM help_articles WHERE slug = 'voice-agent'")
