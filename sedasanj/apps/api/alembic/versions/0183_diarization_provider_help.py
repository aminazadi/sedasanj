"""Explain where speaker diarization runs, on the code's own help page.

Diarization used to be a fixed AISERVICE call read from the process environment, so the
operator's model choice never applied and no gateway could be used at all. It is now a
capability with its own provider, model and gateway credentials, shared by SedaSanj and the
Jalase-Negar app, which makes three new mistakes possible: a gateway picked with no model, a
gateway that does not expose ``/v1/audio/diarize``, and credentials that were never saved.

``meeting_diarization_failed`` already has an error article in ``0094_meetings_help_content``,
so this appends the new section there instead of starting a second article the deep link
``/help/errors/meeting_diarization_failed`` would never show.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0183_diarization_provider_help"
down_revision = "0182_ai_chain_help"
branch_labels = None
depends_on = None

SLUG = "error-meeting-diarization-failed"
CODE = "meeting_diarization_failed"

# Seeded by 0094_meetings_help_content and restored by downgrade().
ORIGINAL_TITLE = "تفکیک گوینده ناموفق بود"
ORIGINAL_QUICK_ACTION = "متن بدون گوینده قابل استفاده است."
ORIGINAL_SEVERITY = "warning"

PARAGRAPH_HTML = (
    "<h2>انتخاب مسیر تشخیص گوینده</h2>"
    "<p>تشخیص گوینده در صداسنج و بخش «تحلیل گویندگان» اپ جلسه‌نگار از یک تنظیم مشترک "
    "استفاده می‌کنند: AISERVICE، 9Router مستقیم یا Bifrost مستقیم. این تنظیم در «تنظیمات» ← "
    "«مدل‌ها و مسیرها» ← «تشخیص گویندگان» است. اگر خطای "
    '<code dir="ltr">meeting_diarization_failed</code> در اپ دیده شد، یعنی صوت به سرویس '
    "تشخیص گوینده نرسید یا آن سرویس پاسخ معتبری نداد؛ در این حالت تحلیل گویندگان متوقف "
    "می‌شود و باید همان مسیر بررسی شود.</p>"
    "<h2>علت</h2><ul>"
    "<li>یک gateway مستقیم انتخاب شده ولی مدل همان مسیر خالی است؛ درخواست پیش از ارسال "
    "متوقف می‌شود تا اعتبار و زمان هدر نرود.</li>"
    "<li>نشانی یا کلید آن gateway در برگهٔ «اتصال سرویس‌ها» ذخیره نشده یا باطل شده است.</li>"
    '<li>gateway انتخاب‌شده مسیر <code dir="ltr">/v1/audio/diarize</code> را ارائه نمی‌دهد '
    "یا حالت تشخیص گوینده روی آن فعال نیست.</li>"
    "<li>مسیر روی AISERVICE است ولی نشانی پایه یا کلید مشترک سرویس هوش مصنوعی تنظیم نشده است.</li>"
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>به «تنظیمات» ← «مدل‌ها و مسیرها» ← «تشخیص گویندگان» بروید.</li>"
    "<li>مسیر اجرا را انتخاب کنید: AISERVICE، 9Router مستقیم یا Bifrost مستقیم.</li>"
    "<li>مدل همان مسیر را از فهرست انتخاب کنید؛ برای Bifrost شناسه باید به شکل "
    '<code dir="ltr">provider/model</code> باشد.</li>'
    "<li>اگر مسیر مستقیم است، در برگهٔ «اتصال سرویس‌ها» نشانی و کلید آن gateway را ذخیره کنید "
    "و «تست اتصال» را بزنید.</li>"
    "<li>در اپ جلسه‌نگار دکمهٔ «تحلیل گویندگان» را دوباره بزنید؛ در صداسنج همان تماس را از "
    "«پردازش مجدد» اجرا کنید.</li>"
    "</ol>"
    "<h2>بررسی درستی</h2>"
    "<p>در «بررسی مسیرهای فعال»، ردیف «تشخیص گویندگان» باید بدون خطا باشد. نتیجهٔ درست "
    "قطعه‌هایی با زمان شروع، زمان پایان و شمارهٔ گوینده است؛ خروجی بدون گوینده یعنی صوت "
    "تک‌کاناله یا نبود گویندهٔ دوم در آن بازه.</p>"
    "<h2>پیشگیری</h2>"
    "<p>پیش از تغییر مسیر، یک بار با نمونهٔ کوتاه همان مسیر را آزمایش کنید؛ فهرست مدل‌ها "
    "هرگاه مسیر عوض شود دوباره خوانده می‌شود.</p>"
)

PARAGRAPH_PLAIN = (
    " انتخاب مسیر تشخیص گوینده: تشخیص گوینده در صداسنج و بخش تحلیل گویندگان اپ جلسه‌نگار از "
    "یک تنظیم مشترک استفاده می‌کنند: AISERVICE، 9Router مستقیم یا Bifrost مستقیم. این تنظیم در "
    "تنظیمات ← مدل‌ها و مسیرها ← تشخیص گویندگان است. اگر meeting_diarization_failed دیدید، "
    "مدل همان مسیر را انتخاب کنید، نشانی و کلید gateway را ذخیره و تست اتصال کنید، سپس تحلیل "
    "گویندگان را دوباره بزنید. نتیجهٔ درست قطعه‌هایی با زمان شروع و پایان و شمارهٔ گوینده است."
)

TITLE = "تشخیص گوینده انجام نشد."
QUICK_ACTION = (
    "در «تنظیمات ← مدل‌ها و مسیرها ← تشخیص گویندگان» مسیر و مدل را بررسی کنید، "
    "«تست اتصال» را بزنید و دوباره تلاش کنید."
)
SEVERITY = "error"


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
            "UPDATE help_error_codes SET title = :title, quick_action = :action, "
            "severity = :severity WHERE code = :code"
        ),
        {"title": TITLE, "action": QUICK_ACTION, "severity": SEVERITY, "code": CODE},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE help_articles SET "
            "body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') "
            "WHERE slug = :slug"
        ),
        {"html": PARAGRAPH_HTML, "plain": PARAGRAPH_PLAIN, "slug": SLUG},
    )
    bind.execute(
        sa.text(
            "UPDATE help_error_codes SET title = :title, quick_action = :action, "
            "severity = :severity WHERE code = :code"
        ),
        {
            "title": ORIGINAL_TITLE,
            "action": ORIGINAL_QUICK_ACTION,
            "severity": ORIGINAL_SEVERITY,
            "code": CODE,
        },
    )
