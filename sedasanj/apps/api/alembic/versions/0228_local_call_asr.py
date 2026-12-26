"""Allow local ASR snapshots and document incoming-call configuration."""

import sqlalchemy as sa

from alembic import op

revision = "0228_local_call_asr"
down_revision = "0227_contact_summary_scope"
branch_labels = None
depends_on = None

_TABLES = ("jobs", "asr_transcript_revisions")
_REMOTE = "'aiservice','ninerouter_direct','bifrost_direct','openai_direct','deepseek_direct'"
_HELP = (
    "در تنظیمات پردازش صوت و تماس، برای تبدیل صوت گزینهٔ محلی (TinyASR) را انتخاب کنید. "
    "اگر رونویسی انجام نشد، بستهٔ مدل و کتابخانهٔ موتور را روی پردازشگر بررسی کنید. "
    "با یک تماس آزمایشی شناسهٔ مدل نسخهٔ متن را کنترل کنید. در این حالت جایگزین شبکه اجرا نمی‌شود. "
    "در خلاصهٔ مخاطب تماس ورودی، مدل، ترتیب مسیرها، تعداد تماس‌ها، سقف متن، یادداشت و پیگیری را "
    "تنظیم کنید. اگر خلاصه ظاهر نشد، فعال بودن آن و دسترسی اپراتور و مسیر مدل را بررسی کنید."
)


def _replace(providers: str) -> None:
    for table in _TABLES:
        name = f"{table}_ai_provider_check"
        op.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {name}")
        op.execute(
            f"ALTER TABLE {table} ADD CONSTRAINT {name} CHECK (ai_provider IN ({providers}))"
        )


def upgrade() -> None:
    _replace(_REMOTE + ",'local'")
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :html, "
            "body_plain = body_plain || :plain WHERE slug = 'call-asr-silero'"
        ),
        {"html": f"<p>{_HELP}</p>", "plain": " " + _HELP},
    )


def downgrade() -> None:
    for table in _TABLES:
        op.execute(f"UPDATE {table} SET ai_provider = 'aiservice' WHERE ai_provider = 'local'")
    op.execute(
        "UPDATE platform_settings SET value = 'aiservice' "
        "WHERE key = 'asr_ai_provider' AND value = 'local'"
    )
    _replace(_REMOTE)
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') WHERE slug = 'call-asr-silero'"
        ),
        {"html": f"<p>{_HELP}</p>", "plain": " " + _HELP},
    )
