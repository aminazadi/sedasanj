"""Explain that social sign-in returns to the app page automatically."""

from alembic import op

revision = "0208_social_return_help"
down_revision = "0207_meeting_output_display_help"
branch_labels = None
depends_on = None

NOTE = "پس از تأیید در سرویس، به همان صفحهٔ سایت برمی‌گردید و ادامهٔ ورود همان‌جا نمایش داده می‌شود."


def upgrade() -> None:
    op.execute(
        "UPDATE help_articles SET "
        f"body_html = '<p>{NOTE}</p>' || body_html, "
        f"body_plain = '{NOTE}' || body_plain "
        "WHERE slug = 'social-auth'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE help_articles SET "
        f"body_html = replace(body_html, '<p>{NOTE}</p>', ''), "
        f"body_plain = replace(body_plain, '{NOTE}', '') "
        "WHERE slug = 'social-auth'"
    )
