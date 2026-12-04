"""Track automatic recovery attempts for terminal calls.

`failed_terminal` calls were never revisited. The recovery sweep now re-drives the ones
that can be fixed without a new credit hold (a finished analysis whose call row stayed
behind, or a transcript whose analysis failed). These two columns let the sweep back
off between attempts and stop after the cap, instead of retrying one broken call every
30 seconds forever.
"""

from alembic import op

revision = "0186_call_recovery"
down_revision = "0185_job_outbox_job_index"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE calls ADD COLUMN IF NOT EXISTS recovery_attempts integer NOT NULL DEFAULT 0"
    )
    op.execute("ALTER TABLE calls ADD COLUMN IF NOT EXISTS last_recovery_at timestamptz")


def downgrade() -> None:
    op.execute("ALTER TABLE calls DROP COLUMN IF EXISTS last_recovery_at")
    op.execute("ALTER TABLE calls DROP COLUMN IF EXISTS recovery_attempts")
