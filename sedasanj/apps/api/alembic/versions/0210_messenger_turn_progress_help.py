"""Progress in the chat, and what happens when messages arrive back-to-back.

A bot turn used to be silent until the answer arrived, which reads as "the assistant did nothing".
The worker now keeps one status message and rewrites it as the turn advances. And because a chat
has no "stop" button, a newer message cancels the older turn instead of queueing behind it.

No new error code is introduced: both behaviours are normal, and the help article explains what
the user sees rather than an error they hit.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0210_messenger_turn_progress_help"
down_revision = "0209_social_verified_email_help"
branch_labels = None
depends_on = None

SLUG = "messenger-assistant-progress"
TITLE = "پیشرفت پاسخ و پیام‌های پشت سر هم در ربات پیام‌رسان"
SUMMARY = (
    "ربات صداسنج در پیام‌رسان، هنگام پاسخ دادن یک پیام وضعیت نشان می‌دهد و همان را به‌روز می‌کند. "
    "اگر پیش از رسیدن پاسخ، پیام تازه‌ای بفرستید، پاسخ قبلی متوقف می‌شود و سؤال جدید بررسی می‌شود؛ "
    "این مقاله می‌گوید چه می‌بینید و چه انتظاری داشته باشید."
)
BODY = (
    "<h2>پیام وضعیت</h2>"
    "<p>وقتی سؤالی می‌فرستید، ربات یک پیام کوتاه («در حال بررسی درخواست…») می‌فرستد و همان پیام "
    "را با پیشرفت کار عوض می‌کند: تحلیل سؤال، جست‌وجو در تماس‌ها یا مکالمات، و آماده‌سازی پاسخ. "
    "برای اینکه گفتگو شلوغ نشود، در پایان همان پیام وضعیت به پاسخ نهایی تبدیل می‌شود؛ اگر پاسخ "
    "چند پیام یا همراه فایل باشد، وضعیت جدا می‌ماند و پاسخ در پیام‌های بعدی می‌آید.</p>"
    "<p>اگر پیام‌رسان ویرایش پیام را پشتیبانی نکند، ربات به‌جای ویرایش، چند پیام وضعیت کوتاه و "
    "فاصله‌دار می‌فرستد؛ این حالت فقط نمایش را تغییر می‌دهد و روی پاسخ اثری ندارد.</p>"
    "<h2>پیام‌های پشت سر هم</h2>"
    "<p>اگر پاسخ قبلی هنوز آماده نشده باشد و پیام تازه‌ای بفرستید، پیام تازه مقدم است: پاسخ قبلی "
    "متوقف می‌شود و پیام وضعیت آن به «پاسخ قبلی متوقف شد؛ سؤال جدید در حال بررسی است» تغییر "
    "می‌کند. سپس سؤال جدید بررسی و پاسخ داده می‌شود. ترتیب بر اساس زمان رسیدن پیام‌ها به سرور است، "
    "نه زمان شروع پردازش.</p>"
    "<p>اگر پاسخ قبلی پیش از رسیدن پیام جدید کامل شده باشد، همان پاسخ ارسال می‌شود و سؤال جدید "
    "جداگانه پاسخ می‌گیرد؛ چیزی که دیگر وجود ندارد قطع نمی‌شود.</p>"
    "<h2>چه انتظاری داشته باشیم</h2>"
    "<ul>"
    "<li>قطع پاسخ فوری نیست: گام در حال اجرا (مثلاً یک جست‌وجو یا تولید پاسخ) تا پایان همان گام "
    "ادامه دارد و پس از آن متوقف می‌شود.</li>"
    "<li>هر پیام جدیدی که برسد، پیام‌های قبلیِ هنوز در حال بررسی را کنار می‌گذارد؛ لازم نیست "
    "منتظر بمانید.</li>"
    "<li>پاسخ‌های کوتاه معمولاً در همان پیام وضعیت می‌آیند؛ پاسخ‌های بلند یا دارای فایل، پیام "
    "جداگانه دارند.</li>"
    "</ul>"
    "<h2>اگر ربات متوقف به نظر می‌رسد</h2>"
    "<p>اگر پیام وضعیت مدتی طولانی تغییر نکرد، ممکن است گام فعلی زمان‌بر باشد (تحلیل تماس یا "
    "جست‌وجو در متن‌های بلند). چند لحظه صبر کنید. اگر باز هم پیشرفتی نبود، سؤال را دوباره بفرستید؛ "
    "پیام تازه، پیام قبلی را کنار می‌گذارد و کار از نو شروع می‌شود. اگر ربات هیچ پاسخی نمی‌دهد، "
    "اتصال را از مقالهٔ «اتصال گفتگوی پیام‌رسان به سازمان» بررسی کنید.</p>"
)


def upgrade() -> None:
    op.execute(
        "ALTER TABLE messenger_updates DROP CONSTRAINT IF EXISTS messenger_updates_status_check"
    )
    op.execute(
        "ALTER TABLE messenger_updates ADD CONSTRAINT messenger_updates_status_check "
        "CHECK (status IN ('processing','answered','ignored','failed','cancelled'))"
    )
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',210,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )


def downgrade() -> None:
    op.execute("UPDATE messenger_updates SET status = 'ignored' WHERE status = 'cancelled'")
    op.execute(
        "ALTER TABLE messenger_updates DROP CONSTRAINT IF EXISTS messenger_updates_status_check"
    )
    op.execute(
        "ALTER TABLE messenger_updates ADD CONSTRAINT messenger_updates_status_check "
        "CHECK (status IN ('processing','answered','ignored','failed'))"
    )
    op.get_bind().execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
