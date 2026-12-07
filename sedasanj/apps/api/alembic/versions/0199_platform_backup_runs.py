"""Track platform backup runs and publish the operator recovery articles."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import context, op

revision = "0199_platform_backup_runs"
down_revision = "0198_tenant_db_safety_help"
branch_labels = None
depends_on = None

ARTICLES = {
    "platform_backup_destination": (
        "مقصد پشتیبان‌گیری قابل تأیید نیست",
        "میزبان، مسیر، اعتبارنامه و هویت سرور را بررسی و آزمون اتصال را تکرار کنید.",
    ),
    "platform_backup_not_ready": (
        "پیش‌نیاز اجرای بک‌آپ مرکزی آماده نیست",
        "وضعیت اجراکنندهٔ میزبان و آخرین نتیجهٔ آزمون مقصد را در تنظیمات بررسی کنید.",
    ),
    "platform_backup_capture_failed": (
        "ثبت بک‌آپ مرکزی کامل نشد",
        "گزارش اجراکننده، زمان توقف سرویس‌ها، فضای دیسک و اجزای ثبت‌شده را بررسی کنید.",
    ),
    "platform_backup_transfer_failed": (
        "ارسال یا تأیید بک‌آپ روی مقصد کامل نشد",
        "اتصال، فضای مقصد و مجوز خواندن و نوشتن را بررسی کنید و همان نسخه را دوباره بفرستید.",
    ),
    "platform_backup_drill_failed": (
        "آزمون بازیابی بک‌آپ مرکزی ناموفق بود",
        "نسخهٔ دریافتی، کلید بازیابی و گزارش محیط ایزوله را بررسی کنید.",
    ),
}


def _tenant_database() -> bool:
    return context.get_x_argument(as_dictionary=True).get("target") == "tenant"


def upgrade() -> None:
    if _tenant_database():
        return
    op.create_table(
        "platform_backup_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("policy_revision", sa.Integer(), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), unique=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True)),
        sa.Column("details", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("error_code", sa.String(48)),
        sa.Column("request_id", sa.String(64)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("kind IN ('backup','probe','drill')", name="platform_backup_kind"),
        sa.CheckConstraint(
            "status IN ('queued','capturing','local_verified','transferring','succeeded','failed')",
            name="platform_backup_status",
        ),
    )
    op.create_index(
        "ix_platform_backup_run_claim", "platform_backup_runs", ["status", "created_at"]
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON platform_backup_runs TO cbi_app")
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
    if _tenant_database():
        return
    op.get_bind().execute(
        sa.text("DELETE FROM platform_settings WHERE key = ANY(:keys)"),
        {"keys": ["platform_backup_policy", "platform_backup_host"]},
    )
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
    op.drop_table("platform_backup_runs")
