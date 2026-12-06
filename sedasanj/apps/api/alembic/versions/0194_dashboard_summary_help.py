"""Document performance highlights and the priority shortcut on the dashboard."""

import sqlalchemy as sa

from alembic import op

revision = "0194_dashboard_summary_help"
down_revision = "0193_jalase_demo_help"
branch_labels = None
depends_on = None

SLUG = "executive-dashboard-guide"
TITLE = "خلاصه عملکرد و پیگیری"
STEPS = (
    "در «خلاصه عملکرد»، مهم‌ترین افزایش و کاهش نسبت به دورهٔ قبل در سطرهای جدا نمایش داده "
    "می‌شوند. تغییر نرخ‌ها بر حسب واحد درصد و تغییر تعداد فروش به‌صورت درصد نسبی است.",
    "«داده‌ای ثبت نشده» یعنی برای محاسبهٔ شاخص در بازهٔ فعلی داده کافی نیست. «بدون مقایسه» "
    "یعنی مقدار فعلی موجود است و تغییر آن نسبت به دورهٔ قبل قابل محاسبه نیست.",
    "اگر موردی برای رسیدگی وجود دارد، «بررسی مورد» جزئیات همان مورد را باز می‌کند. "
    "«بررسی موردها» گروه مربوط را در «نیازمند توجه شما» باز می‌کند و بازه و فیلترها را حفظ می‌کند. "
    "اگر دکمه در دسترس نیست، دسترسی به بخش مربوط یا تنظیم ویجت را با مدیر سازمان بررسی کنید.",
)
HTML = f"<h2>{TITLE}</h2><ol>" + "".join(f"<li>{step}</li>" for step in STEPS) + "</ol>"
PLAIN = " " + " ".join((TITLE, *STEPS))


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = body_html || :html, "
            "body_plain = body_plain || :plain "
            "WHERE slug = :slug AND position(:html in body_html) = 0"
        ),
        {"slug": SLUG, "html": HTML, "plain": PLAIN},
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE help_articles SET body_html = replace(body_html, :html, ''), "
            "body_plain = replace(body_plain, :plain, '') WHERE slug = :slug"
        ),
        {"slug": SLUG, "html": HTML, "plain": PLAIN},
    )
