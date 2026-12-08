"""Persist requested meeting output and publish meeting recovery guidance."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0206_meeting_processing_requests"
down_revision = "0205_social_auth"
branch_labels = None
depends_on = None

SLUG = "meeting-send-recovery"
CODE = "meeting_audio_upgrade_required"
TITLE = "بازیابی ارسال و پردازش جلسه"
ACTION = "جلسه‌نگار را به‌روز کنید و متن جلسه را از دستگاه اصلی دوباره بفرستید."
BODY = (
    "<h2>علائم و علت</h2><p>نسخهٔ قدیمی فقط صدا می‌فرستد یا پردازش بعد از قطع ارتباط "
    "متوقف شده است. این کار به متن ذخیره‌شده روی دستگاه نیاز دارد.</p>"
    "<h2>رفع مشکل</h2><p>از ضبط نسخهٔ پشتیبان بگیرید. برنامه را به‌روز کنید، با همان "
    "حساب و سازمان وارد شوید و از جزئیات جلسه ارسال یا تلاش مجدد را بزنید.</p>"
    "<h2>تأیید و پیشگیری</h2><p>نام سازمان و نوع خروجی را بررسی کنید. اگر متن آماده "
    "است ولی صدا در پنل در دسترس نیست، فایل محلی را نگه دارید.</p>"
)


def upgrade() -> None:
    op.add_column("meetings", sa.Column("output_type_version", sa.Integer(), nullable=True))
    op.add_column("meetings", sa.Column("minutes_requested_version", sa.Integer(), nullable=True))
    op.add_column("meetings", sa.Column("audio_error_code", sa.Text(), nullable=True))
    op.create_table(
        "meeting_send_cancellations",
        sa.Column(
            "tenant_id",
            postgresql.UUID(),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("client_meeting_id", postgresql.UUID(), primary_key=True),
        sa.Column(
            "owner_user_id",
            postgresql.UUID(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON meeting_send_cancellations TO cbi_app")
    op.execute("ALTER TABLE meeting_send_cancellations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE meeting_send_cancellations FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY meeting_send_cancellations_tenant ON meeting_send_cancellations
        USING (
            tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid
            OR current_setting('app.staff', true) = 'on'
        )
    """)
    bind = op.get_bind()
    values = {"slug": SLUG, "code": CODE, "title": TITLE, "action": ACTION, "body": BODY}
    bind.execute(
        sa.text("""INSERT INTO help_articles
            (slug, title, summary, body_html, body_plain, kind, status, published_at)
            VALUES (:slug, :title, :action, :body, :action, 'error', 'published', now())
            ON CONFLICT (slug) DO NOTHING"""),
        values,
    )
    bind.execute(
        sa.text("""INSERT INTO help_error_codes
            (code, article_id, severity, title, quick_action, source)
            SELECT :code, id, 'error', :title, :action, 'api' FROM help_articles WHERE slug = :slug
            ON CONFLICT (code) DO NOTHING"""),
        values,
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM help_error_codes WHERE code = :code"), {"code": CODE})
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug = :slug"), {"slug": SLUG})
    op.drop_table("meeting_send_cancellations")
    op.drop_column("meetings", "audio_error_code")
    op.drop_column("meetings", "minutes_requested_version")
    op.drop_column("meetings", "output_type_version")
