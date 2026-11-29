"""jobs.ai_attempts: trail of the providers tried by a fallback chain

Revision ID: 0174_jobs_ai_attempts
Revises: 0173_bifrost_provider_checks
"""

from __future__ import annotations

from alembic import op

revision = "0174_jobs_ai_attempts"
down_revision = "0173_bifrost_provider_checks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS ai_attempts jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE jobs DROP COLUMN IF EXISTS ai_attempts")
