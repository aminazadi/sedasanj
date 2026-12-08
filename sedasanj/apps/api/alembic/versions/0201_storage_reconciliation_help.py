"""Publish the storage reconciliation error and operator guidance."""

import sqlalchemy as sa

from alembic import op

revision = "0201_storage_reconciliation_help"
down_revision = "0200_storage_plans"
branch_labels = None
depends_on = None

CODE = "storage_accounting_unavailable"
SLUG = "storage-reconciliation"
TITLE = "تطبیق انبار صوت و دیتابیس"
ACTION = "دسترسی انبار و دیتابیس حساب را بررسی و تطبیق را تکرار کنید."
BODY = (
    "<h2>علائم و علت</h2><p>ادمین نتوانسته فهرست ثبت‌شده و فایل‌های انبار را مقایسه کند. "
    "ممکن است انبار، دیتابیس یا مسیر حساب در دسترس نباشد.</p>"
    "<h2>رفع مشکل</h2><p>سلامت سرویس ذخیره‌سازی و مسیر دیتابیس همان حساب را بررسی کنید. "
    "پس از پایان انتقال یا بار سنگین، دوباره «تطبیق انبار و دیتابیس» را بزنید.</p>"
    "<h2>تأیید و پیشگیری</h2><p>زمان گزارش و کامل‌بودن آن را بررسی کنید. اگر در دو بررسی "
    "مستقل اختلاف پایدار بود، از نسخهٔ پشتیبان معتبر و گزارش ممیزی برای بررسی استفاده کنید. "
    "اسکن ناقص یا اختلاف گزارش، مجوز حذف خودکار نیست.</p>"
    "<p>در صف حذف، تا زمانی که فایل و ارجاع آن موجودند، مدیر کل می‌تواند با ثبت دلیل "
    "و تأیید دوباره فایل را بازگرداند. اگر فایل حذف شده است، نسخهٔ پشتیبان را بررسی کنید.</p>"
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text("""INSERT INTO help_articles
            (slug, title, summary, body_html, body_plain, kind, status, published_at)
            VALUES (:slug, :title, :action, :body, :action, 'error', 'published', now())
            ON CONFLICT (slug) DO NOTHING"""),
        {"slug": SLUG, "title": TITLE, "action": ACTION, "body": BODY},
    )
    bind.execute(
        sa.text("""INSERT INTO help_error_codes
            (code, article_id, severity, title, quick_action, source)
            SELECT :code, id, 'error', :title, :action, 'api' FROM help_articles WHERE slug = :slug
            ON CONFLICT (code) DO NOTHING"""),
        {"code": CODE, "slug": SLUG, "title": TITLE, "action": ACTION},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text("""DELETE FROM help_error_codes WHERE code = :code AND article_id =
            (SELECT id FROM help_articles WHERE slug = :slug AND body_html = :body)"""),
        {"code": CODE, "slug": SLUG, "body": BODY},
    )
    bind.execute(
        sa.text("DELETE FROM help_articles WHERE slug = :slug AND body_html = :body"),
        {"slug": SLUG, "body": BODY},
    )
