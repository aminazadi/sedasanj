"""Explain that a provider-verified email needs no second email code."""

from alembic import op

revision = "0209_social_verified_email_help"
down_revision = "0208_social_return_help"
branch_labels = None
depends_on = None

NOTE = (
    "اگر ایمیل شما را سرویس ورود (مثلاً گوگل) تأیید کرده باشد، "
    "در ثبت‌نام کد تأیید ایمیل دوباره پرسیده نمی‌شود؛ فقط سازمان و مسئول را کامل کنید."
)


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
