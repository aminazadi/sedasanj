"""Help for requests refused because their body is larger than the allowed size."""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0170_request_too_large_help"
down_revision = "0169_webhook_inflight_claim"
branch_labels = None
depends_on = None

SLUG = "request-too-large"
TITLE = "حجم درخواست بیش از حد مجاز است"
SUMMARY = (
    "سرور پیش از پردازش، درخواست‌هایی را که بدنهٔ آن‌ها از سقف مجاز بزرگ‌تر باشد "
    "رد می‌کند تا حافظه و صف پردازش اشغال نشود."
)
BODY = (
    "<h2>نشانه</h2><p>پاسخ سرور با کد خطای "
    '<code dir="ltr">request_too_large</code> و وضعیت 413 برمی‌گردد. '
    "این خطا برای بدنه‌های JSON، فرم و متن که در حافظه خوانده می‌شوند اعمال می‌شود؛ "
    "فایل‌های بزرگ باید از مسیرهای مخصوص بارگذاری ارسال شوند.</p>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>اگر داده را در بدنهٔ JSON می‌فرستید، آن را به چند درخواست کوچک‌تر تقسیم کنید.</li>"
    "<li>برای فایل صوتی، بستهٔ ماژول یا مدل، از دکمهٔ بارگذاری همان صفحه استفاده کنید؛ "
    "این مسیرها سقف بزرگ‌تر و جداگانه دارند.</li>"
    "<li>اگر به سقف بزرگ‌تری نیاز دارید، با مدیر سامانه هماهنگ کنید تا تنظیم "
    '<code dir="ltr">MAX_JSON_BODY_BYTES</code> یا '
    '<code dir="ltr">MAX_REQUEST_BYTES</code> بازبینی شود.</li></ol>'
)

CODES = (
    (
        "request_too_large",
        "warning",
        "بدنهٔ درخواست از سقف مجاز بزرگ‌تر است.",
        "داده را کوچک‌تر کنید یا از مسیر بارگذاری فایل استفاده کنید.",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',170,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )
    for code, severity, title, action in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
                "SELECT :code,'api',:severity,id,:title,:action "
                "FROM help_articles WHERE slug=:slug ON CONFLICT (code) DO NOTHING"
            ),
            {
                "slug": SLUG,
                "code": code,
                "severity": severity,
                "title": title,
                "action": action,
            },
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code, *_ in CODES:
        bind.execute(sa.text("DELETE FROM help_error_codes WHERE code=:code"), {"code": code})
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
