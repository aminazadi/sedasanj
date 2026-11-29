"""Reserve one in-flight webhook delivery per webhook, event and call.

`worker_notify` used to check "already delivered", POST and then insert an attempt row.
Two jobs for the same call could both pass the check and POST twice. The claim row is
now inserted before the request, with `status_code` and `error` both null; this partial
unique index makes that insert the claim point. Rows left in flight by a crashed worker
are released by the retry after `CLAIM_STALE_AFTER`, so they do not block forever.
"""

from alembic import op

revision = "0169_webhook_inflight_claim"
down_revision = "0168_jalase_credit_ledger"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE webhook_deliveries SET error = 'stale claim released' "
        "WHERE status_code IS NULL AND error IS NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_webhook_deliveries_inflight "
        "ON webhook_deliveries (webhook_id, event, "
        "COALESCE(call_id, '00000000-0000-0000-0000-000000000000'::uuid)) "
        "WHERE status_code IS NULL AND error IS NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_webhook_deliveries_inflight")
