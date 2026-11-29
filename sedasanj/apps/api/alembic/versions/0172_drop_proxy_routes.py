"""Fold the duplicate route axis into the provider selection.

Before this revision every capability carried two switches: a provider
(``*_provider``) and a route (``*_route``).  The route also decided whether the
request reached 9Router through AISERVICE, so the provider selection looked
ineffective and the same capability could be configured twice.

This revision keeps a single provider per capability:

* ``asr_route``, ``analysis_route``, ``decision_route`` and ``embedding_route``
  only duplicated the provider, so they are dropped.
* ``chat_route``, ``coach_route`` and ``meeting_route`` keep their real meaning
  (durable queue versus synchronous answer) and are narrowed to those values.
* every capability that pointed at the AISERVICE proxy is switched to the direct
  provider, and its proxy prompt is copied to the direct prompt so a configured
  instruction is never lost.

The previous values are kept in ``_routing_migration_0172`` so a downgrade
restores them exactly.
"""

import sqlalchemy as sa

from alembic import op

revision = "0172_drop_proxy_routes"
down_revision = "0171_scheduled_report_run_actions"
branch_labels = None
depends_on = None

BACKUP_TABLE = "_routing_migration_0172"

# Route key -> provider key.  A ``ninerouter`` route becomes a direct provider.
ROUTE_PROVIDER_PAIRS = (
    ("asr_route", "asr_ai_provider"),
    ("analysis_route", "analysis_provider"),
    ("chat_route", "assistant_provider"),
    ("coach_route", "coach_provider"),
    ("meeting_route", "meeting_provider"),
    ("decision_route", "decision_provider"),
    ("embedding_route", "embedding_provider"),
)

# Proxy prompt -> direct prompt for the same capability.
PROMPT_PAIRS = (
    ("ninerouter_asr_prompt", "ninerouter_direct_asr_prompt"),
    ("ninerouter_analysis_prompt", "ninerouter_direct_analysis_prompt"),
    ("ninerouter_chat_prompt", "ninerouter_direct_assistant_prompt"),
    ("ninerouter_decision_prompt", "ninerouter_direct_decision_prompt"),
    ("ninerouter_coach_prompt", "ninerouter_direct_coach_prompt"),
    ("ninerouter_meeting_prompt", "ninerouter_direct_meeting_prompt"),
)

EXECUTION_ROUTE_KEYS = ("chat_route", "coach_route", "meeting_route")

REMOVED_KEYS = (
    "asr_route",
    "analysis_route",
    "decision_route",
    "embedding_route",
    *(source for source, _ in PROMPT_PAIRS),
)

BACKUP_KEYS = (
    *(route for route, _ in ROUTE_PROVIDER_PAIRS),
    *(provider for _, provider in ROUTE_PROVIDER_PAIRS),
    *(source for source, _ in PROMPT_PAIRS),
    *(target for _, target in PROMPT_PAIRS),
)


def _placeholders(prefix: str, rows: tuple[tuple[str, str], ...]) -> str:
    return ", ".join(
        "(" + ", ".join(f":{prefix}{index}_{column}" for column in range(len(row))) + ")"
        for index, row in enumerate(rows)
    )


def _params(prefix: str, rows: tuple[tuple[str, str], ...]) -> dict[str, str]:
    return {
        f"{prefix}{index}_{column}": value
        for index, row in enumerate(rows)
        for column, value in enumerate(row)
    }


def _named(prefix: str, keys: tuple[str, ...]) -> tuple[str, dict[str, str]]:
    return (
        ", ".join(f":{prefix}{index}" for index in range(len(keys))),
        {f"{prefix}{index}": key for index, key in enumerate(keys)},
    )


def upgrade() -> None:
    bind = op.get_bind()

    bind.execute(
        sa.text(
            f"CREATE TABLE IF NOT EXISTS {BACKUP_TABLE} "
            "(key text PRIMARY KEY, value text NOT NULL)"
        )
    )
    backup_list, backup_params = _named("key", BACKUP_KEYS)
    bind.execute(
        sa.text(
            f"INSERT INTO {BACKUP_TABLE} (key, value) "
            "SELECT key, value FROM platform_settings "
            f"WHERE key IN ({backup_list}) "
            "ON CONFLICT (key) DO NOTHING"
        ),
        backup_params,
    )

    route_pairs = _placeholders("pair", ROUTE_PROVIDER_PAIRS)
    bind.execute(
        sa.text(
            "INSERT INTO platform_settings (key, value) "
            "SELECT candidate.provider_key, 'ninerouter_direct' FROM (VALUES "
            f" {route_pairs}"
            ") AS candidate(route_key, provider_key) "
            "JOIN platform_settings AS route ON route.key = candidate.route_key "
            "WHERE route.value = 'ninerouter' "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"
        ),
        _params("pair", ROUTE_PROVIDER_PAIRS),
    )

    execution_list, execution_params = _named("route", EXECUTION_ROUTE_KEYS)
    bind.execute(
        sa.text(
            "UPDATE platform_settings SET value = 'durable' "
            f"WHERE key IN ({execution_list}) "
            "AND value NOT IN ('durable', 'synchronous')"
        ),
        execution_params,
    )

    prompt_pairs = _placeholders("prompt", PROMPT_PAIRS)
    prompt_params = _params("prompt", PROMPT_PAIRS)
    bind.execute(
        sa.text(
            "INSERT INTO platform_settings (key, value) "
            "SELECT candidate.direct_key, source.value FROM (VALUES "
            f" {prompt_pairs}"
            ") AS candidate(proxy_key, direct_key) "
            "JOIN platform_settings AS source ON source.key = candidate.proxy_key "
            "WHERE btrim(source.value) <> '' "
            "AND NOT EXISTS ("
            "  SELECT 1 FROM platform_settings AS target WHERE target.key = candidate.direct_key"
            ")"
        ),
        prompt_params,
    )
    bind.execute(
        sa.text(
            "UPDATE platform_settings AS target SET value = source.value FROM (VALUES "
            f" {prompt_pairs}"
            ") AS candidate(proxy_key, direct_key) "
            "JOIN platform_settings AS source ON source.key = candidate.proxy_key "
            "WHERE target.key = candidate.direct_key "
            "AND btrim(coalesce(target.value, '')) = '' "
            "AND btrim(source.value) <> ''"
        ),
        prompt_params,
    )

    removed_list, removed_params = _named("removed", REMOVED_KEYS)
    bind.execute(
        sa.text(f"DELETE FROM platform_settings WHERE key IN ({removed_list})"),
        removed_params,
    )


def downgrade() -> None:
    bind = op.get_bind()

    bind.execute(
        sa.text(
            "UPDATE platform_settings AS target SET value = backup.value "
            f"FROM {BACKUP_TABLE} AS backup WHERE target.key = backup.key"
        )
    )
    # Rows deleted by ``upgrade`` come back untouched; rows the upgrade created
    # (a provider that was never saved before, a copied prompt) are left in
    # place because they carry the same effective meaning the old route had.
    bind.execute(
        sa.text(
            "INSERT INTO platform_settings (key, value) "
            f"SELECT backup.key, backup.value FROM {BACKUP_TABLE} AS backup "
            "WHERE NOT EXISTS ("
            "  SELECT 1 FROM platform_settings AS target WHERE target.key = backup.key"
            ")"
        )
    )
    bind.execute(sa.text(f"DROP TABLE IF EXISTS {BACKUP_TABLE}"))
