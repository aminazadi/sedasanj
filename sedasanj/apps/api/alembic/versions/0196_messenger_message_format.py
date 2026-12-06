"""Document how messenger replies and reports fit in a single chat message."""

import sqlalchemy as sa

from alembic import op

revision = "0196_messenger_message_format"
down_revision = "0195_messenger_link_names_help"
branch_labels = None
depends_on = None

SLUG = "messenger-bots"
TITLE = "خواندن پاسخ و گزارش در پیام‌رسان"
PARAGRAPHS = (
    "پاسخ دستیار در یک پیام می‌آید. اگر پاسخ از سقف پیام‌رسان بلندتر باشد، پیام شامل "
    "بخشی از پاسخ است و متن کامل در فایل متنی پیوست قرار می‌گیرد.",
    "گزارش زمان‌بندی‌شدهٔ متنی در یک پیام همراه با لینک گزارش کامل و نمودارها می‌آید. "
    "برای خواندن ادامهٔ گزارش بلند، لینک انتهای پیام را باز کنید.",
    "اگر پیام یا پیوست به گفتگو نرسید، ابتدا ارسال آزمایشی ربات را از پنل بررسی کنید. "
    "برای دیدن متن پاسخ دستیار می‌توانید گفتگوی مربوط را در بخش دستیار صداسنج باز کنید.",
)
HTML = f"<h2>{TITLE}</h2>" + "".join(f"<p>{paragraph}</p>" for paragraph in PARAGRAPHS)
PLAIN = " " + " ".join((TITLE, *PARAGRAPHS))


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
