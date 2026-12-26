"""Explain operator score eligibility and review."""

import sqlalchemy as sa

from alembic import context, op

revision = "0231_operator_score_help"
down_revision = "0230_tenant_db_capacity_help"
branch_labels = None
depends_on = None

_VALUES = {
    "code": "operator_score_unavailable",
    "slug": "operator-score-unavailable",
    "title": "چرا امتیاز عملکرد اپراتور ثبت نشده است؟",
    "action": "نوع تماس، داخلی پاسخ‌دهنده، اتصال اپراتور و متن مکالمه را بررسی کنید.",
    "body": (
        "<h2>نشانه</h2><p>تحلیل تماس آماده است ولی امتیاز کل دیده نمی‌شود.</p>"
        "<h2>علت</h2><p>تماس داخلی یا بی‌پاسخ، انتساب مبهم و متن خالی قابل ارزیابی نیستند. "
        "اگر برای یک معیار شواهد کافی نباشد، فقط معیارهای تأییدشده نمایش داده می‌شوند.</p>"
        "<h2>رفع مشکل</h2><ol><li>داخلی و متن تماس را بررسی کنید.</li>"
        "<li>در بخش داخلی‌ها، حساب اپراتور را برای تماس‌های بعدی متصل کنید.</li>"
        "<li>پس از اصلاح متن یا انتساب، تحلیل تماس را دوباره اجرا کنید.</li></ol>"
        "<h2>تأیید</h2><p>در جزئیات تماس امتیاز کل را بررسی کنید. امتیاز داخلی بدون حساب "
        "در رتبه شخصی محاسبه نمی‌شود.</p>"
        "<h2>پیشگیری</h2><p>بعد از تغییر اپراتور، اتصال داخلی را بازبینی کنید.</p>"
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
            "'published',161,now()) ON CONFLICT (slug) DO NOTHING"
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
