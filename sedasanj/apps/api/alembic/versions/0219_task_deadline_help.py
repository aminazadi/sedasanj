"""Explain default task deadlines and rescheduling."""

import sqlalchemy as sa

from alembic import op

revision = "0219_task_deadline_help"
down_revision = "0218_export_center_help"
branch_labels = None
depends_on = None

OLD = "امروز شامل کارهای ناتمام بدون موعد و سررسیدشده است."
NEW = (
    "مهلت پیش‌فرض کارهای دستی و خودکار، حتی کارهای قبلی بدون موعد، پایان روز ایجاد کار است. "
    "برای تغییر مهلت، کار را باز کنید، تاریخ «موعد» را تغییر دهید و ذخیره کنید. "
    "پاک کردن تاریخ، مهلت پیش‌فرض را برمی‌گرداند. «امروز» فقط کارهای ناتمام با موعد امروز را "
    "نشان می‌دهد. از روز بعد از موعد، کار ناتمام در «عقب‌افتاده» دیده می‌شود."
)


def _replace(old: str, new: str) -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :old, :new), "
            "body_plain = replace(body_plain, :old, :new) WHERE slug = 'task-workspace-guide'"
        ),
        {"old": old, "new": new},
    )


def upgrade() -> None:
    _replace(OLD, NEW)


def downgrade() -> None:
    _replace(NEW, OLD)
