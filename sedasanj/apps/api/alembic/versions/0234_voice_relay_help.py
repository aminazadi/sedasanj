"""Explain missing TURN allocations and immediate redial checks."""

import sqlalchemy as sa

from alembic import context, op

revision = "0234_voice_relay_help"
down_revision = "0233_panel_install_help"
branch_labels = None
depends_on = None

_VALUES = {
    "code": "SS-VOICE-0009",
    "slug": "voice-relay-unavailable",
    "title": "چرا تلفن پنل متصل است ولی مسیر صدا برقرار نمی‌شود؟",
    "action": "دسترسی به رلهٔ صدا را از شبکهٔ فعلی و یک شبکهٔ دیگر آزمایش کنید.",
    "body": (
        "<h2>نشانه</h2><p>تلفن ثبت شده اما هنگام شماره‌گیری یا پاسخ، مرورگر نمی‌تواند "
        "از سرور <bdi dir='ltr'>TURN</bdi> مسیر صدا بگیرد.</p>"
        "<h2>علت</h2><p>ثبت داخلی و انتقال صدا مسیرهای جدا دارند. مسدود بودن شبکه، "
        "انقضای اعتبار موقت یا اختلال در رله می‌تواند مانع دریافت مسیر صدا شود.</p>"
        "<h2>رفع مشکل</h2><ol><li>اتصال شبکه و مجوز دسترسی محلی مرورگر را بررسی کنید. "
        "تماس را از شبکهٔ دیگری هم آزمایش کنید و نتیجه و زمان را به پشتیبانی بدهید.</li>"
        "<li>مدیر شبکه دسترسی داخلی و عمومی به <bdi dir='ltr'>3478/UDP</bdi>، "
        "<bdi dir='ltr'>3478/TCP</bdi> و <bdi dir='ltr'>5349/TCP</bdi> و گواهی رله را "
        "بررسی کند. پاسخ اولیهٔ سرور به‌تنهایی تخصیص رله را تأیید نمی‌کند.</li>"
        "<li>اگر پس از اشغال یا لغو، تماس بعدی برقرار نمی‌شود، نسخهٔ عامل تماس و ثبت "
        "مجدد ترانک را بررسی کنید. برای رفع اشغال پورت پس از بوق اولیه، نسخهٔ "
        "<bdi dir='ltr'>FreePBX 1.5.25</bdi> یا <bdi dir='ltr'>Issabel 1.8.2</bdi> "
        "یا جدیدتر را روی سامانهٔ سازگار نصب کنید.</li></ol>"
        "<h2>تأیید</h2><p>زنگ خوردن همهٔ دستگاه‌ها، پاسخ روی یکی از آن‌ها، صدای هر دو "
        "طرف و شماره‌گیری مجدد بلافاصله پس از لغو را بررسی کنید.</p>"
        "<h2>پیشگیری</h2><p>پس از تغییر مسیر شبکه، هم از داخل و هم از بیرون سازمان "
        "تماس ورودی و خروجی را آزمایش کنید.</p>"
    ),
}


def upgrade() -> None:
    if context.get_x_argument(as_dictionary=True).get("target") == "tenant":
        return
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) VALUES (:slug,:title,:action,:body,:action,'article',"
            "'published',164,now()) ON CONFLICT (slug) DO NOTHING"
        ),
        _VALUES,
    )
    bind.execute(
        sa.text(
            "INSERT INTO help_error_codes (code,article_id,source,severity,title,quick_action) "
            "SELECT :code,id,'api','warning',:title,:action FROM help_articles WHERE slug=:slug "
            "ON CONFLICT (code) DO NOTHING"
        ),
        _VALUES,
    )


def downgrade() -> None:
    if context.get_x_argument(as_dictionary=True).get("target") == "tenant":
        return
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM help_error_codes WHERE code=:code AND article_id IN "
            "(SELECT id FROM help_articles WHERE slug=:slug)"
        ),
        _VALUES,
    )
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), _VALUES)
