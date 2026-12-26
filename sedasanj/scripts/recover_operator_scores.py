"""Inspect recent missing scores. Run with PYTHONPATH=apps/api and --apply to rescore."""

import argparse
import asyncio
from collections import Counter
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select

from app.db import session_scope
from app.models import AnalysisRun, Call, OperatorCallScore
from app.services.operator_scoring import score_call


async def recover(tenant: UUID, hours: int, limit: int, apply: bool) -> None:
    latest = (
        select(AnalysisRun.id)
        .where(
            AnalysisRun.tenant_id == tenant,
            AnalysisRun.call_id == Call.id,
            AnalysisRun.status == "succeeded",
        )
        .order_by(AnalysisRun.created_at.desc(), AnalysisRun.id.desc())
        .correlate(Call)
        .limit(1)
        .scalar_subquery()
    )
    async with session_scope(tenant) as session:
        rows = (
            await session.execute(
                select(
                    Call.id,
                    OperatorCallScore.analysis_run_id,
                    OperatorCallScore.status,
                    Call.direction,
                    Call.agent_extension,
                    Call.pbx_evidence,
                )
                .join(OperatorCallScore, OperatorCallScore.call_id == Call.id)
                .where(
                    Call.tenant_id == tenant,
                    OperatorCallScore.tenant_id == tenant,
                    OperatorCallScore.analysis_run_id == latest,
                    OperatorCallScore.status.in_(("ineligible", "needs_review")),
                    OperatorCallScore.created_at >= datetime.now(UTC) - timedelta(hours=hours),
                    Call.call_type == "answered",
                )
                .order_by(OperatorCallScore.created_at.desc())
                .limit(limit)
            )
        ).all()
    counts: Counter[str] = Counter()
    for call_id, run_id, status, direction, extension, evidence in rows:
        if direction == "internal":
            counts["internal"] += 1
        elif apply and run_id:
            outcome = await score_call(tenant, call_id, run_id, retry_review=True)
            counts[outcome] += 1
        elif status == "needs_review":
            counts["needs_review"] += 1
        elif not extension or evidence == "ambiguous":
            counts["missing_or_ambiguous_extension"] += 1
        else:
            counts["ineligible_with_extension"] += 1
    print("Applied" if apply else "Dry run", dict(counts), "examined", len(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", type=UUID, required=True)
    parser.add_argument("--hours", type=int, default=48)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.limit <= 1000 or not 1 <= args.hours <= 8760:
        parser.error("Expected limit 1..1000 and hours 1..8760")
    asyncio.run(recover(args.tenant, args.hours, args.limit, args.apply))
