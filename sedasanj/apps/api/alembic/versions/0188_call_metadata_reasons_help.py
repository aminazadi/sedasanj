"""Help for calls whose parties never resolve (module 1.5.8 reasons and recovery)."""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0188_call_metadata_reasons_help"
down_revision = "0187_messenger_pairing_help"
branch_labels = None
depends_on = None

SLUG = "call-metadata-missing"
OLD_SUMMARY = (
    "ضبط تماس ساخته شده اما شمارهٔ تماس‌گیرنده یا مقصد آن از dialplan و CDR خوانده نشده "
    "و سرور تماس را رد می‌کند."
)
NEW_SUMMARY = (
    "ضبط تماس ساخته شده اما شماره‌های تماس‌گیرنده یا مقصد مشخص نشده و تماس به پنل ارسال نمی‌شود."
)
OLD_CAUSE = (
    '<h2>علت</h2><p>در برخی مسیرهای FreePBX مقدار <code dir="ltr">CDR(dnid)</code> یا '
    '<code dir="ltr">CDR(dst)</code> هنگام اجرای hook یک برچسب dialplan است (مثلاً '
    '<code dir="ltr">recordcheck</code>)، نه شماره. ماژول این برچسب را به‌عنوان مقصد ارسال '
    "نمی‌کند؛ به‌جای آن تلاش می‌کند داخلی پاسخ‌دهنده یا شمارهٔ واقعی را از CDR بخواند. "
    "اگر ردیف CDR دیر نهایی شود یا دسترسی CDR برقرار نباشد، شماره‌ها موقتاً نامشخص می‌مانند و "
    'API درخواست را با <code dir="ltr">422</code> رد می‌کند.</p>'
)
NEW_CAUSE = (
    OLD_CAUSE + '<p>در نسخهٔ ماژول 1.5.8 به بالا، خط لاگ <code dir="ltr">SS-QUE-1004</code> یا '
    '<code dir="ltr">SS-QUE-1003</code> مقدار <code dir="ltr">reason=</code> هم دارد که نشان '
    "می‌دهد چرا شماره‌ها مشخص نشده‌اند:</p><ul>"
    '<li><code dir="ltr">no_direction</code> — جهت تماس (ورودی، خروجی یا داخلی) در فراداده و در '
    "نام فایل نیست؛ بدون جهت، ماژول سراغ CDR نمی‌رود. فایل‌های "
    '<code dir="ltr">stereo_src-...</code> این حالت را دارند.</li>'
    '<li><code dir="ltr">no_cdr_row</code> — جدول CDR برای این تماس هیچ ردیفی ندارد: CDR خاموش، '
    "پاک‌شده یا تماس هیچ‌گاه پاسخ داده نشده.</li>"
    '<li><code dir="ltr">cdr_has_no_numbers</code> — ردیف CDR هست اما هیچ ردیف پاسخ‌داده‌شده‌ای '
    "شمارهٔ لازم را ندارد، یا پاسخ‌دهنده‌ها تناقض دارند و ماژول حدس نمی‌زند.</li></ul>"
)
OLD_FIX = "<h2>رفع مشکل</h2><ol><li>ماژول را به نسخهٔ 1.5.6 یا بالاتر ارتقا دهید.</li>"
NEW_FIX = (
    "<h2>رفع مشکل</h2><ol>"
    "<li>ماژول را به نسخهٔ 1.5.8 یا بالاتر ارتقا دهید؛ نسخهٔ 1.5.8 شناسه‌های داخلی بیش از "
    '۸ رقم و کانال‌های <code dir="ltr">DAHDI</code> را هم از CDR می‌خواند.</li>'
)


def _article() -> tuple[str, str] | None:
    row = (
        op.get_bind()
        .execute(
            sa.text("SELECT summary, body_html FROM help_articles WHERE slug = :slug"),
            {"slug": SLUG},
        )
        .first()
    )
    if row is None:
        return None
    return row[0], row[1]


def _set(summary: str, new_body: str, old_body: str) -> None:
    op.get_bind().execute(
        sa.text("UPDATE help_articles SET summary = :summary WHERE slug = :slug"),
        {"slug": SLUG, "summary": summary},
    )
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = :body WHERE slug = :slug AND body_html = :old"
        ),
        {"slug": SLUG, "body": new_body, "old": old_body},
    )


def upgrade() -> None:
    article = _article()
    if article is None:
        return
    old_body = article[1]
    new_body = old_body.replace(OLD_CAUSE, NEW_CAUSE).replace(OLD_FIX, NEW_FIX)
    _set(NEW_SUMMARY, new_body, old_body)


def downgrade() -> None:
    article = _article()
    if article is None:
        return
    new_body = article[1]
    old_body = new_body.replace(NEW_CAUSE, OLD_CAUSE).replace(NEW_FIX, OLD_FIX)
    _set(OLD_SUMMARY, old_body, new_body)
