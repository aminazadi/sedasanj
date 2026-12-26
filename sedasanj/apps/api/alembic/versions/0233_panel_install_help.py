"""Publish client panel installation help."""

import sqlalchemy as sa

from alembic import context, op

revision = "0233_panel_install_help"
down_revision = "0232_voice_media_help"
branch_labels = None
depends_on = None

_VALUES = {
    "code": "panel_install_failed",
    "slug": "panel-install",
    "title": "چطور صداسنج را روی گوشی یا رایانه نصب کنم؟",
    "action": "پنل را در مرورگر اصلی دستگاه باز کنید و از منوی پنل «نصب صداسنج» را بزنید.",
    "body": (
        "<h2>نشانه</h2><p>پنجرهٔ نصب باز نمی‌شود یا دکمهٔ نصب را نمی‌بینید.</p>"
        "<h2>علت</h2><p>ممکن است برنامه قبلاً نصب شده باشد یا مرورگر نصب مستقیم را ارائه نکند.</p>"
        "<h2>روش نصب</h2><ol><li>آدرس امن پنل را خارج از مرورگر پیام‌رسان باز کنید.</li>"
        "<li>در رایانه یا اندروید، از منوی پنل «نصب صداسنج» را بزنید و نصب را تأیید کنید. "
        "اگر دکمه فعال نیست، گزینهٔ نصب را در منوی مرورگر بررسی کنید.</li>"
        "<li>در آیفون و آیپد، از منوی اشتراک‌گذاری Safari گزینهٔ Add to Home Screen را "
        "انتخاب کنید. در صورت نمایش، Open as Web App را فعال کنید و Add را بزنید.</li></ol>"
        "<h2>تأیید نصب</h2><p>صداسنج را از آیکون برنامه باز کنید و در صورت نیاز وارد شوید.</p>"
        "<h2>پیشگیری</h2><p>پیش از نصب دوباره، فهرست برنامه‌ها را بررسی کنید. "
        "برای استفاده از پنل به اینترنت نیاز دارید.</p>"
    ),
}


def upgrade() -> None:
    if context.get_x_argument(as_dictionary=True).get("target") == "tenant":
        return
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) VALUES (:slug,:title,:action,:body,:action,'article',"
            "'published',163,now()) ON CONFLICT (slug) DO NOTHING"
        ),
        _VALUES,
    )
    bind.execute(
        sa.text(
            "INSERT INTO help_error_codes (code,article_id,source,severity,title,quick_action) "
            "SELECT :code,id,'api','warning',:title,:action FROM help_articles WHERE slug=:slug "
            "ON CONFLICT (code) DO NOTHING"
        ),
        _VALUES,
    )


def downgrade() -> None:
    if context.get_x_argument(as_dictionary=True).get("target") == "tenant":
        return
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM help_error_codes WHERE code=:code AND article_id IN "
            "(SELECT id FROM help_articles WHERE slug=:slug)"
        ),
        _VALUES,
    )
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), _VALUES)
