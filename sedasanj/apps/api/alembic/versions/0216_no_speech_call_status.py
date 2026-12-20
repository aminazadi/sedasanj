"""Give calls whose recording has no speech their own terminal status.

`no_speech` is a finished, non-error outcome: the ASR job still fails with
`asr_no_speech`, but the call is no longer shown as `failed_terminal` to operators.
"""

from html import escape

import sqlalchemy as sa

from alembic import op

revision = "0216_no_speech_call_status"
down_revision = "0215_export_jobs"
branch_labels = None
depends_on = None

STATUSES = (
    "received",
    "reserved",
    "stored",
    "transcribing",
    "transcribed",
    "correcting",
    "emotion_queued",
    "emotion_analyzing",
    "analyzing",
    "analyzed",
    "billed",
    "notified",
    "complete",
    "no_speech",
    "failed_retryable",
    "failed_terminal",
    "canceled",
    "missed",
)
PREVIOUS = tuple(status for status in STATUSES if status != "no_speech")

ARTICLE_SLUG = "error-asr-no-speech"
ARTICLE_PARAGRAPH = (
    "اگر در فایل هیچ گفتاری نباشد، تماس با وضعیت «بدون گفتار» بسته می‌شود؛ این وضعیت "
    "خطا نیست و اعتبار تحلیل برای آن کسر نمی‌شود. اگر مطمئن‌اید مکالمه در فایل هست، "
    "از جزئیات تماس «پردازش مجدد صوت» را بزنید."
)
ARTICLE_HTML = f"<p>{escape(ARTICLE_PARAGRAPH)}</p>"
ARTICLE_PLAIN = f"\n{ARTICLE_PARAGRAPH}"


def _set(statuses: tuple[str, ...]) -> None:
    values = ",".join(f"'{status}'" for status in statuses)
    op.execute("ALTER TABLE calls DROP CONSTRAINT IF EXISTS calls_status_check")
    op.execute(f"ALTER TABLE calls ADD CONSTRAINT calls_status_check CHECK (status IN ({values}))")


def upgrade() -> None:
    _set(STATUSES)
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :html, "
            "body_plain = body_plain || :plain WHERE slug = :slug"
        ),
        {"slug": ARTICLE_SLUG, "html": ARTICLE_HTML, "plain": ARTICLE_PLAIN},
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') WHERE slug = :slug"
        ),
        {"slug": ARTICLE_SLUG, "html": ARTICLE_HTML, "plain": ARTICLE_PLAIN},
    )
    op.execute("UPDATE calls SET status='failed_terminal' WHERE status='no_speech'")
    _set(PREVIOUS)
