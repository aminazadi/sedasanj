"""Persist ASR shadow submissions and recovered results in the tenant database."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0211_asr_stream_shadow_jobs"
down_revision = "0210_messenger_turn_progress_help"
branch_labels = None
depends_on = None

TABLE = "asr_stream_shadow_jobs"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", postgresql.UUID(), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column(
            "call_id",
            postgresql.UUID(),
            sa.ForeignKey("calls.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("upload_id", postgresql.UUID(), nullable=False),
        sa.Column("asset_sha256", sa.Text(), nullable=False),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("remote_job_id", postgresql.UUID()),
        sa.Column("pipeline_version", sa.Text()),
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.Text()),
        sa.Column("result", postgresql.JSONB(none_as_null=True)),
    )
    op.create_index("ix_asr_stream_shadow_jobs_call_id", TABLE, ["call_id"])
    op.create_index(
        "ix_asr_stream_shadow_due",
        TABLE,
        ["tenant_id", "next_attempt_at", "id"],
        postgresql_where=sa.text("completed_at IS NULL"),
    )
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {TABLE} TO cbi_app")
    op.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {TABLE} FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        CREATE POLICY asr_stream_shadow_tenant ON {TABLE}
        USING (
            tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid
            OR current_setting('app.staff', true) = 'on'
        )
    """)


def downgrade() -> None:
    op.drop_table(TABLE)
