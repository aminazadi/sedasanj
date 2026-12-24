"""Allow the DeepSeek direct provider in provider snapshot columns.

Revision ID: 0226_deepseek_direct_provider_checks
Revises: 0225_openai_direct_provider_checks

Execution snapshots (job, analysis run, transcript revision, knowledge vector)
record which provider produced them. DeepSeek direct adds a fifth value and the
rows written by the new provider would otherwise fail.
"""

from alembic import op

revision = "0226_deepseek_direct_provider_checks"
down_revision = "0225_openai_direct_provider_checks"
branch_labels = None
depends_on = None

_ALLOWED = "'aiservice','ninerouter_direct','bifrost_direct','openai_direct','deepseek_direct'"
_PREVIOUS = "'aiservice','ninerouter_direct','bifrost_direct','openai_direct'"

_PAIRS = (
    ("jobs", "ai_provider", "jobs_ai_provider_check"),
    ("analysis_runs", "ai_provider", "analysis_runs_ai_provider_check"),
    ("analysis_runs", "decision_provider", "analysis_runs_decision_provider_check"),
    ("transcript_revisions", "ai_provider", "transcript_revisions_ai_provider_check"),
    ("asr_transcript_revisions", "ai_provider", "asr_transcript_revisions_ai_provider_check"),
    ("call_knowledge", "embedding_provider", "call_knowledge_embedding_provider_check"),
    ("transcript_chunks", "embedding_provider", "transcript_chunks_embedding_provider_check"),
)


def _replace(allowed: str) -> None:
    for table, column, constraint in _PAIRS:
        op.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint}")
        op.execute(
            f"ALTER TABLE {table} ADD CONSTRAINT {constraint} CHECK ({column} IN ({allowed}))"
        )


def upgrade() -> None:
    _replace(_ALLOWED)


def downgrade() -> None:
    for table, column, _constraint in _PAIRS:
        op.execute(
            f"UPDATE {table} SET {column} = 'aiservice' WHERE {column} = 'deepseek_direct'"
        )
    _replace(_PREVIOUS)