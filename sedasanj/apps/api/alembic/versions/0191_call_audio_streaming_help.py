"""Publish help for progressive call audio playback."""

import sqlalchemy as sa

from alembic import op

revision = "0191_call_audio_streaming_help"
down_revision = "0190_analysis_poll_ownership"
branch_labels = None
depends_on = None

SLUG = "call-audio-playback"
BODY = (
    "<h2>پخش صوت تماس</h2>"
    "<p>در جزئیات تماس، دکمه پخش صوت را بزنید. پخش پس از دریافت بخشی از فایل آغاز "
    "می‌شود و دریافت هنگام پخش ادامه می‌یابد. برای رفتن به زمان دیگر روی نوار پخش بزنید.</p>"
    "<h2>رفع مشکل</h2><p>اگر پخش متوقف شد، اتصال اینترنت را بررسی کنید و دوباره دکمه پخش "
    "را بزنید. اگر فایل در دسترس نیست، با مدیر سازمان درباره دسترسی و مدت نگهداری "
    "تماس تماس بگیرید.</p>"
)


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) VALUES (:slug,:title,:summary,:body,:summary,"
            "'article','published',191,now()) ON CONFLICT (slug) DO NOTHING"
        ),
        {
            "slug": SLUG,
            "title": "پخش صوت تماس",
            "summary": "پخش تدریجی و جابه‌جایی در صوت تماس",
            "body": BODY,
        },
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text("DELETE FROM help_articles WHERE slug = :slug AND body_html = :body"),
        {"slug": SLUG, "body": BODY},
    )
