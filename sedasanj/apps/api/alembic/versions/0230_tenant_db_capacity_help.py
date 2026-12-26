"""Publish help for temporary tenant database unavailability."""

import sqlalchemy as sa

from alembic import context, op

revision = "0230_tenant_db_capacity_help"
down_revision = "0229_tinyasr_worker_help"
branch_labels = None
depends_on = None

_VALUES = {
    "code": "database_unavailable",
    "slug": "tenant-database-capacity",
    "title": "دیتابیس سازمان موقتاً در دسترس نیست",
    "action": "چند لحظه صبر کنید و دوباره تلاش کنید. اگر تکرار شد زمان خطا را به پشتیبانی بدهید.",
    "body": (
        '<h2>نشانه</h2><p>درخواست با کد <code dir="ltr">database_unavailable</code> '
        "متوقف می‌شود یا یک کار پس‌زمینه به نوبت بعد منتقل می‌شود.</p>"
        "<h2>علت</h2><p>برنامه در مهلت تعیین‌شده نتوانسته به دیتابیس سازمان دسترسی پیدا کند. "
        "علت می‌تواند تکمیل ظرفیت اتصال یا قطع موقت ارتباط با دیتابیس باشد.</p>"
        "<h2>رفع مشکل</h2><ol><li>چند لحظه صبر کنید و درخواست را دوباره اجرا کنید.</li>"
        "<li>اگر خطا تکرار شد، زمان و کد آن را به پشتیبانی بدهید. پشتیبانی مدت تراکنش‌ها "
        "و وضعیت اتصال دیتابیس سازمان را در همان بازه بررسی کند.</li></ol>"
        "<h2>تأیید</h2><p>پاسخ هوشیار و ثبت مصرف پردازش را پس از رفع خطا بررسی کنید.</p>"
        "<h2>پیشگیری</h2><p>تراکنش‌های طولانی را قبل از تغییر سقف اتصال "
        "یا زمان انتظار بررسی کنید.</p>"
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
