"""Configure Negin Rayaneh messaging and publish the connection guide."""

import sqlalchemy as sa

from alembic import op

revision = "0204_negin_sms"
down_revision = "0203_storage_queue_origin"
branch_labels = None
depends_on = None

SLUG = "negin-rayaneh-sms"
TITLE = "اتصال پیامک نگین رایانه"
SUMMARY = "ارسال پیامک کد تأیید و اعلان‌ها با قالب خدماتی یا متن آزاد از پنل ۳۳۰۰."
BODY = """
<ol>
<li>در پنل ۳۳۰۰ به پروفایل و تنظیمات وب‌سرویس بروید و رمز وب‌سرویس را تنظیم کنید.</li>
<li>نام کاربری و رمز وب‌سرویس را در «تست سریع و ورود پیامکی» وارد کنید.
برای متن آزاد، شماره خط خدماتی حساب را نیز وارد کنید.</li>
<li>برای کد تأیید قالبی، اندیس قالب را وارد کنید. اندیس از 0 شروع می‌شود و کد در {0} قرار
می‌گیرد. برای متن آزاد کد تأیید، از {CODE} در متن استفاده کنید.</li>
<li>در تنظیمات پیامک رویدادها، روش ارسال را برای هر رویداد انتخاب کنید.
برای قالب، پارامترها را با شماره‌های پیوسته مانند 0=ORG بنویسید.
برای متن آزاد، متغیر را به شکل {ORG} در متن درج کنید.</li>
<li>تنظیمات را ذخیره و برای شماره خود آزمایش کنید. اگر ارسال انجام نشد، رمز وب‌سرویس،
اعتبار حساب، مجوز خط خدماتی یا اندیس قالب را بررسی کنید. بین دو آزمایش پنج ثانیه فاصله بگذارید.</li>
</ol>
<p><a href="https://3300.ir/api-docs/">مستند رسمی API نگین ارتباط</a></p>
"""


def upgrade() -> None:
    op.add_column(
        "sms_templates", sa.Column("mode", sa.Text(), nullable=False, server_default="smsir")
    )
    op.add_column("sms_templates", sa.Column("negin_template_index", sa.BigInteger()))
    op.add_column(
        "sms_templates", sa.Column("message_text", sa.Text(), nullable=False, server_default="")
    )
    op.get_bind().execute(
        sa.text(
            "INSERT INTO help_articles (slug, category_id, title, summary, body_html, body_plain, "
            "kind, status, position, published_at) "
            "SELECT :slug, id, :title, :summary, :body, :plain, 'article', 'published', 11, now() "
            "FROM help_categories WHERE slug = 'plans-and-billing' ON CONFLICT (slug) DO NOTHING"
        ),
        {
            "slug": SLUG,
            "title": TITLE,
            "summary": SUMMARY,
            "body": BODY,
            "plain": SUMMARY,
        },
    )

    op.execute(
        "INSERT INTO help_error_codes (code, article_id, source, severity, title, quick_action) "
        "SELECT 'negin_sms_provider_error', id, 'api', 'warning', "
        "'ارسال پیامک نگین رایانه انجام نشد', 'رمز وب‌سرویس و تنظیمات ارسال را بررسی کنید.' "
        "FROM help_articles WHERE slug = 'negin-rayaneh-sms' ON CONFLICT (code) DO NOTHING"
    )


def downgrade() -> None:
    op.execute("UPDATE sms_templates SET enabled = false WHERE mode <> 'smsir'")
    op.execute("DELETE FROM platform_settings WHERE key LIKE 'quick_demo.negin_%'")
    op.execute("DELETE FROM platform_settings WHERE key = 'quick_demo.otp_sms_mode'")
    op.execute("DELETE FROM help_error_codes WHERE code = 'negin_sms_provider_error'")
    op.execute("DELETE FROM help_articles WHERE slug = 'negin-rayaneh-sms'")
    op.drop_column("sms_templates", "message_text")
    op.drop_column("sms_templates", "negin_template_index")
    op.drop_column("sms_templates", "mode")
