"""Preserve unused prepaid fractions and explain API charges."""

# ruff: noqa: E501 - Persian help text and SQL
import sqlalchemy as sa

from alembic import op

revision = "0214_api_pricing"
down_revision = "0213_call_asr_tinyasr_help"
branch_labels = None
depends_on = None

BODY = (
    "در بخش کلیدهای اتصال، تعرفه و موجودی قابل مصرف را ببینید. "
    "هر پاسخ موفق اتصال یا ثبت و دریافت نتیجه CRM یک درخواست است. "
    "هر صفحه، تکرار و بازه صوتی جدا حساب می‌شود. ثبت گروهی حتی با خطای ردیف‌ها یک درخواست است. "
    "شروع پخش موفق مشمول هزینه است حتی اگر دانلود قطع شود. "
    "در حالت رایگان یا پرداخت‌شده مبلغی کسر نمی‌شود. "
    "اگر خطای 402 گرفتید، مدیر سازمان در حساب، بخش شارژ اعتبار تحلیل، دقیقه بخرد و پرداخت را تکمیل کند. "
    "پس از تأیید پرداخت، موجودی را بررسی و سپس درخواست را تکرار کنید. اگر پول کسر شد و موجودی تغییر نکرد، شماره سفارش را به پشتیبانی بدهید. "
    "فقط اعتبار پیش‌خریدی با نرخ همان خرید مصرف می‌شود. ثانیه کامل کسر و مانده خرد برای درخواست بعد حفظ می‌شود. "
    "دقیقه هدیه و سهم پلن قابل مصرف نیست. برای کنترل هزینه، تراکنش‌ها را بازبینی و تکرار خودکار را محدود کنید."
)


def upgrade() -> None:
    op.execute(
        "ALTER TABLE tenant_balance_cache ADD COLUMN api_change bigint NOT NULL DEFAULT 0 CHECK (api_change >= 0)"
    )
    op.get_bind().execute(
        sa.text("""INSERT INTO help_articles
    (slug,title,summary,body_html,body_plain,kind,status,published_at)
    VALUES ('api-pricing','تعرفه و شارژ درخواست‌های API','پرداخت و رفع کمبود اعتبار',
    :html,:body,'article','published',now())"""),
        {"html": f"<p>{BODY}</p>", "body": BODY},
    )


def downgrade() -> None:
    op.execute("DELETE FROM help_articles WHERE slug='api-pricing'")
    op.execute("ALTER TABLE tenant_balance_cache DROP COLUMN api_change")
