"""Help for AI execution chains and direct-gateway configuration failures.

The chain codes had no help row at all, even though workers already persist
``llm_chain_exhausted`` and the route check reports ``gateway_unreachable``. One article
covers the whole path — a chain that used to skip its first step, a gateway that refuses
to answer, a model the gateway does not know — because they are one operator workflow:
configure the chain, press «بررسی مسیرها», read the failing row.
"""

# ruff: noqa: E501 - Persian help prose is kept in complete paragraphs.

import sqlalchemy as sa

from alembic import op

revision = "0182_ai_chain_help"
down_revision = "0181_jalase_store_only_help"
branch_labels = None
depends_on = None

SLUG = "ai-execution-chain"
TITLE = "زنجیرهٔ اجرای هوش مصنوعی و مسیرهای پشتیبان"
SUMMARY = (
    "هر قابلیت هوش مصنوعی یک مسیر اصلی و حداکثر دو مسیر پشتیبان دارد. اگر همهٔ مسیرها "
    "شکست بخورند یا یک gateway مستقیم تنظیم نشده باشد، کار با یکی از کدهای این راهنما "
    "متوقف می‌شود."
)
BODY = (
    "<h2>نشانه</h2>"
    '<p><code dir="ltr">llm_chain_exhausted</code> یعنی هر ردیف زنجیرهٔ تحلیل مکالمات اجرا شد '
    "و هیچ‌کدام پاسخ نداد؛ پیام خطا آخرین شکست را نام می‌برد. "
    '<code dir="ltr">gateway_unreachable</code> یعنی gateway مستقیم (9Router یا Bifrost) '
    "خودش آماده نیست. "
    '<code dir="ltr">ninerouter_configuration</code> و <code dir="ltr">bifrost_configuration</code> '
    "یعنی نشانی یا کلید آن gateway در تنظیمات ذخیره نشده است.</p>"
    "<h2>علت</h2><ul>"
    "<li>مسیر اصلی و پشتیبان هر دو به یک provider شکست‌خورده اشاره می‌کنند.</li>"
    "<li>کلید یا نشانی gateway پاک شده، باطل شده یا هنوز در تنظیمات ذخیره نشده است.</li>"
    "<li>gateway بالا نیست، یا محافظ نسخه 9Router را رد کرده است "
    '(<code dir="ltr">ninerouter_unsafe_version</code>؛ حداقل نسخه 0.5.2 است).</li>'
    '<li>برای ردیف مستقیم مدلی انتخاب نشده (<code dir="ltr">ninerouter_model_missing</code>)، '
    "شناسهٔ مدل Bifrost پیشوند provider ندارد "
    '(<code dir="ltr">bifrost_model_format</code>)، یا مدل در فهرست gateway نیست '
    '(<code dir="ltr">gateway_model_missing</code>).</li>'
    "</ul>"
    "<h2>رفع مشکل</h2><ol>"
    "<li>در پنل مدیر به «تنظیمات» ← «مدل‌ها و مسیرها» بروید و «بررسی مسیرهای فعال» را باز کنید.</li>"
    "<li>دکمهٔ «بررسی مسیرها» را بزنید؛ هر ردیف هر قابلیت جداگانه گزارش می‌شود و ردیف خراب "
    "نام و علت خودش را نشان می‌دهد.</li>"
    "<li>نشانی و کلید gateway را در برگهٔ «اتصال سرویس‌ها» ذخیره کنید و همان‌جا «تست اتصال» را بزنید.</li>"
    "<li>مدل هر ردیف را از فهرست مدل‌های همان gateway انتخاب کنید، نه با تایپ دستی؛ برای Bifrost "
    'شناسه باید به شکل <code dir="ltr">provider/model</code> باشد.</li>'
    "<li>ردیف شکست‌خورده را حذف یا جایگزین کنید و دوباره «بررسی مسیرها» را بزنید تا همهٔ ردیف‌ها "
    "سبز شوند.</li>"
    "<li>تماس یا صورت‌جلسه‌ای که متوقف شده را از دکمهٔ «پردازش مجدد» دوباره اجرا کنید؛ "
    "اعتبار فقط یک بار کم می‌شود.</li>"
    "</ol>"
    "<h2>بررسی درستی</h2>"
    "<p>در «بررسی مسیرهای فعال» هیچ ردیفی نباید خطا داشته باشد و در گزارش اجرای پردازش، "
    'تماس باید بدون <code dir="ltr">llm_chain_exhausted</code> به پایان برسد. هر شکست ردیف '
    "در تاریخچهٔ تلاش‌های کار ثبت می‌شود.</p>"
    "<h2>پیشگیری</h2>"
    "<p>مسیر پشتیبان را از یک provider دیگر انتخاب کنید، نه همان provider مسیر اصلی؛ "
    "و پس از هر تغییر در کلید یا نسخهٔ gateway یک بار «بررسی مسیرها» را بزنید.</p>"
)

# (code, severity, title, quick action)
CODES = (
    (
        "llm_chain_exhausted",
        "warning",
        "هیچ‌یک از مسیرهای هوش مصنوعی پاسخ نداد.",
        "در «تنظیمات ← مدل‌ها و مسیرها» مسیرها را بررسی کنید و سپس «پردازش مجدد» را بزنید.",
    ),
    (
        "gateway_unreachable",
        "error",
        "gateway مستقیم 9Router یا Bifrost آماده نیست.",
        "وضعیت سرویس gateway و دسترسی شبکهٔ سرور را بررسی کنید و دوباره تلاش کنید.",
    ),
    (
        "ninerouter_configuration",
        "error",
        "نشانی یا کلید 9Router مستقیم تنظیم نشده است.",
        "در «اتصال سرویس‌ها» نشانی و کلید 9Router را ذخیره کنید و «تست اتصال» را بزنید.",
    ),
    (
        "bifrost_configuration",
        "error",
        "نشانی یا کلید Bifrost مستقیم تنظیم نشده است.",
        "در «اتصال سرویس‌ها» نشانی و کلید Bifrost را ذخیره کنید و «تست اتصال» را بزنید.",
    ),
    (
        "ninerouter_unsafe_version",
        "error",
        "نسخهٔ 9Router قدیمی‌تر از حداقل پشتیبانی‌شده است.",
        "9Router را به نسخهٔ 0.5.2 یا بالاتر به‌روزرسانی کنید.",
    ),
    (
        "ninerouter_model_missing",
        "error",
        "برای ردیف مستقیم 9Router مدلی انتخاب نشده است.",
        "در «مدل‌ها و مسیرها» برای این ردیف یک مدل از فهرست 9Router انتخاب کنید.",
    ),
    (
        "bifrost_model_format",
        "error",
        "شناسهٔ مدل Bifrost پیشوند provider ندارد.",
        "مدل را به شکل provider/model وارد کنید، مثلاً openai/gpt-4o-mini.",
    ),
    (
        "gateway_model_missing",
        "error",
        "مدل انتخاب‌شده در فهرست gateway نیست.",
        "شناسهٔ مدل را دقیقاً مطابق فهرست مدل‌های gateway وارد یا انتخاب کنید.",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
            "position,published_at) "
            "VALUES (:slug,:title,:summary,:body,:summary,'article','published',182,now()) "
            "ON CONFLICT (slug) DO NOTHING"
        ),
        {"slug": SLUG, "title": TITLE, "summary": SUMMARY, "body": BODY},
    )
    for code, severity, title, action in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
                "SELECT :code,'worker',:severity,id,:title,:action "
                "FROM help_articles WHERE slug=:slug ON CONFLICT (code) DO NOTHING"
            ),
            {
                "slug": SLUG,
                "code": code,
                "severity": severity,
                "title": title,
                "action": action,
            },
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code, *_ in CODES:
        bind.execute(sa.text("DELETE FROM help_error_codes WHERE code=:code"), {"code": code})
    bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": SLUG})
