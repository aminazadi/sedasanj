"""Document live extension states and local AMI troubleshooting."""

import html
import re

import sqlalchemy as sa

from alembic import op

revision = "0222_voice_presence"
down_revision = "0221_pbx_bridge"
branch_labels = None
depends_on = None

_BODY = (
    "مدیر سازمان فقط وضعیت داخلی‌های فعال و همگام‌شده با مجوز تماس را می‌بیند. "
    "با قطع ارتباط یا گذشت ۴۵ ثانیه بدون دریافت وضعیت، نبود داده به معنی آزاد بودن داخلی نیست. "
    "برای SS-VOICE-0005 دوباره تلاش کنید و در صورت تکرار با پشتیبانی تماس بگیرید. "
    "برای SS-AMI-1001 یا نبود وضعیت در حال اتصال ماژول، این موارد را بررسی کنید:\n"
    "۱. حساب اختصاصی محلی AMI روی 127.0.0.1:5038 و تنظیمات آن در "
    "/etc/sedasanj-ami.ini را بررسی کنید. مالک و گروه فایل باید root:asterisk و سطح دسترسی "
    "آن 0640 باشد. رمز را به اشتراک نگذارید.\n"
    "۲. مجوزهای read=call و write=reporting و تعریف راهنمای داخلی‌ها (hints) در ext-local "
    "را بررسی کنید. دسترسی شبکه را به میزبان محلی محدود نگه دارید.\n"
    "۳. پس از همگام‌سازی و فعال‌سازی تماس، تغییر وضعیت داخلی را در پنل بررسی کنید."
)


def upgrade() -> None:
    body = re.sub(
        r"[A-Za-z0-9./:=_-]+[A-Za-z0-9]", r'<bdi dir="ltr">\g<0></bdi>', html.escape(_BODY)
    )
    op.get_bind().execute(
        sa.text(
            "INSERT INTO help_articles (slug, title, summary, body_html, body_plain, kind, "
            "status, position, published_at) VALUES ('voice-presence', 'وضعیت زنده داخلی‌ها', "
            "'رفع اشکال ارتباط محلی سانترال', :html, :body, 'article', 'published', 164, now())"
        ),
        {"html": "<p>" + body.replace("\n", "</p><p>") + "</p>", "body": _BODY},
    )
    op.execute(
        "INSERT INTO help_error_codes (code, article_id, source, severity, title, quick_action) "
        "SELECT 'SS-VOICE-0005', id, 'api', 'warning', 'وضعیت داخلی‌ها در دسترس نیست', "
        "'دوباره تلاش کنید و در صورت تکرار با پشتیبانی تماس بگیرید.' "
        "FROM help_articles WHERE slug = 'voice-presence' UNION ALL "
        "SELECT 'SS-AMI-1001', id, 'module', 'warning', 'ارتباط محلی سانترال در دسترس نیست', "
        "'حساب محلی، مجوزها و تنظیمات راهنمای داخلی‌ها را بررسی کنید.' "
        "FROM help_articles WHERE slug = 'voice-presence'"
    )


def downgrade() -> None:
    op.execute("DELETE FROM help_error_codes WHERE code IN ('SS-VOICE-0005', 'SS-AMI-1001')")
    op.execute("DELETE FROM help_articles WHERE slug = 'voice-presence'")
