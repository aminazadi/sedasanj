"""Help for the chat side of pairing: sending the code and reading the bot's answer.

The existing `messenger-bots` article is written from the operator's side (a token, a webhook, a
sender). This one is what an organization's staff member needs when the bot answers but the chat
does not become connected — including the cases that look like a broken bot but are a typo: the
code was retyped with Persian digits, the code belongs to another messenger, or the code is older
than fifteen minutes.

No new error code is introduced by this change; it documents the existing pairing codes from the
user's end of the conversation.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0187_messenger_pairing_help"
down_revision = "0186_call_recovery"
branch_labels = None
depends_on = None

SLUG = "messenger-chat-pairing"
TITLE = "اتصال گفتگوی پیام‌رسان به سازمان"
SUMMARY = (
    "برای اینکه ربات صداسنج در تلگرام، بله، روبیکا یا سروش به داده‌های سازمان پاسخ دهد، "
    "گفتگو باید با یک کد اتصال یک‌بارمصرف به سازمان وصل شود. اگر ربات پاسخ می‌دهد اما "
    "گفتگو وصل نمی‌شود، مشکل معمولاً در شکل فرستادن کد است، نه در ربات."
)
BODY = (
    "<h2>نشانه</h2>"
    "<p>ربات با پیام خوش‌آمد پاسخ می‌دهد و از شما کد اتصال می‌خواهد، اما هر بار می‌گوید "
    '<code dir="ltr">messenger_pairing_invalid</code> یا همچنان پیام «به هیچ سازمانی متصل نیست» '
    '(<code dir="ltr">messenger_not_linked</code>) را تکرار می‌کند. اگر ربات هیچ پاسخی نمی‌دهد، '
    "مشکل اتصال است نه کد؛ بخش «اگر ربات هیچ پاسخی نمی‌دهد» را ببینید.</p>"
    "<h2>علت</h2><ul>"
    "<li>کد بیش از ۱۵ دقیقه پیش ساخته شده یا قبلاً یک‌بار استفاده شده است.</li>"
    "<li>کد برای پیام‌رسان دیگری ساخته شده است؛ کد تلگرام در بله یا روبیکا کار نمی‌کند.</li>"
    "<li>کد با حروف یا رقم‌های فارسی تایپ شده است؛ کد فقط با حروف و رقم‌های انگلیسی ساخته می‌شود.</li>"
    "<li>کد به‌صورت تکه‌تکه یا همراه با متن دیگری فرستاده شده و بخشی از آن جا افتاده است.</li>"
    "<li>گفتگو گروهی است؛ اتصال فقط در گفتگوی خصوصی با ربات انجام می‌شود.</li>"
    "<li>ربات اتصال کد را می‌گیرد اما پاسخ قطع شده است؛ ارسال به پیام‌رسان نرسیده است.</li>"
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>در پنل صداسنج، صفحهٔ «ربات‌های پیام‌رسان» یا فهرست گفتگوهای متصل، دکمهٔ «ساخت کد اتصال» "
    "را بزنید و کد تازه بگیرید.</li>"
    "<li>کد را کپی کنید و در همان پیام‌رسان، در گفتگوی خصوصی با ربات، فقط همان کد را بفرستید. "
    'فرستادن <code dir="ltr">/start CODE</code> هم کار می‌کند؛ لازم نیست ترتیب خاصی رعایت شود.</li>'
    "<li>اگر خودتان کد را تایپ کرده‌اید، آن را با حروف و رقم انگلیسی بنویسید یا دوباره از پنل کپی کنید.</li>"
    "<li>اگر کد منقضی شد، دوباره کد بسازید؛ هر کد فقط یک‌بار و برای یک گفتگو معتبر است.</li>"
    "<li>اگر گفتگو گروهی است، ابتدا در گفتگوی خصوصی با ربات متصل شوید.</li>"
    "<li>اگر مدیر سامانه لینک آموزش اتصال را در تنظیمات ربات تنظیم کرده باشد، همان لینک در پیام "
    "خوش‌آمد نمایش داده می‌شود و می‌توانید آن را دنبال کنید.</li>"
    "</ol>"
    "<h2>اگر ربات هیچ پاسخی نمی‌دهد</h2>"
    "<p>این حالت دیگر مربوط به کد نیست. مدیر سامانه باید در صفحهٔ «ربات پیش‌فرض پیام‌رسان‌ها» "
    "دکمهٔ «بررسی وضعیت» را بزند؛ این بررسی نشان می‌دهد پیام‌رسان برای سازمان‌ها فعال است یا نه، "
    "توکن معتبر است یا نه، وبهوک ثبت شده است یا نه، و پیام‌رسان چه خطایی در رسیدن به سرور دیده است. "
    'برای تلگرام، اگر <code dir="ltr">MESSENGER_PROXY</code> لازم است، ابتدا مسیر پروکسی را در '
    "صفحهٔ «اتصال پیام‌رسان‌ها» آزمایش کنید. برای روبیکا، پیش از هر چیز مقدار "
    '<code dir="ltr">MESSENGER_RUBIKA_ENABLED</code> را روی سرور بررسی کنید؛ روبیکا به‌صورت '
    "پیش‌فرض خاموش است.</p>"
    "<h2>بررسی درستی</h2>"
    "<p>پس از اتصال، ربات نام سازمان را در پیام تأیید می‌آورد و گفتگو در فهرست «گفتگوهای متصل» "
    "پنل دیده می‌شود. سپس یک سؤال ساده دربارهٔ تماس‌ها بفرستید؛ اگر پاسخ آمد، اتصال کامل است.</p>"
    "<h2>پیشگیری</h2>"
    "<p>کد را بلافاصله پس از ساختن بفرستید و در گفتگوهای دیگر کپی نکنید. برای هر پیام‌رسان کد "
    "جدا بسازید. اگر چند نفر از یک سازمان به ربات پیام می‌دهند، هر گفتگو باید اتصال جداگانه "
    "داشته باشد.</p>"
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',187,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )


def downgrade() -> None:
    op.get_bind().execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
