"""Durable data-extraction jobs for the export center."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0215_export_jobs"
down_revision = "0214_api_pricing"
branch_labels = None
depends_on = None

TABLE = "export_jobs"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "requested_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("format", sa.String(16), nullable=False, server_default=sa.text("'zip'")),
        sa.Column(
            "filters",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "options",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("status", sa.String(16), nullable=False, server_default=sa.text("'queued'")),
        sa.Column("progress_done", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("progress_total", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("item_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("size_bytes", sa.BigInteger()),
        sa.Column("object_key", sa.Text()),
        sa.Column("filename", sa.Text()),
        sa.Column("error_code", sa.Text()),
        sa.Column("error_detail", sa.Text()),
        sa.Column(
            "issues",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("idempotency_key", sa.String(128)),
        sa.Column("cancel_requested_at", sa.DateTime(timezone=True)),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True)),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "kind IN ('calls','meetings','reports')", name="export_jobs_kind_check"
        ),
        sa.CheckConstraint(
            "format IN ('zip','pdf','xlsx','md','csv','json')",
            name="export_jobs_format_check",
        ),
        sa.CheckConstraint(
            "status IN ('queued','running','succeeded','failed','canceled','expired')",
            name="export_jobs_status_check",
        ),
        sa.CheckConstraint(
            "progress_done >= 0 AND progress_total >= 0 AND item_count >= 0",
            name="export_jobs_progress_check",
        ),
        sa.UniqueConstraint(
            "tenant_id", "requested_by", "idempotency_key", name="export_jobs_idempotency_key"
        ),
    )
    op.create_index(
        "idx_export_jobs_tenant_created",
        TABLE,
        ["tenant_id", sa.text("created_at DESC")],
    )
    op.create_index(
        "idx_export_jobs_active",
        TABLE,
        ["status", "created_at"],
        postgresql_where=sa.text("status IN ('queued','running')"),
    )
    op.create_index(
        "idx_export_jobs_expiry",
        TABLE,
        ["expires_at"],
        postgresql_where=sa.text("expires_at IS NOT NULL"),
    )
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {TABLE} TO cbi_app")
    op.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {TABLE} FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        CREATE POLICY export_jobs_tenant ON {TABLE}
        USING (
            tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid
            OR current_setting('app.staff', true) = 'on'
        )
    """)


def downgrade() -> None:
    op.drop_table(TABLE)
