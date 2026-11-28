"""Claim a store purchase before verifying it, so two requests cannot grant it twice."""

import sqlalchemy as sa

from alembic import op

revision = "0166_jalase_store_claim"
down_revision = "0165_pipeline_stuck_help"
branch_labels = None
depends_on = None

SLUG = "jalase-negar-store-purchase"
CODE = "store_purchase_processing"


def upgrade() -> None:
    op.execute("ALTER TABLE store_purchases DROP CONSTRAINT IF EXISTS store_purchases_state_check")
    op.execute(
        "ALTER TABLE store_purchases ADD CONSTRAINT store_purchases_state_check "
        "CHECK (state IN ('pending','granting','granted','failed'))"
    )
    op.execute(
        "ALTER TABLE store_purchases ADD COLUMN updated_at timestamptz NOT NULL DEFAULT now()"
    )
    op.execute("ALTER TABLE store_purchases ADD COLUMN granted_at timestamptz")
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE help_articles SET "
            "body_html = body_html || '<p>اگر پیام «در حال ثبت» دیدید، یعنی همان خرید در همان "
            "لحظه در حال تأیید است. چند ثانیه صبر کنید و دوباره بررسی کنید؛ نیازی به خرید "
            "دوباره نیست.</p>', "
            "body_plain = body_plain || ' اگر پیام در حال ثبت دیدید، چند ثانیه صبر کنید و "
            "دوباره بررسی کنید؛ نیازی به خرید دوباره نیست.' "
            "WHERE slug = :slug"
        ),
        {"slug": SLUG},
    )
    bind.execute(
        sa.text(
            "INSERT INTO help_error_codes (code,source,severity,article_id,title,quick_action) "
            "SELECT :code,'api','error',id,'همین خرید در حال ثبت است.',"
            "'چند ثانیه صبر کنید و دوباره بررسی کنید؛ خرید دوباره لازم نیست.' "
            "FROM help_articles WHERE slug = :slug ON CONFLICT (code) DO NOTHING"
        ),
        {"code": CODE, "slug": SLUG},
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM help_error_codes WHERE code = :code"), {"code": CODE})
    op.execute("UPDATE store_purchases SET state = 'pending' WHERE state = 'granting'")
    op.execute("ALTER TABLE store_purchases DROP COLUMN IF EXISTS granted_at")
    op.execute("ALTER TABLE store_purchases DROP COLUMN IF EXISTS updated_at")
    op.execute("ALTER TABLE store_purchases DROP CONSTRAINT IF EXISTS store_purchases_state_check")
    op.execute(
        "ALTER TABLE store_purchases ADD CONSTRAINT store_purchases_state_check "
        "CHECK (state IN ('pending','granted'))"
    )
