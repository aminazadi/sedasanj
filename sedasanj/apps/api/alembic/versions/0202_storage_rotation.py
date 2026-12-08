"""Protect audio restored by an administrator from capacity rotation."""

import sqlalchemy as sa

from alembic import op

revision = "0202_storage_rotation"
down_revision = "0201_storage_reconciliation_help"
branch_labels = None
depends_on = None

ROTATION_HELP = (
    "<h2>روتیشن فضای ابری</h2><p>پرشدن ظرفیت پلن مانع ثبت و تحلیل تماس یا جلسه نمی‌شود. "
    "وقتی روتیشن فعال باشد، سامانه قدیمی‌ترین صوت‌های واجد شرایط را وارد صف حذف می‌کند. "
    "برای حفظ فایل موردنیاز، آن را پیش از حذف دانلود کنید یا ظرفیت اضافه بخرید. "
    "ماندهٔ فضا و هشدار پرشدن در منوی پنل سازمان دیده می‌شود.</p>"
)


def upgrade() -> None:
    op.add_column(
        "storage_rollouts",
        sa.Column(
            "rotation",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "storage_managed_audio",
        sa.Column(
            "rotation_exempt",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.drop_constraint("storage_rollouts_check", "storage_rollouts", type_="check")
    op.create_check_constraint(
        "storage_rollouts_check", "storage_rollouts", "retention OR rotation OR NOT delete_enabled"
    )
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :body WHERE slug = 'storage-quota'"
        ),
        {"body": ROTATION_HELP},
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :body, '') "
            "WHERE slug = 'storage-quota'"
        ),
        {"body": ROTATION_HELP},
    )
    op.execute("UPDATE storage_rollouts SET delete_enabled = false WHERE NOT retention")
    op.drop_constraint("storage_rollouts_check", "storage_rollouts", type_="check")
    op.drop_column("storage_managed_audio", "rotation_exempt")
    op.drop_column("storage_rollouts", "rotation")
    op.create_check_constraint(
        "storage_rollouts_check", "storage_rollouts", "retention OR NOT delete_enabled"
    )
