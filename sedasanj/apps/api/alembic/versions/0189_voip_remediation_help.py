"""Publish troubleshooting for PBX stereo recording, CDR, and voicemail."""

import sqlalchemy as sa

from alembic import op

revision = "0189_voip_remediation_help"
down_revision = "0188_call_metadata_reasons_help"
branch_labels = None
depends_on = None

ARTICLES = (
    (
        "SS-SVC-1006",
        "voicemail-cutoff-recovery",
        "warning",
        "ارسال پیام‌های صوتی به‌دلیل خطای ذخیرهٔ مرز زمانی متوقف شد",
        "فضای دیسک، مجوز نوشتن پوشهٔ وضعیت و فایل voicemail-enabled-at را بررسی کنید.",
        '<h2>نشانه و علت</h2><p>پویش پیام صوتی با کد <code dir="ltr">SS-SVC-1006</code> '
        "متوقف می‌شود. ماژول نتوانسته مرز زمانی را بخواند یا ذخیره کند.</p>"
        "<h2>رفع مشکل</h2><ol><li>فضای دیسک و مجوز نوشتن پوشهٔ وضعیت را برای کاربر سرویس "
        'بررسی کنید. اگر <code dir="ltr">voicemail-enabled-at</code> آسیب دیده، مقدار قبلی '
        "را از پشتیبان بازیابی کنید.</li><li>اگر مرز زمانی از قبل ذخیره نشده، برای ارسال پیام‌های "
        'دورهٔ اختلال، گزینهٔ <code dir="ltr">backfill</code> را فعال کنید. این گزینه پیام‌های '
        "قدیمی واجد شرایط را هم بررسی می‌کند.</li></ol>"
        '<h2>تأیید و پیشگیری</h2><p>خروجی <code dir="ltr">sweeper.php --report --voicemail</code> '
        "را بررسی کنید. پس از یک پیام آزمایشی، ثبت آن را در پنل ببینید. پوشهٔ وضعیت را پشتیبان‌گیری "
        "کنید و فضای دیسک را پایش کنید.</p>",
    ),
    (
        "SS-HOOK-1003",
        "mixmonitor-stereo-recovery",
        "error",
        "ادغام صدای دو سمت تماس انجام نشد",
        "فرمت WAV، فضای دیسک و فایل صدای هر دو سمت تماس را بررسی کنید.",
        '<h2>نشانه و علت</h2><p>کد <code dir="ltr">SS-HOOK-1003</code> در لاگ ماژول ثبت '
        "می‌شود. خرابی فایل یکی از سمت‌ها یا نبود فضای کافی می‌تواند ادغام را متوقف کند.</p>"
        '<h2>رفع مشکل</h2><p>فرمت <code dir="ltr">MON_FMT=wav</code> و فضای دیسک را بررسی '
        "کنید. فرمان پس از ضبط در پایان اجرا می‌شود و متغیرهای آن در آغاز ضبط مقدار می‌گیرند. "
        'خالی بودن <code dir="ltr">CDR(duration)</code> طبیعی است. ماژول مدت صدا را از '
        "سربرگ فایل WAV می‌خواند.</p><h2>تأیید و پیشگیری</h2><p>پس از تغییر dialplan، یک تماس "
        "آزمایشی بگیرید و جهت، مدت و صدای هر دو سمت را در پنل بررسی کنید.</p>",
    ),
    (
        "SS-MCP-1001",
        "pbx-cdr-polling-recovery",
        "error",
        "ماژول نتوانست تماس‌های بی‌پاسخ را از CDR بخواند",
        "دسترسی MariaDB، جدول CDR و تنظیمات ثبت تماس بی‌پاسخ را بررسی کنید.",
        '<h2>نشانه و علت</h2><p>کد <code dir="ltr">SS-MCP-1001</code> هنگام پویش تماس '
        "بی‌پاسخ ثبت می‌شود. دسترسی پایگاه داده، جدول CDR یا تنظیم منطقهٔ زمانی نشست را "
        "بررسی کنید.</p><h2>رفع مشکل</h2><ol><li>بررسی کنید MariaDB اجرا می‌شود و حساب ماژول "
        "می‌تواند جدول CDR را بخواند.</li><li>منطقهٔ زمانی سیستم پایگاه داده باید با زمان "
        '<code dir="ltr">calldate</code> هماهنگ باشد. ماژول نشست CDR را روی '
        '<code dir="ltr">SYSTEM</code> تنظیم می‌کند.</li><li>برای ثبت تماس بی‌پاسخ، '
        '<code dir="ltr">unanswered=yes</code> را در تنظیمات CDR بررسی کنید.</li></ol>'
        "<h2>تأیید و پیشگیری</h2><p>یک تماس بی‌پاسخ ایجاد کنید و ردیف آن را در CDR و سپس "
        "در پنل بررسی کنید. این آزمون را بعد از تغییر منطقهٔ زمانی یا ارتقای PBX تکرار کنید.</p>",
    ),
)


def upgrade() -> None:
    bind = op.get_bind()
    for code, slug, severity, title, action, body in ARTICLES:
        values = {
            "code": code,
            "slug": slug,
            "severity": severity,
            "title": title,
            "action": action,
            "body": body,
        }
        bind.execute(
            sa.text(
                "INSERT INTO help_articles (slug,title,summary,body_html,body_plain,kind,status,"
                "position,published_at) "
                "VALUES (:slug,:title,:action,:body,:action,'article','published',189,now()) "
                "ON CONFLICT (slug) DO NOTHING"
            ),
            values,
        )
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
                "SELECT :code,'module',:severity,id,:title,:action FROM help_articles "
                "WHERE slug=:slug ON CONFLICT (code) DO UPDATE SET article_id=EXCLUDED.article_id "
                "WHERE help_error_codes.article_id IS NULL AND help_error_codes.source='module'"
            ),
            values,
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code, slug, _, title, action, _ in ARTICLES:
        values = {"code": code, "slug": slug, "title": title, "action": action}
        bind.execute(
            sa.text(
                "DELETE FROM help_error_codes WHERE code=:code AND article_id="
                "(SELECT id FROM help_articles WHERE slug=:slug) "
                "AND source='module' AND title=:title AND quick_action=:action"
            ),
            values,
        )
        bind.execute(
            sa.text(
                "UPDATE help_error_codes SET article_id=NULL WHERE code=:code AND article_id="
                "(SELECT id FROM help_articles WHERE slug=:slug)"
            ),
            values,
        )
        bind.execute(sa.text("DELETE FROM help_articles WHERE slug=:slug"), {"slug": slug})
