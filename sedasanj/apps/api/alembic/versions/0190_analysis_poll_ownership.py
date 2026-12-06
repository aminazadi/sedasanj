"""Fence duplicate and stale analysis poll deliveries."""

import sqlalchemy as sa

from alembic import op

revision = "0190_analysis_poll_ownership"
down_revision = "0189_voip_remediation_help"
branch_labels = None
depends_on = None

SLUG = "call-model-provider-credit"
CODES = ("asr_provider_credit", "llm_provider_credit")
TITLE = "اعتبار حساب ارائه‌دهندهٔ مدل کافی نیست"
ACTION = "مدیر سامانه اعتبار مسیر مدل را بررسی و سپس کار را دوباره اجرا کند."
BODY = (
    "<h2>نشانه و علت</h2><p>سرویس مدل درخواست را با خطای اعتبار رد کرده است. "
    "حساب ارائه‌دهندهٔ مدل و اعتبار سازمان در صداسنج جداگانه مدیریت می‌شوند.</p>"
    "<h2>رفع مشکل</h2><ol><li>در تنظیمات سامانه، از برگهٔ مدل‌ها و مسیرها "
    "ارائه‌دهنده و مدل فعال را بررسی کنید.</li><li>اعتبار حساب متصل به همان مسیر را "
    "بررسی کنید یا یک مسیر جایگزین سالم تنظیم کنید.</li><li>یک تماس را از عملیات پردازش "
    "دوباره اجرا کنید.</li></ol><h2>تأیید</h2><p>در گزارش اجرای همان تماس، "
    "موفقیت مرحله و ثبت نتیجه را بررسی کنید.</p>"
)


def upgrade() -> None:
    op.execute(
        "CREATE TABLE IF NOT EXISTS analysis_capacity_leases ("
        "job_id uuid PRIMARY KEY, tenant_id uuid NOT NULL, "
        "owner uuid NOT NULL, expires_at timestamptz NOT NULL)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_analysis_capacity_leases_expires_at "
        "ON analysis_capacity_leases (expires_at)"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON analysis_capacity_leases TO cbi_app")
    op.execute(
        "ALTER TABLE analysis_steps ADD COLUMN IF NOT EXISTS "
        "poll_generation integer NOT NULL DEFAULT 0"
    )
    bind = op.get_bind()
    values = {"slug": SLUG, "title": TITLE, "action": ACTION, "body": BODY}
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:action,:body,:action,'article','published',190,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        values,
    )
    for code in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
                "SELECT :code,'worker','error',id,:title,:action FROM help_articles "
                "WHERE slug=:slug ON CONFLICT (code) DO NOTHING"
            ),
            {**values, "code": code},
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code in CODES:
        bind.execute(
            sa.text(
                "DELETE FROM help_error_codes WHERE code=:code AND source='worker' "
                "AND article_id=(SELECT id FROM help_articles WHERE slug=:slug)"
            ),
            {"code": code, "slug": SLUG},
        )
    bind.execute(
        sa.text("DELETE FROM help_articles WHERE slug=:slug AND title=:title"),
        {"slug": SLUG, "title": TITLE},
    )
    op.execute("DROP TABLE IF EXISTS analysis_capacity_leases")
    op.execute("ALTER TABLE analysis_steps DROP COLUMN IF EXISTS poll_generation")
