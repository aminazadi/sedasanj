"""Help for server-side speaker diarization of a personal meeting.

The three codes answer different questions — the diarizer is not configured, it was reached but
refused, and the meeting has no audio to send — so one article covers the path end to end instead
of three near-identical paragraphs.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0180_meeting_diarize_help"
down_revision = "0179_jalase_org_tab_help"
branch_labels = None
depends_on = None

SLUG = "meetings-server-diarization"
TITLE = "تشخیص گوینده روی سرور برای جلسه"
SUMMARY = (
    "در جلسهٔ شخصی، دکمهٔ «تشخیص گوینده با سرور» صدای جلسه را به سرویس تحلیل صداسنج "
    "می‌فرستد تا گوینده‌ها روی سرور جدا شوند. اگر این سرویس تنظیم نشده یا صدا آماده نباشد، "
    "همین مسیر با یکی از سه کد زیر پاسخ می‌دهد."
)
BODY = (
    "<h2>نشانه</h2>"
    '<p><code dir="ltr">aiservice_unavailable</code> یعنی نشانی یا کلید سرویس تحلیل تنظیم نشده '
    "یا در دسترس نیست. "
    '<code dir="ltr">aiservice_diarize_failed</code> یعنی درخواست رسید اما سرویس آن را نپذیرفت. '
    '<code dir="ltr">meeting_audio_missing</code> یعنی صدای این جلسه روی سرور پیدا نشد.</p>'
    "<h2>علت</h2><ul>"
    "<li>نشانی سرویس تحلیل یا کلید آن خالی است، یا کلید باطل شده است.</li>"
    "<li>سرور سرویس تحلیل خاموش است یا از شبکهٔ سرور صداسنج در دسترس نیست.</li>"
    "<li>قطعه‌های صوتی جلسه هنوز کامل آپلود نشده‌اند یا جلسه فقط متنی است.</li>"
    "<li>سرویس تحلیل فایل صوتی را رد کرد (قالب نامعتبر یا حجم بیش از حد).</li>"
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>در تنظیمات مدیر، نشانی و کلید سرویس تحلیل را بررسی کنید؛ هر دو باید پر و معتبر باشند.</li>"
    '<li>در همان صفحه دکمهٔ آزمایش اتصال را بزنید؛ پاسخ <code dir="ltr">200</code> یعنی مسیر سالم است.</li>'
    "<li>اگر جلسه در حال آپلود است، تا رسیدن وضعیت «آماده» صبر کنید و بعد دوباره امتحان کنید.</li>"
    "<li>اگر جلسه فقط متن دارد، این دکمه کاربردی ندارد؛ متن را ویرایش کنید.</li>"
    "<li>اگر سرویس فایل را رد کرد، قالب صدای جلسه را بررسی کنید؛ WAV تک‌کانالهٔ ۱۶ کیلوهرتز "
    "پذیرفته می‌شود.</li>"
    "</ol>"
    "<h2>بررسی درستی</h2>"
    "<p>پس از ارسال، پاسخ شامل شناسهٔ کار و نشانی وضعیت است. با پیگیری همان نشانی وضعیت "
    '<code dir="ltr">succeeded</code> و فهرست بخش‌ها (segments) گوینده‌ها را نشان می‌دهد.</p>'
    "<h2>پیشگیری</h2>"
    "<p>سرویس تحلیل را با سلامت‌سنج همان سرور پایش کنید تا قطعی آن پیش از استفاده دیده شود. "
    "کلید سرویس را فقط برای همین سامانه بسازید.</p>"
)

CODES = (
    (
        "aiservice_unavailable",
        "error",
        "سرویس تشخیص گوینده تنظیم نشده یا در دسترس نیست.",
        "نشانی و کلید سرویس تحلیل را در تنظیمات مدیر بررسی کنید و دوباره تلاش کنید.",
    ),
    (
        "aiservice_diarize_failed",
        "error",
        "سرویس تشخیص گوینده درخواست را نپذیرفت.",
        "وضعیت سرویس تحلیل و قالب فایل صوتی جلسه را بررسی کنید و دوباره تلاش کنید.",
    ),
    (
        "meeting_audio_missing",
        "warning",
        "فایل صوتی جلسه پیدا نشد.",
        "کامل شدن آپلود قطعه‌های صوتی جلسه را بررسی کنید و دوباره تلاش کنید.",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',180,now()) "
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
