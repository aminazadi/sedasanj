"""Messenger bots: report delivery and the assistant chat over Telegram/Bale/Rubika/Soroush.

Four control tables (a webhook arrives before the tenant is known, and bot tokens must never be
copied into a tenant database) and three tenant tables for the delivery ledger and chat links.
"""

from alembic import op

revision = "0175_messenger_tables"
down_revision = "0174_jobs_ai_attempts"
branch_labels = None
depends_on = None

# Eitaa is kept in the enum so it can be re-enabled without a migration; no adapter ships for it.
PLATFORMS = "'telegram','bale','rubika','eitaa','soroush'"
CHAT_TYPES = "'private','group','channel'"
FORMATS = "'pdf','markdown','xlsx'"
DELIVERY_STATUSES = "'pending','sending','sent','failed','skipped'"

# Children first on drop.
TENANT_TABLES = (
    "scheduled_report_deliveries",
    "messenger_chat_links",
    "messenger_bot_registrations",
)
CONTROL_TABLES = (
    "messenger_updates",
    "messenger_pair_codes",
    "messenger_links",
    "messenger_bots",
)


def _grant(table: str) -> None:
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO cbi_app")


def _rls(table: str) -> None:
    _grant(table)
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(f"""CREATE POLICY {table}_tenant_isolation ON {table}
        USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid
            OR current_setting('app.staff', true) = 'on')
        WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid
            OR current_setting('app.staff', true) = 'on')""")


def upgrade() -> None:
    op.execute(f"""CREATE TABLE messenger_bots (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid REFERENCES tenants(id) ON DELETE CASCADE,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        external_id varchar(64) NOT NULL,
        label varchar(120),
        token_secret text NOT NULL,
        token_hint varchar(8),
        webhook_secret text,
        status varchar(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
        created_by uuid,
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT messenger_bots_external_key UNIQUE (platform, external_id)
    )""")
    op.execute(
        "CREATE UNIQUE INDEX idx_messenger_bots_default ON messenger_bots (platform) "
        "WHERE tenant_id IS NULL AND status = 'active'"
    )
    op.execute("CREATE INDEX idx_messenger_bots_tenant ON messenger_bots (tenant_id, platform)")
    _grant("messenger_bots")

    # Cross-tenant routing index: an inbound update must resolve its tenant before any tenant
    # session can be opened, because row-level security forbids guessing.
    op.execute(f"""CREATE TABLE messenger_links (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
        user_id uuid NOT NULL,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        bot_id uuid NOT NULL REFERENCES messenger_bots(id) ON DELETE CASCADE,
        chat_id varchar(64) NOT NULL,
        chat_type varchar(16) NOT NULL CHECK (chat_type IN ({CHAT_TYPES})),
        status varchar(16) NOT NULL DEFAULT 'linked' CHECK (status IN ('linked','revoked')),
        linked_at timestamptz NOT NULL DEFAULT now(),
        revoked_at timestamptz
    )""")
    op.execute(
        "CREATE UNIQUE INDEX idx_messenger_links_chat ON messenger_links "
        "(platform, bot_id, chat_id) WHERE status = 'linked'"
    )
    op.execute("CREATE INDEX idx_messenger_links_user ON messenger_links (tenant_id, user_id)")
    _grant("messenger_links")

    op.execute(f"""CREATE TABLE messenger_pair_codes (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
        user_id uuid NOT NULL,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        bot_id uuid REFERENCES messenger_bots(id) ON DELETE CASCADE,
        code_hash text NOT NULL UNIQUE,
        expires_at timestamptz NOT NULL,
        used_at timestamptz,
        chat_id varchar(64),
        created_at timestamptz NOT NULL DEFAULT now()
    )""")
    op.execute(
        "CREATE INDEX idx_messenger_pair_codes_user ON messenger_pair_codes (user_id, created_at)"
    )
    _grant("messenger_pair_codes")

    # Dedupe ledger. Both Telegram and Bale redeliver an update on any non-2xx, so the claim has to
    # be an insert conflict rather than application state. No message content is stored here.
    op.execute(f"""CREATE TABLE messenger_updates (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid REFERENCES tenants(id) ON DELETE CASCADE,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        bot_key varchar(120) NOT NULL,
        update_id varchar(64) NOT NULL,
        status varchar(16) NOT NULL DEFAULT 'processing'
            CHECK (status IN ('processing','answered','ignored','failed')),
        error_code varchar(80),
        received_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT messenger_updates_key UNIQUE (platform, bot_key, update_id)
    )""")
    op.execute("CREATE INDEX idx_messenger_updates_received ON messenger_updates (received_at)")
    _grant("messenger_updates")

    op.execute(f"""CREATE TABLE messenger_bot_registrations (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
        control_bot_id uuid NOT NULL,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        external_id varchar(64) NOT NULL,
        label varchar(120),
        token_hint varchar(8),
        status varchar(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
        created_by uuid REFERENCES users(id) ON DELETE SET NULL,
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT messenger_bot_registrations_key UNIQUE (tenant_id, platform, external_id)
    )""")
    _rls("messenger_bot_registrations")

    op.execute(f"""CREATE TABLE messenger_chat_links (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
        user_id uuid REFERENCES users(id) ON DELETE CASCADE,
        control_link_id uuid NOT NULL,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        chat_id varchar(64) NOT NULL,
        chat_type varchar(16) NOT NULL CHECK (chat_type IN ({CHAT_TYPES})),
        title varchar(200),
        status varchar(16) NOT NULL DEFAULT 'linked' CHECK (status IN ('linked','revoked')),
        linked_at timestamptz NOT NULL DEFAULT now(),
        revoked_at timestamptz
    )""")
    op.execute(
        "CREATE UNIQUE INDEX idx_messenger_chat_links_chat ON messenger_chat_links "
        "(tenant_id, platform, chat_id) WHERE status = 'linked'"
    )
    _rls("messenger_chat_links")

    # The insert is the claim: one report run sends each (chat, format) exactly once, even when a
    # worker retry or a double-stage races it.
    op.execute(f"""CREATE TABLE scheduled_report_deliveries (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
        run_id uuid NOT NULL REFERENCES scheduled_report_runs(id) ON DELETE CASCADE,
        report_id uuid NOT NULL REFERENCES scheduled_reports(id) ON DELETE CASCADE,
        destination jsonb NOT NULL DEFAULT '{{}}'::jsonb,
        platform varchar(16) NOT NULL CHECK (platform IN ({PLATFORMS})),
        chat_id varchar(64) NOT NULL,
        chat_type varchar(16) NOT NULL CHECK (chat_type IN ({CHAT_TYPES})),
        recipient_label varchar(200),
        format varchar(16) NOT NULL CHECK (format IN ({FORMATS})),
        status varchar(16) NOT NULL DEFAULT 'pending'
            CHECK (status IN ({DELIVERY_STATUSES})),
        attempts integer NOT NULL DEFAULT 0,
        next_attempt_at timestamptz,
        provider_message_id varchar(128),
        file_id varchar(256),
        error_code varchar(80),
        error_detail text,
        sent_at timestamptz,
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT scheduled_report_deliveries_dedupe
            UNIQUE (run_id, platform, chat_id, format)
    )""")
    op.execute(
        "CREATE INDEX idx_scheduled_report_deliveries_due ON scheduled_report_deliveries "
        "(tenant_id, status, next_attempt_at)"
    )
    _rls("scheduled_report_deliveries")

    op.execute(
        "ALTER TABLE scheduled_reports ADD COLUMN IF NOT EXISTS delivery "
        "jsonb NOT NULL DEFAULT '{}'::jsonb"
    )
    op.execute("ALTER TABLE chat_conversations ADD COLUMN IF NOT EXISTS messenger_channel jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE chat_conversations DROP COLUMN IF EXISTS messenger_channel")
    op.execute("ALTER TABLE scheduled_reports DROP COLUMN IF EXISTS delivery")
    for table in (*TENANT_TABLES, *CONTROL_TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
