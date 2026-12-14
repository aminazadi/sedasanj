"""Explain that TinyASR call models run without the provider fallback list."""

# ruff: noqa: E501 - the article text is long Persian prose that does not wrap usefully

from html import escape

import sqlalchemy as sa

from alembic import op

revision = "0213_call_asr_tinyasr_help"
down_revision = "0212_asr_stream_auto_shadow"
branch_labels = None
depends_on = None

# The article body written by 0142_call_asr_model_help; no later migration touched it.
SILERO_SLUG = "call-asr-silero"
PREVIOUS = (
    "در تنظیمات مدل پنل ادمین، حالت قطعه‌بندی گفتار جلسه‌نگار را انتخاب کنید. "
    "برای آزمون یک سازمان، حالت را فقط در تنظیمات همان سازمان تغییر دهید.",
    "در همان بخش، «مدل تبدیل صدای تماس در حالت جلسه‌نگار» را انتخاب کنید. مدل‌های شنوا (Shenava) "
    "و Whisper (از جمله Whisper Persian v4 و BuzzASR) پشتیبانی می‌شوند. اگر خالی بماند، "
    "همان «مدل ASR» عمومی به‌تنهایی اجرا می‌شود؛ شنوا یا هر مدل دیگری فقط وقتی جایگزین است که "
    "خودتان در فهرست «مدل‌های جایگزین» اضافه کرده باشید.",
    "مدل انتخابی و Silero VAD را در AISERVICE نصب کنید. با Whisper هم گفتار با همان مرز‌های "
    "Silero بخش‌بندی و هر بخش جدا رونویسی می‌شود؛ مدل‌های Whisper بزرگ ممکن است روی پردازندهٔ معمولی کند باشند "
    "(سرعت‌شان را اندازه نگرفته‌ایم)، پس پیش از انتخاب برای کل سازمان‌ها، سرعت و دقت را روی چند تماس واقعی بسنجید. "
    "پروفایل تلفنی فقط زمانی به آستانه سفارشی نیاز دارد که روی نمونه تماس‌های واقعی آن را "
    "اندازه گرفته باشید.",
    "در جزئیات تماس، هویت موتور را در نسخه‌های متن بررسی کنید. "
    "برای بازگشت، مسیر استاندارد را برای همان سازمان یا کل سامانه انتخاب کنید. "
    "شناسهٔ مدل واقعی اجراشده در هویت موتور هر نسخهٔ متن ثبت می‌شود؛ اگر مدل انتخابی "
    "در دسترس نباشد و جایگزین تعریف کرده باشید، تماس به آن می‌رود.",
)
PARAGRAPHS = (
    *PREVIOUS[:3],
    PREVIOUS[3] + " برای مدل‌های TinyASR فهرست «مدل‌های جایگزین» این بخش اعمال نمی‌شود و مدل "
    "تنها اجرا می‌شود؛ برای بازگشت، مدل را صریحاً از فهرست انتخاب کنید.",
)


def _set(bind: sa.Connection, paragraphs: tuple[str, ...]) -> None:
    bind.execute(
        sa.text(
            "UPDATE help_articles SET summary = :summary, body_html = :html, "
            "body_plain = :plain WHERE slug = :slug"
        ),
        {
            "slug": SILERO_SLUG,
            "summary": paragraphs[0],
            "html": "".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraphs),
            "plain": "\n".join(paragraphs),
        },
    )


def upgrade() -> None:
    _set(op.get_bind(), PARAGRAPHS)


def downgrade() -> None:
    _set(op.get_bind(), PREVIOUS)
