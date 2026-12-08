"""Track the cleanup policy that queued each managed audio file."""

import sqlalchemy as sa

from alembic import op

revision = "0203_storage_queue_origin"
down_revision = "0202_storage_rotation"
branch_labels = None
depends_on = None

PAUSE_HELP = (
    "<p>با خاموش‌کردن روتیشن یا نگهداشت زمان‌دار، حذف فیزیکی فایل‌های همان صف متوقف می‌شود. "
    "فایل‌های صف قدیمی با منشأ نامشخص را مدیر می‌تواند در فهرست صف بررسی کند.</p>"
)


def upgrade() -> None:
    op.add_column("storage_managed_audio", sa.Column("queued_by_rotation", sa.Boolean()))
    op.execute("""UPDATE storage_managed_audio SET queued_by_rotation = true
        WHERE queued_at IS NOT NULL AND purged_at IS NULL
          AND (due_at IS NULL OR due_at > queued_at)""")
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :body WHERE slug = 'storage-quota'"
        ),
        {"body": PAUSE_HELP},
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :body, '') "
            "WHERE slug = 'storage-quota'"
        ),
        {"body": PAUSE_HELP},
    )
    op.drop_column("storage_managed_audio", "queued_by_rotation")
