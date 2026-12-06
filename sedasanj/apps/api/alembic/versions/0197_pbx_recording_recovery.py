"""Publish recovery steps when a PBX upload meets an earlier missed-call event."""

import sqlalchemy as sa

from alembic import op

revision = "0197_pbx_recording_recovery"
down_revision = "0196_messenger_message_format"
branch_labels = None
depends_on = None

CODE = "SS-UPL-1005"
SLUG = "pbx-recording-missed-call-recovery"
TITLE = "صدای تماس پاسخ‌داده‌شده در پنل نیست"
ACTION = "صداسنج را به‌روز کنید و فایل ضبط را با همان شناسهٔ تماس دوباره بفرستید."
SECTIONS = (
    (
        "نشانه و علت",
        "پنل تماس را بی‌پاسخ، مشغول یا ناموفق نشان می‌دهد. اگر گزارش بدون صوت زودتر "
        "برسد، نسخهٔ قدیمی صداسنج ممکن است آپلود بعدی همان شناسه را تکراری اعلام کند. "
        'در این حالت ماژول کد <code dir="ltr">SS-UPL-1005</code> را ثبت می‌کند و ضبط '
        "را برای تلاش بعدی نگه می‌دارد.",
    ),
    (
        "رفع مشکل",
        "صداسنج و ماژول را به نسخه‌ای که این اصلاح را دارد به‌روز کنید. فایل ضبط را "
        "در صف، پوشهٔ ارسال‌های ناموفق، یا آرشیو PBX پیدا کنید و با همان شناسهٔ اصلی "
        "دوباره بفرستید. در FreePBX تنظیم ضبط داخلی خروجی مبدأ و ضبط داخلی ورودی "
        "مقصد را بررسی کنید. اگر فایل ساخته نشده، ضبط را با یک تماس تازه آزمایش کنید.",
    ),
    (
        "خطای فرمت یا صوت خالی",
        'برای <code dir="ltr">SS-AUD-1005</code>، وجود نمونهٔ صوتی در فایل اصلی '
        'و دو فایل <code dir="ltr">recv_</code> و <code dir="ltr">trans_</code> را بررسی کنید. '
        'برای <code dir="ltr">SS-UPL-0415</code>، قالب بسته‌بندی ماژول و کلید را تطبیق دهید و '
        'با <code dir="ltr">ffprobe</code> بررسی کنید WAV حاوی صدای PCM '
        "با نرخ 8 یا 16 کیلوهرتز باشد.",
    ),
    (
        "تأیید و پیشگیری",
        "یک تماس داخلی را پاسخ دهید و یک تماس داخلی دیگر را بی‌پاسخ بگذارید. "
        "در اولی وضعیت پاسخ‌داده‌شده و پخش صوت هر دو طرف را بررسی کنید. "
        "در دومی وضعیت بی‌پاسخ و نبود صوت را بررسی کنید. پس از ارتقای PBX یا تغییر "
        "سیاست ضبط همین دو آزمون را تکرار کنید.",
    ),
)
BODY = "".join(f"<h2>{heading}</h2><p>{paragraph}</p>" for heading, paragraph in SECTIONS)
PLAIN = (
    " ".join(f"{heading} {paragraph}" for heading, paragraph in SECTIONS)
    .replace('<code dir="ltr">', "")
    .replace("</code>", "")
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) VALUES (:slug,:title,:action,:body,:plain,'article',"
            "'published',197,now()) ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "action": ACTION, "body": BODY, "plain": PLAIN},
    )
    bind.execute(
        sa.text(
            "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
            "SELECT :code,'module','error',id,:title,:action FROM help_articles WHERE slug=:slug "
            "ON CONFLICT (code) DO NOTHING"
        ),
        {"code": CODE, "slug": SLUG, "title": TITLE, "action": ACTION},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM help_error_codes WHERE code=:code AND source='module' AND article_id="
            "(SELECT id FROM help_articles WHERE slug=:slug AND body_html=:body)"
        ),
        {"code": CODE, "slug": SLUG, "body": BODY},
    )
    bind.execute(
        sa.text("DELETE FROM help_articles WHERE slug=:slug AND body_html=:body"),
        {"slug": SLUG, "body": BODY},
    )
