"""Bind voice opt-in to the current operator on the existing RLS-protected inventory."""

import sqlalchemy as sa

from alembic import op

revision = "0220_voice_access"
down_revision = "0219_task_deadline_help"
branch_labels = None
depends_on = None

_ERRORS = {
    "SS-VOICE-0001": (
        "داخلی آماده نیست",
        "اتصال سانترال و تخصیص داخلی فعال به اپراتور را بررسی کنید.",
    ),
    "SS-VOICE-0002": (
        "تماس غیرفعال است",
        "از مدیر سازمان بخواهید تماس را برای داخلی شما فعال کند.",
    ),
    "SS-VOICE-0003": ("درگاه تماس آماده نیست", "برای راه‌اندازی درگاه با پشتیبانی تماس بگیرید."),
}
_BODY = (
    "مدیر سازمان باید ابتدا داخلی‌ها را از سانترال متصل همگام کند، داخلی فعال را به اپراتور "
    "اختصاص دهد و دسترسی تماس را برای همان اپراتور فعال کند. با تغییر مالک، غیرفعال شدن داخلی "
    "یا قطع اتصال منبع، این دسترسی لغو می‌شود. فعال‌سازی دسترسی به معنی آماده بودن تماس نیست؛ "
    "برای آماده شدن تلفن، اتصال زنده ماژول، ثبت ترانک و همگام‌سازی حساب داخلی ضروری است. "
    "برای دریافت تنظیمات ترانک، کلید همان نصب ماژول و تخصیص حداقل یک داخلی مجاز را بررسی کنید. "
    "دریافت تنظیمات به معنی ثبت موفق ترانک نیست. "
    "پیش از شماره‌گیری یا پاسخ، پنل دوباره مجوز را بررسی و دسترسی موقت انتقال صدا دریافت می‌کند. "
    "اگر اتصال صدا برقرار نشد، شبکه و مجوز میکروفون را بررسی کنید و برای راه‌اندازی درگاه "
    "با پشتیبانی تماس بگیرید."
)


def upgrade() -> None:
    op.add_column("pbx_extensions", sa.Column("voice_user_id", sa.Uuid(), nullable=True))
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug, title, summary, body_html, body_plain, kind, "
            "status, position, published_at) VALUES ('voice-access', :title, :summary, :html, "
            ":body, 'article', 'published', 162, now())"
        ),
        {
            "title": "دسترسی تماس اپراتور",
            "summary": "شرایط فعال‌سازی تماس برای داخلی اپراتور و بررسی آمادگی درگاه",
            "html": f"<p>{_BODY}</p>",
            "body": _BODY,
        },
    )
    for code, (title, action) in _ERRORS.items():
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes "
                "(code, article_id, source, severity, title, quick_action) "
                "SELECT :code, id, 'api', 'warning', :title, :action "
                "FROM help_articles WHERE slug = 'voice-access'"
            ),
            {"code": code, "title": title, "action": action},
        )


def downgrade() -> None:
    op.execute(
        "DELETE FROM help_error_codes WHERE code IN "
        "('SS-VOICE-0001', 'SS-VOICE-0002', 'SS-VOICE-0003')"
    )
    op.execute("DELETE FROM help_articles WHERE slug = 'voice-access'")
    op.drop_column("pbx_extensions", "voice_user_id")
