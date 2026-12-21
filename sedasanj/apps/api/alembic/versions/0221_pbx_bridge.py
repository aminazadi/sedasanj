"""Document read-only PBX bridge health."""

import sqlalchemy as sa

from alembic import op

revision = "0221_pbx_bridge"
down_revision = "0220_voice_access"
branch_labels = None
depends_on = None

_BODY = (
    "آنلاین بودن یعنی ماژول در ۴۰ ثانیهٔ اخیر پاسخ معتبر داده است، نه اینکه تماس آماده است. "
    "اگر آفلاین است، اتصال شبکه، همگام‌سازی داخلی‌ها، ثبت نصب برای همین میزبان و مجوز "
    "همگام‌سازی کلید ماژول را بررسی کنید. اگر وضعیت در دسترس نیست دوباره تلاش کنید و "
    "در صورت تکرار با پشتیبانی تماس بگیرید."
)


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "INSERT INTO help_articles (slug, title, summary, body_html, body_plain, kind, "
            "status, position, published_at) VALUES ('pbx-bridge', 'اتصال زنده ماژول سانترال', "
            "'بررسی ارتباط ماژول با سامانه', :html, :body, 'article', 'published', 163, now())"
        ),
        {"html": f"<p>{_BODY}</p>", "body": _BODY},
    )
    op.execute(
        "INSERT INTO help_error_codes (code, article_id, source, severity, title, quick_action) "
        "SELECT 'SS-VOICE-0004', id, 'api', 'warning', 'وضعیت اتصال در دسترس نیست', "
        "'دوباره تلاش کنید و در صورت تکرار با پشتیبانی تماس بگیرید.' "
        "FROM help_articles WHERE slug = 'pbx-bridge'"
    )


def downgrade() -> None:
    op.execute("DELETE FROM help_error_codes WHERE code = 'SS-VOICE-0004'")
    op.execute("DELETE FROM help_articles WHERE slug = 'pbx-bridge'")
