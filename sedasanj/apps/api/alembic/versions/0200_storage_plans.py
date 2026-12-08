"""Add storage catalog, pilot settings, and tenant-local accounting tables."""

import sqlalchemy as sa

from alembic import op

revision = "0200_storage_plans"
down_revision = "0199_platform_backup_runs"
branch_labels = None
depends_on = None

TENANT_TABLES = (
    "storage_terms",
    "storage_rollouts",
    "storage_reservations",
    "storage_managed_audio",
)
HELP_ARTICLE = {
    "slug": "storage-quota",
    "title": "فضای ذخیره‌سازی صوت",
    "action": "فضای هدیه، پلن و پاک‌سازی معوق را بررسی کنید و سپس دوباره تلاش کنید.",
    "html": (
        "<h2>علائم و علت</h2><p>ظرفیت صوت برای ارسال تازه کافی نیست یا نسخهٔ پلن تغییر کرده است.</p>"
        "<h2>رفع مشکل</h2><ol><li>در گزارش فضا، مانده و پاک‌سازی معوق را بررسی کنید.</li>"
        "<li>فایل مبدأ را نگه دارید. فضای آزاد ایجاد کنید یا ظرفیت اضافه بخرید.</li>"
        "<li>در خطای نسخهٔ پلن، فهرست را تازه و شرایط خرید را دوباره بررسی کنید.</li></ol>"
        "<h2>جلسه‌نگار و مرکز تلفن</h2><p>در جلسه‌نگار فایل محلی را نگه دارید. پس از آزادشدن فضا، "
        "صف ارسال همان جلسه را ادامه می‌دهد. در مرکز تلفن، کد "
        '<code dir="ltr">SS-UPL-1006</code> به فضای ابری مربوط است. '
        "صف را نگه دارید و پس از افزایش ظرفیت، ارسال موفق را در گزارش بررسی کنید.</p>"
        "<h2>پیگیری مدیر</h2><p>برای خرید فروشگاهی، نسخهٔ پلن و وضعیت خرید را بررسی کنید. "
        "در الگوهای پیامک می‌توانید هشدار پایان پلن، کاهش هدیه و نزدیک‌شدن به سقف را فعال کنید. "
        "برای بررسی حذف، ابتدا تعداد و حجم فایل‌های مشمول را در پیش‌نمایش ببینید.</p>"
        "<p>اگر بازیابی به‌دلیل اختلاف سوابق خرید فضا متوقف شد، نسخه‌ای را انتخاب کنید که "
        "تمام خریدها و بازپرداخت‌های این حساب را دارد و مرحلهٔ آزمایشی را دوباره اجرا کنید.</p>"
        "<h2>تأیید و پیشگیری</h2><p>پس از به‌روزرسانی مصرف یا فعال‌شدن خرید، "
        "با همان شناسه ارسال کنید."
        " ماندهٔ فضا و تاریخ پایان اعتبار را بررسی کنید.</p>"
    ),
}
ERRORS = {
    "storage_quota_exceeded": "فضای ابری برای ارسال صوت کافی نیست",
    "storage_plan_conflict": "نسخه یا دورهٔ پلن ذخیره‌سازی تغییر کرده است",
    "SS-UPL-1006": "ارسال ضبط تماس به‌دلیل پرشدن فضای ابری متوقف شده است",
    "TENANT_RESTORE_STORAGE_CONFLICT": "بازیابی سوابق خرید یا بازپرداخت فضای ابری را تغییر می‌دهد",
}


def upgrade() -> None:
    op.execute("""CREATE TABLE storage_plan_versions (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        product varchar(32) NOT NULL CHECK (product IN ('sedasanj','jalase_negar')),
        code varchar(32) NOT NULL,
        revision integer NOT NULL CHECK (revision > 0),
        name varchar(120) NOT NULL,
        capacity_bytes bigint NOT NULL CHECK (capacity_bytes > 0),
        price_toman bigint NOT NULL CHECK (price_toman > 0),
        term_days integer NOT NULL CHECK (term_days BETWEEN 1 AND 3650),
        web_enabled boolean NOT NULL DEFAULT true,
        retention_days integer CHECK (retention_days BETWEEN 1 AND 3650),
        delete_minute integer CHECK (delete_minute BETWEEN 0 AND 1439),
        status varchar(16) NOT NULL DEFAULT 'draft'
            CHECK (status IN ('draft','published','retired')),
        created_at timestamptz NOT NULL DEFAULT now(),
        published_at timestamptz, retired_at timestamptz,
        CHECK ((retention_days IS NULL) = (delete_minute IS NULL)),
        UNIQUE (product, code, revision)
    )""")
    op.execute("""CREATE UNIQUE INDEX uq_storage_plan_published
        ON storage_plan_versions(product, code) WHERE status = 'published'""")
    op.execute("""CREATE TABLE storage_terms (
        order_item_id uuid PRIMARY KEY REFERENCES order_items(id),
        tenant_id uuid NOT NULL REFERENCES tenants(id), plan_version_id uuid NOT NULL,
        capacity_bytes bigint NOT NULL CHECK (capacity_bytes > 0), retention_days integer,
        delete_minute integer, starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL,
        revoked_at timestamptz,
        CHECK (starts_at < ends_at)
    )""")
    op.execute(
        "CREATE INDEX idx_storage_term_window ON storage_terms(tenant_id, starts_at, ends_at)"
    )
    op.execute("""CREATE TABLE storage_rollouts (
        tenant_id uuid PRIMARY KEY REFERENCES tenants(id), checkout boolean NOT NULL DEFAULT false,
        enforce boolean NOT NULL DEFAULT false, retention boolean NOT NULL DEFAULT false,
        delete_enabled boolean NOT NULL DEFAULT false,
        gift_bytes bigint NOT NULL CHECK (gift_bytes >= 0),
        gift_revision integer NOT NULL CHECK (gift_revision >= 0),
        revision integer NOT NULL DEFAULT 1,
        pending_gift_bytes bigint CHECK (pending_gift_bytes >= 0), pending_gift_revision integer,
        gift_effective_at timestamptz,
        CHECK (retention OR NOT delete_enabled)
    )""")
    op.execute("""CREATE TABLE storage_reservations (
        tenant_id uuid NOT NULL REFERENCES tenants(id),
        object_key text NOT NULL, bucket text NOT NULL,
        bytes bigint NOT NULL CHECK (bytes > 0), expires_at timestamptz NOT NULL,
        PRIMARY KEY (tenant_id, object_key)
    )""")
    op.execute(
        "CREATE INDEX idx_storage_reservation_expiry ON storage_reservations(tenant_id, expires_at)"
    )
    op.execute("""CREATE TABLE storage_managed_audio (
        audio_id uuid PRIMARY KEY REFERENCES audio_objects(id) ON DELETE CASCADE,
        tenant_id uuid NOT NULL REFERENCES tenants(id), plan_version_id uuid,
        gift_revision integer CHECK (gift_revision >= 0), due_at timestamptz,
        queued_at timestamptz, next_attempt_at timestamptz, purged_at timestamptz,
        attempts integer NOT NULL DEFAULT 0,
        CHECK ((plan_version_id IS NULL) <> (gift_revision IS NULL))
    )""")
    op.execute(
        "CREATE INDEX idx_storage_media_due ON storage_managed_audio(tenant_id, due_at) "
        "WHERE due_at IS NOT NULL"
    )
    op.execute("""CREATE INDEX idx_storage_media_cleanup
        ON storage_managed_audio(tenant_id, next_attempt_at) WHERE purged_at IS NULL""")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON storage_plan_versions TO cbi_app")
    for table in TENANT_TABLES:
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO cbi_app")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        predicate = """tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid
            OR current_setting('app.staff', true) = 'on'"""
        op.execute(
            f"CREATE POLICY {table}_tenant ON {table} USING ({predicate}) WITH CHECK ({predicate})"
        )
    bind = op.get_bind()
    bind.execute(
        sa.text("""INSERT INTO help_articles
        (slug, title, summary, body_html, body_plain, kind, status, published_at)
        VALUES (:slug, :title, :action, :html, :action, 'error', 'published', now())
        ON CONFLICT (slug) DO NOTHING"""),
        HELP_ARTICLE,
    )
    for code, title in ERRORS.items():
        bind.execute(
            sa.text("""INSERT INTO help_error_codes
            (code, article_id, severity, title, quick_action, source)
            SELECT :code, id, :severity, :title, :action, :source
            FROM help_articles WHERE slug = :slug
            ON CONFLICT (code) DO NOTHING"""),
            {
                **HELP_ARTICLE,
                "code": code,
                "title": title,
                "severity": "warning" if code.startswith("SS-") else "error",
                "source": "module" if code.startswith("SS-") else "api",
            },
        )


def downgrade() -> None:
    bind = op.get_bind()
    for code in ERRORS:
        bind.execute(
            sa.text("""DELETE FROM help_error_codes WHERE code = :code AND article_id =
            (SELECT id FROM help_articles WHERE slug = :slug AND body_html = :html)"""),
            {**HELP_ARTICLE, "code": code},
        )
    bind.execute(
        sa.text("DELETE FROM help_articles WHERE slug = :slug AND body_html = :html"), HELP_ARTICLE
    )
    for table in reversed(TENANT_TABLES):
        op.drop_table(table)
    op.drop_table("storage_plan_versions")
