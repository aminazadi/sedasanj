"""Index the per-job outbox lookup that delivery checks perform.

`job_outbox` only had a pending-delivery index (`available_at` where dispatched is
NULL). Every read of "the newest delivery of this job" was therefore a sequential
scan of the whole table: the reconciler does one per stuck call, and after the deferral
fix every refused analysis does one too. In production (3.5 M rows) one reconciler pass
spent 18–29 s on those scans.

`CONCURRENTLY` keeps delivery inserts flowing while the index builds; the table is
written on every job stage. It cannot run inside a transaction block, hence the
autocommit block.
"""

from alembic import op

revision = "0185_job_outbox_job_index"
down_revision = "0184_logs_console_help"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_job_outbox_job_recent "
            "ON job_outbox (job_id, created_at DESC, id DESC)"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS idx_job_outbox_job_recent")
