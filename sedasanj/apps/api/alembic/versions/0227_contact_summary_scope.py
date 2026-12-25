"""Allow the contact_summary scope in tenant AI instructions.

Revision ID: 0227_contact_summary_scope
Revises: 0226_deepseek_direct_provider_checks

The incoming-call contact summary path reuses the tenant_ai_instructions table
with a new ``contact_summary`` scope.
"""

from alembic import op

revision = "0227_contact_summary_scope"
down_revision = "0226_deepseek_direct_provider_checks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE tenant_ai_instructions DROP CONSTRAINT IF EXISTS tenant_ai_instructions_scope_check"
    )
    op.execute(
        "ALTER TABLE tenant_ai_instructions ADD CONSTRAINT tenant_ai_instructions_scope_check "
        "CHECK (scope IN ('coach','meeting','contact_summary'))"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE tenant_ai_instructions DROP CONSTRAINT IF EXISTS tenant_ai_instructions_scope_check"
    )
    op.execute(
        "ALTER TABLE tenant_ai_instructions ADD CONSTRAINT tenant_ai_instructions_scope_check "
        "CHECK (scope IN ('coach','meeting'))"
    )
