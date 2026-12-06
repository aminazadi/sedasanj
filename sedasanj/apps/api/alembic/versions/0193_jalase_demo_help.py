"""Explain how to open the interactive Jalase Negar demo before installing."""

import sqlalchemy as sa

from alembic import op

revision = "0193_jalase_demo_help"
down_revision = "0192_shared_report_help"
branch_labels = None
depends_on = None

SLUG = "jalase-negar-android-install"
TITLE = "امتحان کردن جلسه‌نگار پیش از نصب"
STEPS = (
    "در بخش اپلیکیشن صفحهٔ اصلی صداسنج، روی تصویر گوشی یا دکمهٔ "
    "«دموی جلسه‌نگار را امتحان کنید» بزنید.",
    "از صفحهٔ آماده‌سازی، «شروع ضبط» و سپس «پایان و ذخیره» را بزنید تا صورت‌جلسهٔ نمونه را ببینید.",
    "دمو با داده‌های نمونه اجرا می‌شود و صدا ضبط نمی‌کند. برای خروج «بازگشت به پیش‌نمایش» را بزنید.",
)
HTML = f"<h2>{TITLE}</h2><ol>" + "".join(f"<li>{step}</li>" for step in STEPS) + "</ol>"
PLAIN = " " + " ".join((TITLE, *STEPS))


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
