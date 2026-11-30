"""The token-failure counter the auto-disable needs, plus a help article for it.

Everything the messenger error codes themselves need already ships: `0177_messenger_bots_help`
registered all twelve, each with a Persian article. What was missing is the operational side — what
an operator does when the platform has rejected a bot's token three times in a row and the software
has switched it off on its own. That state had no article and no place to explain it, so this
migration adds one, and the counter column the disable decision reads.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0178_messenger_bot_disable_help"
down_revision = "0177_messenger_bots_help"
branch_labels = None
depends_on = None

SLUG = "messenger-bot-disabled"
TITLE = "ربات پیام‌رسان خودکار غیرفعال شد"
SUMMARY = (
    "اگر پلتفرم سه بار پشت سر هم توکن ربات را رد کند، صداسنج ربات را غیرفعال می‌کند تا ارسال‌های "
    "ناموفق تکرار نشوند. تا زمانی که توکن تازه ثبت نشود، هیچ گزارش یا پاسخی به آن ربات نمی‌رسد."
)
BODY = (
    "<h2>نشانه</h2>"
    "<p>وضعیت ربات در صفحهٔ «ربات‌های پیام‌رسان» غیرفعال است و در گزارش رخدادها یک رویداد "
    "«messenger.bot.disabled» با دلیل «messenger_bot_token_invalid» ثبت شده است. "
    "همچنین هشدار «MessengerBotAuthFailures» در پایشگر فعال است.</p>"
    "<h2>علت</h2><ul>"
    "<li>توکن ربات در BotFather پلتفرم باطل یا تغییر کرده است.</li>"
    "<li>ربات از اپ پلتفرم حذف شده و شناسهٔ آن دیگر شناخته نمی‌شود.</li>"
    "<li>توکن کامل کپی نشده باشد، مثلاً به‌جای توکن نام کاربری وارد شده باشد.</li>"
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>توکن تازه را از BotFather همان پلتفرم بگیرید.</li>"
    "<li>در صفحهٔ «ربات‌های پیام‌رسان» توکن را به‌روز کنید؛ این کار را یکی از مدیران سازمان انجام می‌دهد.</li>"
    "<li>دکمهٔ «تنظیم وبهوک» را بزنید تا آدرس تازه ثبت شود.</li>"
    "<li>با «ارسال آزمایشی» به یک گفتگوی متصل، اتصال را بسنجید.</li>"
    "</ol>"
    "<h2>بررسی</h2>"
    "<p>پس از ثبت توکن و ارسال موفق، شمارندهٔ دوباره صفر می‌شود؛ سه شکست باید پشت سر هم باشند "
    'تا ربات غیرفعال شود. <code dir="ltr">cbi_messenger_bot_disabled_total</code> دیگر افزایش '
    "نمی‌یابد و هشدار برمی‌گردد.</p>"
    "<h2>پیشگیری</h2>"
    "<p>اگر ربات را در اپ پلتفرم حذف می‌کنید، ابتدا در همین صفحه غیرفعالش کنید تا توکن باطل‌شده "
    "روی سرور باقی نماند.</p>"
)


def upgrade() -> None:
    op.execute(
        "ALTER TABLE messenger_bots "
        "ADD COLUMN IF NOT EXISTS auth_failures INTEGER NOT NULL DEFAULT 0"
    )
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:body,'article','published',178,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
    op.execute("ALTER TABLE messenger_bots DROP COLUMN IF EXISTS auth_failures")
