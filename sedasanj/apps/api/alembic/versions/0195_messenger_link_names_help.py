"""Document linked account names in messenger settings and scheduled reports."""

import sqlalchemy as sa

from alembic import op

revision = "0195_messenger_link_names_help"
down_revision = "0194_dashboard_summary_help"
branch_labels = None
depends_on = None

SLUG = "messenger-chat-pairing"
TITLE = "شناسایی گفتگو و گیرندهٔ گزارش"
PARAGRAPHS = (
    "در تب «گفتگوهای متصل» در تنظیمات ربات‌های پیام‌رسان، نام نمایشی حساب صداسنجِ متصل به "
    "هر گفتگو کنار عنوان گفتگو، در صورت وجود، و شناسهٔ پوشیدهٔ آن نمایش داده می‌شود.",
    "هنگام ایجاد یا ویرایش گزارش زمان‌بندی‌شده، همین اطلاعات در بخش «ارسال به پیام‌رسان» "
    "نمایش داده می‌شود تا بتوانید گفتگوی مقصد را پیدا کنید.",
    "اگر نام کاربر خالی است، از کاربر بخواهید نام نمایشی خود را در پروفایل صداسنج ثبت کند. "
    "برای شناسایی گفتگو می‌توانید از عنوان یا بخش قابل مشاهدهٔ شناسه هم استفاده کنید.",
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
