"""Publish operator guidance for protected tenant database recovery."""

import sqlalchemy as sa

from alembic import context, op

revision = "0198_tenant_db_safety_help"
down_revision = "0197_pbx_recording_recovery"
branch_labels = None
depends_on = None

ARTICLES = {
    "tenant_database_maintenance": (
        "دیتابیس سازمان در حال نگهداری است",
        "پس از پایان نگهداری دوباره تلاش کنید. اگر ادامه داشت، وضعیت عملیات را در ادمین ببینید.",
    ),
    "TENANT_RESTORE_RECOVERY_REQUIRED": (
        "وضعیت دیتابیس پس از بازیابی نامشخص است",
        "شناسه و نام دیتابیس اصلی، آزمایشی و نسخهٔ قبلی را با گزارش عملیات تطبیق دهید.",
    ),
}


def upgrade() -> None:
    if context.get_x_argument(as_dictionary=True).get("target") == "tenant":
        return
    for code, (title, action) in ARTICLES.items():
        slug = f"error-{code.lower().replace('_', '-')}"
        values = {
            "code": code,
            "slug": slug,
            "title": title,
            "action": action,
            "body": (
                f'<h2>نشانه</h2><p>{title}</p><p><code dir="ltr">{code}</code></p>'
                f"<h2>رفع مشکل</h2><p>{action}</p>"
                "<h2>تأیید و پیشگیری</h2><p>نتیجهٔ اجرای بعدی را در تاریخچه بررسی کنید.</p>"
            ),
        }
        op.get_bind().execute(
            sa.text(
                "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
                "position,published_at) VALUES (:slug,:title,:action,:body,:action,'article',"
                "'published',160,now()) ON CONFLICT (slug) DO NOTHING"
            ),
            values,
        )
        op.get_bind().execute(
            sa.text(
                "INSERT INTO help_error_codes (code,article_id,source,severity,title,quick_action) "
                "SELECT :code,id,'api','error',:title,:action FROM help_articles WHERE slug=:slug "
                "ON CONFLICT (code) DO NOTHING"
            ),
            values,
        )


def downgrade() -> None:
    if context.get_x_argument(as_dictionary=True).get("target") == "tenant":
        return
    for code in ARTICLES:
        op.get_bind().execute(
            sa.text("DELETE FROM help_error_codes WHERE code=:code"), {"code": code}
        )
        op.get_bind().execute(
            sa.text("DELETE FROM help_articles WHERE slug=:slug"),
            {
                "slug": f"error-{code.lower().replace('_', '-')}",
            },
        )
