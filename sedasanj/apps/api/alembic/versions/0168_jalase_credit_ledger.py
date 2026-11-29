"""An append-only ledger for bought, gifted and spent Jalase-Negar tokens."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0168_jalase_credit_ledger"
down_revision = "0167_pipeline_retention_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "jalase_credit_ledger",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("delta_tokens", sa.BigInteger(), nullable=False),
        sa.Column("balance_after", sa.BigInteger(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("description", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "idempotency_key", name="jalase_credit_ledger_idem_key"
        ),
        sa.CheckConstraint("balance_after >= 0", name="jalase_credit_ledger_balance_check"),
    )
    op.create_index(
        "idx_jalase_credit_ledger_tenant_time",
        "jalase_credit_ledger",
        ["tenant_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("idx_jalase_credit_ledger_tenant_time", table_name="jalase_credit_ledger")
    op.drop_table("jalase_credit_ledger")
