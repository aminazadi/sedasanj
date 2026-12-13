"""Pin the original audio for automatically staged ASR shadow work."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0212_asr_stream_auto_shadow"
down_revision = "0211_asr_stream_shadow_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("asr_stream_shadow_jobs", sa.Column("auto_audio_id", postgresql.UUID()))
    op.add_column(
        "asr_stream_shadow_jobs",
        sa.Column("auto_staged", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    # Pending auto rows cannot run with the manual-only worker after downgrade.
    op.execute(
        "DELETE FROM asr_stream_shadow_jobs "
        "WHERE auto_audio_id IS NOT NULL AND completed_at IS NULL"
    )
    op.drop_column("asr_stream_shadow_jobs", "auto_staged")
    op.drop_column("asr_stream_shadow_jobs", "auto_audio_id")
