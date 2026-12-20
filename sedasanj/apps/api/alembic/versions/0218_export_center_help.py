"""Help articles for the export center error codes."""

import sqlalchemy as sa

from alembic import op

revision = "0218_export_center_help"
down_revision = "0216_no_speech_call_status"
branch_labels = None
depends_on = None

ARTICLES = [
    (
        "export_not_found",
        "خروجی پیدا نشد",
        "این خروجی حذف شده یا هنوز در فهرست شما ثبت نشده است.",
        "<p>خروجی درخواستی در سامانه پیدا نشد؛ ممکن است حذف شده باشد یا مدت نگهداری "
        "آن گذشته باشد.</p><p>اقدام: فهرست خروجی‌ها را تازه کنید و در صورت نیاز یک "
        "خروجی جدید بسازید.</p>",
    ),
    (
        "export_not_ready",
        "خروجی هنوز آماده نیست",
        "آماده‌سازی خروجی در پس‌زمینه در حال اجراست.",
        "<p>خروجی‌های بزرگ (مخصوصاً باندل صوتی تماس‌ها) چند دقیقه طول می‌کشند. تا "
        "زمانی که وضعیت «آماده دانلود» نشده، فایل وجود ندارد.</p><p>اقدام: وضعیت را "
        "در فهرست خروجی‌ها بررسی کنید و بعد از پایان آماده‌سازی دانلود کنید.</p>",
    ),
    (
        "export_empty",
        "داده‌ای برای خروجی نیست",
        "بازه یا فیلترهای انتخابی هیچ موردی برنگرداندند.",
        "<p>با فیلترها و بازه فعلی، داده‌ای برای قرار گرفتن در خروجی پیدا نشد.</p>"
        "<p>اقدام: بازه تاریخ را بزرگ‌تر کنید یا فیلترها (شماره، وضعیت، نوع) را "
        "بردارید.</p>",
    ),
    (
        "export_quota_exceeded",
        "سقف خروجی پر شده است",
        "تعداد خروجی‌های هم‌زمان یا روزانه شما به سقف رسیده است.",
        "<p>هر سازمان فقط چند خروجی هم‌زمان می‌تواند داشته باشد و هر کاربر در روز "
        "سقف محدودی خروجی می‌سازد.</p><p>اقدام: صبر کنید تا خروجی‌های قبلی آماده شوند، "
        "آن‌ها را حذف کنید یا تا فردا صبر کنید.</p>",
    ),
    (
        "export_unsupported_format",
        "نوع خروجی پشتیبانی نمی‌شود",
        "فرمت یا ترکیب انتخاب‌شده برای این نوع داده معتبر نیست.",
        "<p>هر نوع خروجی فقط فرمت‌های مشخصی دارد: باندل تماس و جلسه فقط ZIP است و "
        "گزارش‌ها PDF، XLSX یا Markdown.</p><p>اقدام: یکی از گزینه‌های "
        "نمایش‌داده‌شده در صفحه را انتخاب کنید.</p>",
    ),
    (
        "export_storage_unavailable",
        "آماده‌سازی خروجی انجام نشد",
        "سرویس ذخیره‌سازی یا خواندن فایل‌ها موقتاً در دسترس نبود.",
        "<p>خروجی روی فضای ذخیره‌سازی نوشته می‌شود؛ اگر این سرویس موقتاً در دسترس "
        "نباشد، کار نیمه‌کاره می‌ماند و سامانه چند بار دوباره تلاش می‌کند.</p>"
        "<p>اقدام: چند دقیقه بعد دوباره تلاش کنید؛ اگر تکرار شد با پشتیبانی تماس "
        "بگیرید.</p>",
    ),
    (
        "export_canceled",
        "خروجی لغو شده است",
        "این خروجی لغو شده و دیگر فایلی برای دانلود ندارد.",
        "<p>درخواست لغو ثبت شده یا خروجی پیش از تکمیل لغو شده است.</p><p>اقدام: در "
        "صورت نیاز دوباره خروجی بسازید.</p>",
    ),
]


def upgrade() -> None:
    bind = op.get_bind()
    for code, title, action, body in ARTICLES:
        values = {
            "slug": f"error-{code.replace('_', '-')}",
            "code": code,
            "title": title,
            "action": action,
            "body": body,
        }
        bind.execute(
            sa.text("""INSERT INTO help_articles
                (slug, title, summary, body_html, body_plain, kind, status, published_at)
                VALUES (:slug, :title, :action, :body, :action, 'error', 'published', now())
                ON CONFLICT (slug) DO NOTHING"""),
            values,
        )
        bind.execute(
            sa.text("""INSERT INTO help_error_codes
                (code, article_id, severity, title, quick_action, source)
                SELECT :code, id, 'error', :title, :action, 'api'
                FROM help_articles WHERE slug = :slug
                ON CONFLICT (code) DO NOTHING"""),
            values,
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code, _, _, _ in ARTICLES:
        bind.execute(sa.text("DELETE FROM help_error_codes WHERE code = :code"), {"code": code})
        bind.execute(
            sa.text("DELETE FROM help_articles WHERE slug = :slug"),
            {"slug": f"error-{code.replace('_', '-')}"},
        )
