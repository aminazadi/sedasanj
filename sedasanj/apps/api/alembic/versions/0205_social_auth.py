"""Add control-plane social authentication and the sign-in help article."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0205_social_auth"
down_revision = "0204_negin_sms"
branch_labels = None
depends_on = None

SLUG = "social-auth"
CODES = (
    "social_auth_unavailable",
    "social_auth_expired",
    "social_auth_conflict",
    "social_auth_email",
)


def upgrade() -> None:
    op.execute("SELECT set_config('app.staff', 'on', true)")
    op.add_column("users", sa.Column("identity_product", sa.String(32)))
    op.execute(
        "UPDATE users AS u SET identity_product = t.product "
        "FROM tenants AS t WHERE t.id = u.tenant_id"
    )
    op.alter_column("users", "identity_product", nullable=False)
    op.create_unique_constraint("tenants_id_product_key", "tenants", ["id", "product"])
    op.create_foreign_key(
        "users_identity_product_fkey",
        "users",
        "tenants",
        ["tenant_id", "identity_product"],
        ["id", "product"],
    )
    op.execute(
        """
        CREATE FUNCTION set_user_identity_product() RETURNS trigger LANGUAGE plpgsql
        SET search_path = pg_catalog, public AS $$
        BEGIN
            SELECT product INTO NEW.identity_product FROM public.tenants WHERE id = NEW.tenant_id;
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER users_identity_product_sync BEFORE INSERT OR UPDATE OF tenant_id, "
        "identity_product ON users FOR EACH ROW EXECUTE FUNCTION set_user_identity_product()"
    )
    op.create_index("users_product_email_key", "users", ["identity_product", "email"], unique=True)
    op.drop_index("users_email_global_key", table_name="users")
    op.create_table(
        "social_auth_flows",
        sa.Column("id", postgresql.UUID(), primary_key=True),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("surface", sa.String(16), nullable=False),
        sa.Column("proof", sa.String(64), nullable=False),
        sa.Column("state", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data", postgresql.JSONB(), nullable=False),
    )
    op.create_index("ix_social_auth_flows_expires_at", "social_auth_flows", ["expires_at"])
    op.create_table(
        "social_auth_links",
        sa.Column("id", postgresql.UUID(), primary_key=True),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("realm", sa.String(16), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("user_id", postgresql.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column(
            "staff_id", postgresql.UUID(), sa.ForeignKey("staff_users.id", ondelete="CASCADE")
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("provider", "realm", "subject"),
        sa.UniqueConstraint("provider", "user_id"),
        sa.UniqueConstraint("provider", "staff_id"),
        sa.CheckConstraint(
            "(realm = 'staff' AND staff_id IS NOT NULL AND user_id IS NULL) OR "
            "(realm IN ('sedasanj','jalase_negar') AND user_id IS NOT NULL AND staff_id IS NULL)",
            name="social_auth_link_owner",
        ),
    )
    for table in ("social_auth_flows", "social_auth_links"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_staff ON {table} FOR ALL "
            "USING (current_setting('app.staff', true) = 'on') "
            "WITH CHECK (current_setting('app.staff', true) = 'on')"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO cbi_app")
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO help_articles (slug, category_id, title, summary, body_html, body_plain, "
            "kind, status, position, published_at) "
            "SELECT :slug, id, :title, :summary, :body, :summary, "
            "'article', 'published', 12, now() "
            "FROM help_categories WHERE slug = 'plans-and-billing' ON CONFLICT (slug) DO NOTHING"
        ),
        {
            "slug": SLUG,
            "title": "ورود و اتصال حساب اجتماعی",
            "summary": "روش ورود، اتصال حساب قبلی و رفع خطاهای تأیید.",
            "body": "<ol><li>در فرم ورود سرویس را انتخاب و تأیید کنید.</li>"
            "<li>اگر درخواست منقضی شد، از همان فرم دوباره شروع کنید.</li>"
            "<li>برای حساب قبلی، با شمارهٔ ثبت‌شده وارد شوید و سازمان خود را انتخاب کنید. "
            "اتصال را در پروفایل بررسی کنید.</li>"
            "<li>برای ثبت‌نام، شماره و ایمیل خود را تأیید کنید. اگر ایمیل نمی‌رسد، "
            "پوشهٔ هرزنامه را بررسی کنید و دوباره کد بگیرید.</li>"
            "<li>اگر گزینهٔ سرویس در دسترس نیست با یکی از روش‌های دیگر وارد شوید.</li></ol>"
            "<h2>راه‌اندازی در ادمین</h2>"
            "<p>در تنظیمات «ورود اجتماعی»، ابتدا فرستنده و SMTP را ذخیره کنید. "
            "آدرس بازگشت هر سرویس را در کنسول همان سرویس ثبت کنید. "
            "در تلگرام از بخش Login Widget در BotFather و الگوریتم RS256 استفاده کنید. "
            "برای بله از بازوی اختصاصی بدون وب‌هوک استفاده و دریافت کد را آزمایش کنید.</p>",
        },
    )
    for code in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO help_error_codes "
                "(code, article_id, source, severity, title, quick_action) "
                "SELECT :code, id, 'api', 'warning', 'ورود اجتماعی', "
                "'دوباره از فرم ورود شروع کنید یا حساب متصل را در پروفایل بررسی کنید.' "
                "FROM help_articles WHERE slug = :slug ON CONFLICT (code) DO NOTHING"
            ),
            {"code": code, "slug": SLUG},
        )


def downgrade() -> None:
    op.execute(
        "DELETE FROM help_error_codes WHERE article_id IN "
        "(SELECT id FROM help_articles WHERE slug = 'social-auth')"
    )
    op.execute("DELETE FROM help_articles WHERE slug = 'social-auth'")
    op.execute("DELETE FROM platform_settings WHERE key LIKE 'social.%'")
    op.drop_table("social_auth_links")
    op.drop_table("social_auth_flows")
    # Duplicate addresses created across products must be resolved before rolling back.
    op.execute("CREATE UNIQUE INDEX users_email_global_key ON users (lower(email::text))")
    op.drop_index("users_product_email_key", table_name="users")
    op.execute("DROP TRIGGER users_identity_product_sync ON users")
    op.execute("DROP FUNCTION set_user_identity_product()")
    op.drop_constraint("users_identity_product_fkey", "users", type_="foreignkey")
    op.drop_constraint("tenants_id_product_key", "tenants", type_="unique")
    op.drop_column("users", "identity_product")
