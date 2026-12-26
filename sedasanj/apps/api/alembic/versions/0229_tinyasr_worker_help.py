"""Map the local TinyASR runtime error to call transcription help."""

import sqlalchemy as sa

from alembic import op

revision = "0229_tinyasr_worker_help"
down_revision = "0228_local_call_asr"
branch_labels = None
depends_on = None

_TEXT = (
    "خطای ASR-TINYASR-0001 یعنی پردازشگر تماس نتوانسته موتور یا مدل محلی را بارگذاری کند. "
    "۱. پوشهٔ aiservice را کنار sedasanj از همان نسخه دریافت کنید. "
    "۲. در پوشهٔ sedasanj با دسترسی به GitHub و مخازن بسته‌ها، scripts/deploy.sh را اجرا کنید. "
    "مدل tinyasr-en-fa-v1 و تشخیص گفتار Silero هنگام ساخت پردازشگر دریافت و بررسی می‌شوند. "
    "۳. پس از استقرار، یک تماس را دوباره پردازش و شناسهٔ مدل را در نسخهٔ متن بررسی کنید. "
    "برای پیشگیری، همیشه هر دو پوشه را با هم به‌روز کنید."
)
_PARAMS = {
    "slug": "call-asr-silero",
    "code": "ASR-TINYASR-0001",
    "plain": " " + _TEXT,
    "html": f"<p>{_TEXT}</p>",
}


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :html, "
            "body_plain = body_plain || :plain WHERE slug = :slug"
        ),
        _PARAMS,
    )
    bind.execute(
        sa.text("""
            INSERT INTO help_error_codes (code, article_id, severity, title, quick_action, source)
            SELECT :code, id, 'error', 'موتور محلی تبدیل صوت در دسترس نیست',
                   'پردازشگر تماس را با بستهٔ کامل مدل دوباره بسازید.', 'worker'
            FROM help_articles WHERE slug = :slug ON CONFLICT (code) DO NOTHING
        """),
        _PARAMS,
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM help_error_codes WHERE code = :code AND source = 'worker' "
            "AND article_id IN (SELECT id FROM help_articles WHERE slug = :slug)"
        ),
        _PARAMS,
    )
    bind.execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') WHERE slug = :slug"
        ),
        _PARAMS,
    )
