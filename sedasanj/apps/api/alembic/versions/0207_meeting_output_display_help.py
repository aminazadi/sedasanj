"""Describe the selected primary meeting output."""

import sqlalchemy as sa

from alembic import op

revision = "0207_meeting_output_display_help"
down_revision = "0206_meeting_processing_requests"
branch_labels = None
depends_on = None

SLUG = "meetings-overview"
PARAGRAPH = (
    "در جزئیات جلسه، خروجی انتخاب‌شده هنگام ضبط به‌عنوان سند اصلی نمایش داده می‌شود؛ "
    "سایر اسناد در بخش اسناد جلسه‌نگار باز می‌شوند."
)
HTML = f"<p>{PARAGRAPH}</p>"
PLAIN = f" {PARAGRAPH}"


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :html, "
            "body_plain = body_plain || :plain "
            "WHERE slug = :slug AND position(:html in body_html) = 0"
        ),
        {"slug": SLUG, "html": HTML, "plain": PLAIN},
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') WHERE slug = :slug"
        ),
        {"slug": SLUG, "html": HTML, "plain": PLAIN},
    )
