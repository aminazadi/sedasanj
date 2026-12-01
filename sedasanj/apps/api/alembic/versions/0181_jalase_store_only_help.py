"""Explain why a store build refuses the bank payment page.

Bazaar and Myket only accept purchases made through their own payment channel, so the store
builds never open a bank gateway. The server refuses such a request with
``payment_store_only``; this appends the reason and the next step to the existing store-purchase
article instead of starting a second, nearly identical one.
"""

import sqlalchemy as sa

from alembic import op

revision = "0181_jalase_store_only_help"
down_revision = "0180_meeting_diarize_help"
branch_labels = None
depends_on = None

SLUG = "jalase-negar-store-purchase"
CODE = "payment_store_only"

PARAGRAPH_HTML = (
    "<h2>پرداخت فقط از فروشگاه</h2>"
    "<p>در نسخه‌ای که از کافه‌بازار یا مایکت نصب شده است، خرید و تمدید فقط از طریق همان "
    "فروشگاه انجام می‌شود و درگاه بانکی در برنامه باز نمی‌شود؛ قوانین هر دو فروشگاه کانال "
    "پرداخت دیگری را نمی‌پذیرند. اگر پیام "
    '<code dir="ltr">payment_store_only</code> دیدید، یعنی درخواست پرداخت از یک صفحهٔ قدیمی '
    "ارسال شده است.</p>"
    "<p>برای ادامه، به «پلن و مصرف» بروید، دکمهٔ «خرید» یا «تمدید یک ماه» را بزنید و پرداخت را "
    "در پنجرهٔ خود فروشگاه کامل کنید.</p>"
)

PARAGRAPH_PLAIN = (
    " در نسخه‌ای که از کافه‌بازار یا مایکت نصب شده است، خرید و تمدید فقط از طریق همان فروشگاه "
    "انجام می‌شود. اگر پیام payment_store_only دیدید، از صفحهٔ «پلن و مصرف» دوباره خرید کنید "
    "و پرداخت را در پنجرهٔ خود فروشگاه کامل کنید."
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE help_articles SET "
            "body_html = body_html || :html, "
            "body_plain = body_plain || :plain "
            "WHERE slug = :slug"
        ),
        {"html": PARAGRAPH_HTML, "plain": PARAGRAPH_PLAIN, "slug": SLUG},
    )
    bind.execute(
        sa.text(
            "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
            "SELECT :code,'api','error',id,'پرداخت از این صفحه در نسخهٔ فروشگاه انجام نمی‌شود.',"
            "'از صفحهٔ «پلن و مصرف» خرید یا تمدید را دوباره شروع کنید؛ پرداخت در پنجرهٔ "
            "فروشگاه انجام می‌شود.' "
            "FROM help_articles WHERE slug = :slug ON CONFLICT (code) DO NOTHING"
        ),
        {"code": CODE, "slug": SLUG},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM help_error_codes WHERE code = :code"), {"code": CODE})
    bind.execute(
        sa.text(
            "UPDATE help_articles SET "
            "body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') "
            "WHERE slug = :slug"
        ),
        {"html": PARAGRAPH_HTML, "plain": PARAGRAPH_PLAIN, "slug": SLUG},
    )
