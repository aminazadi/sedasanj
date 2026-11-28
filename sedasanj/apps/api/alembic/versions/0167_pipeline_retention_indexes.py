"""Index for per-call job lookups.

`_latest_job`, `mark_job` and `handle_failure` resolve the newest job of a given kind
for a call. The only call_id+kind index is partial on `queued`/`failed_retryable`, so
those lookups scanned every terminal job of that tenant's kind once a call finished,
and the reconciliation sweep does this for up to 200 calls every 30 seconds.
"""

from alembic import op

revision = "0167_pipeline_retention_indexes"
down_revision = "0166_jalase_store_claim"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_call_kind_created "
        "ON jobs (call_id, kind, created_at DESC)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_jobs_call_kind_created")
