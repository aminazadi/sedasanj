"""Document browser call media recovery."""

import sqlalchemy as sa

from alembic import context, op

revision = "0232_voice_media_help"
down_revision = "0231_operator_score_help"
branch_labels = None
depends_on = None

_VALUES = {
    "code": "SS-VOICE-0008",
    "slug": "voice-media-recovery",
    "title": "رفع بی‌صدایی یا گیر کردن تماس مرورگری",
    "action": "مجوز میکروفون، خروجی صدا و اتصال شبکه را بررسی کنید و دوباره تماس بگیرید.",
    "body": (
        "<h2>نشانه</h2><p>تماس ورودی یا خروجی صدا ندارد یا پایان تماس طول می‌کشد.</p>"
        "<h2>علت</h2><p>ثبت تلفن، عبور صدا را تضمین نمی‌کند. محدودیت پخش مرورگر، قطع "
        "میکروفون، اختلال شبکه یا در دسترس نبودن رله می‌تواند صدا را متوقف کند.</p>"
        "<h2>رفع مشکل</h2><ol><li>در برگهٔ مالک تلفن اجازهٔ میکروفون را بدهید و بلندگو "
        "را بررسی کنید. اگر دکمهٔ پخش صدا دیده می‌شود آن را بزنید.</li>"
        "<li>اگر بستهٔ صوتی نمی‌رسد، تماس را قطع کنید. پس از اتصال دوبارهٔ تلفن "
        "تماس بگیرید. در صورت تکرار، زمان تماس و جهت مشکل را به پشتیبانی بدهید.</li>"
        "<li>مدیر شبکه دسترسی به <bdi dir='ltr'>TURN</bdi> و مسیر رفت و برگشت "
        "رله تا درگاه داخلی را بررسی کند.</li></ol>"
        "<h2>تأیید</h2><p>یک تماس ورودی و یک تماس خروجی بگیرید. در هر دو جهت صحبت کنید "
        "و بلافاصله پس از قطع، دوباره تماس بگیرید.</p>"
        "<h2>پیشگیری</h2><p>فقط یک برگه را برای تماس باز نگه دارید. پنل اعتبار موقت "
        "صدا را در پس‌زمینه به‌روزرسانی می‌کند و پیش از تماس میکروفون را باز نمی‌کند.</p>"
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
            "'published',163,now()) ON CONFLICT (slug) DO NOTHING"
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
