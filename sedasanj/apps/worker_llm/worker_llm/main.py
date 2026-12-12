from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from arq import Retry
from arq.connections import RedisSettings
from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from app.config import Settings, get_settings
from app.db import (
    TenantDatabaseUnavailable,
    control_session_scope,
    dispose_engine,
    resolve_tenant_for_call,
    session_scope,
)
from app.deps import Principal
from app.logging import configure_logging, log_context
from app.metrics import (
    assistant_socket_run_seconds,
    llm_json_failures_total,
    messenger_assistant_turns_total,
    start_metrics_server,
)
from app.models import (
    AnalysisRun,
    AssistantRun,
    AssistantToolRun,
    Call,
    CallInsight,
    ChatConversation,
    ChatMessage,
    Job,
    JobOutbox,
    Tenant,
    TenantBalanceCache,
    Transcript,
    User,
)
from app.routers.assistant import _generate_conversation_title, _tool_run_payload, stream_message
from app.schemas import (
    AssistantMessageAttachments,
    ChatMessageCreate,
    ChatMessageOut,
    ExtractionResult,
)
from app.sentiment import merge_sentiment_profile
from app.services import (
    analysis_capacity,
    analysis_runs,
    assistant_socket,
    billing,
    follow_up_tasks,
    knowledge,
    outbox,
    pipeline,
    processing_events,
    progress,
    queue,
    sales_insights,
)
from app.services.ai_gateways import is_direct
from app.services.ai_usage import set_ai_feature
from app.services.llm_chain import (
    ChainExhausted,
    ChainStep,
    deadline_after,
    ordered_steps,
    parse_chain,
    should_fallback,
    step_budget,
)
from app.services.messenger import assistant as messenger_assistant
from app.services.messenger import ingress as messenger_ingress
from app.services.messenger import progress as messenger_progress
from app.services.messenger import registry as messenger_registry
from app.services.messenger.turns import ChatTurns
from app.services.operator_coaching import coach_call, request_coaching
from app.services.operator_scoring import score_call
from app.services.organization_memory import append_untrusted_context
from app.services.platform import effective_models, resolve_provider_settings
from app.services.provider_errors import classify_failure
from app.services.scheduled_reports import generate_scheduled_report
from worker_llm.chunking import plan_chunks
from worker_llm.client import LlmClient, build_client, extract_json, load_run_prompt
from worker_llm.correction import poll_transcript_correction, start_transcript_correction
from worker_llm.durable import (
    advance_analysis_step,
    poll_analysis_step,
    start_analysis,
    submit_analysis_step,
)
from worker_llm.prompts import build_repair_request, with_call_context

logger = logging.getLogger(__name__)

MAP_INSTRUCTION = (
    "این بخشی از یک مکالمه تلفنی فارسی است. آن را در حداکثر ۵ جمله فارسی خلاصه کن "
    "و نکات کلیدی، مبالغ، تاریخ‌ها و کارهای قابل پیگیری را حفظ کن. فقط متن خلاصه را بنویس."
)
REDUCE_HEADER = "خلاصه بخش‌های مکالمه (به ترتیب):"


def _claimable_call_statuses(*, reanalysis: bool, recovery: bool) -> tuple[str, ...]:
    if reanalysis:
        # Reanalysis is queued after the API has made the call visibly in-progress.
        # Job-row ownership prevents a duplicate delivery from also accepting it.
        return pipeline.REANALYSIS_STATES
    if recovery:
        return ("transcribed", "failed_retryable", "analyzing")
    return ("transcribed", "failed_retryable")


def _claimable_job_statuses(*, recovery: bool) -> tuple[str, ...]:
    if recovery:
        return ("queued", "failed_retryable", "running")
    return ("queued", "failed_retryable")


def deferral_delay_seconds(defer_count: int) -> int:
    """Grow the re-check delay while a call waits for an analysis slot.

    A blocked call used to re-stage itself every 5 seconds, forever: a dozen calls
    waiting produced ~150 new outbox rows a minute and gave each one a worker pass
    that could only defer again. 5s, 10s, 20s, then 30s keeps a freed slot
    responsive without turning admission polling into the main workload.
    """
    delay = 5
    for _ in range(max(defer_count - 1, 0)):
        delay *= 2
    return min(delay, 30)


def _status_after_successful_reanalysis(previous_status: str | None) -> str:
    """Return the user-visible state after a reanalysis has produced an insight.

    Reanalysis normally restores a settled state such as ``complete`` or
    ``billed``.  A failed state is different: retaining it after a successful
    run leaves the call page reporting a stale failure even though the new
    insight is available.  Such calls have no successful state to restore, so
    mark them complete without charging a second time.
    """
    if previous_status and not previous_status.startswith("failed"):
        return previous_status
    return "complete"


async def _report(tenant_id: UUID, call_id: UUID, pct: int, detail: str) -> None:
    async with session_scope(tenant_id) as session:
        await progress.report(
            session,
            call_id=call_id,
            tenant_id=tenant_id,
            pct=pct,
            detail=detail,
            kind="llm",
        )


async def _map_reduce_text(
    client: LlmClient, chunks: list[str], extra_reduce: bool, model: str
) -> str:
    set_ai_feature("analysis")
    summaries: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        summary = await client.complete(MAP_INSTRUCTION, chunk, json_object=False, model=model)
        summaries.append(f"[بخش {index}] {summary.strip()}")
    joined = f"{REDUCE_HEADER}\n" + "\n".join(summaries)
    if extra_reduce:
        condensed = await client.complete(MAP_INSTRUCTION, joined, json_object=False, model=model)
        joined = f"{REDUCE_HEADER}\n{condensed.strip()}"
    return joined


async def _extract(
    client: LlmClient, system: str, body: str, model: str
) -> tuple[ExtractionResult, str]:
    set_ai_feature("analysis")
    raw = await client.complete(system, body, model=model)
    try:
        return ExtractionResult.model_validate(extract_json(raw)), raw
    except (ValidationError, ValueError, json.JSONDecodeError) as first:
        llm_json_failures_total.labels(stage="first").inc()
        logger.warning("llm json invalid, attempting one repair", extra={"extra_fields": {}})
        repair_system, repair_body = build_repair_request(raw)
        repaired = await client.complete(repair_system, repair_body, model=model)
        try:
            return ExtractionResult.model_validate(extract_json(repaired)), repaired
        except (ValidationError, ValueError, json.JSONDecodeError) as second:
            llm_json_failures_total.labels(stage="repair").inc()
            raise RuntimeError(
                f"llm json invalid after repair: {second!r} (first: {first!r})"
            ) from second


async def _run_model_analysis(
    *,
    client: LlmClient | None,
    runtime: Settings,
    tenant_id: UUID,
    call_id: UUID,
    text: str,
    prompt_version: str,
    system_prompt: str | None,
    memory_context: str | None,
    model: str,
    run_id: UUID,
) -> tuple[ExtractionResult, str]:
    owned_client = False
    if runtime.llm_client != "fixture" or client is None:
        client = build_client(runtime, request_namespace=str(run_id))
        owned_client = True
    try:
        await _report(tenant_id, call_id, 62, "در حال آماده‌سازی متن مکالمه")
        await _report(tenant_id, call_id, 68, "متن آماده شد؛ در حال برنامه‌ریزی تحلیل")
        system = append_untrusted_context(
            load_run_prompt(prompt_version, system_prompt), memory_context or "", "analysis"
        )
        plan = plan_chunks(text)
        body = (
            plan.chunks[0]
            if plan.strategy == "single"
            else await _map_reduce_text(client, plan.chunks, plan.extra_reduce, model)
        )
        await _report(tenant_id, call_id, 76, "در حال استخراج نتیجه ساختاریافته")
        return await _extract(client, system, body, model)
    finally:
        if owned_client:
            await client.close()


async def _analysis_steps(run: AnalysisRun | None) -> list[ChainStep]:
    """Ordered analysis steps: the configured chain, or the single selected provider."""
    async with session_scope(None, staff=True) as session:
        values = await effective_models(session)
    pinned = run.ai_provider if run is not None and is_direct(run.ai_provider) else None
    return ordered_steps(values, "analysis", resume_from=pinned)


def _attempt(step: ChainStep, exc: BaseException) -> dict[str, object]:
    return {
        "provider": step.provider,
        "model": step.model,
        "mode": step.mode,
        "label": step.label,
        "code": str(getattr(exc, "code", type(exc).__name__)),
        "detail": str(getattr(exc, "detail", exc))[:300],
        "retryable": bool(getattr(exc, "retryable", True)),
    }


async def _record_attempts(
    tenant_id: UUID, call_id: UUID, attempts: list[dict[str, object]]
) -> None:
    """Persist the fallback trail so the admin panel can explain what was tried."""
    if not attempts:
        return
    async with session_scope(tenant_id) as session:
        await session.execute(
            update(Job)
            .where(
                Job.call_id == call_id,
                Job.tenant_id == tenant_id,
                Job.kind == "llm",
            )
            .values(ai_attempts=[dict(item) for item in attempts])
        )


@dataclass
class _ChainOutcome:
    """What the analysis chain produced: an answer, a queued durable run, or nothing."""

    step: ChainStep | None = None
    result: ExtractionResult | None = None
    raw: str = ""
    durable: bool = False
    attempts: list[dict[str, object]] = field(default_factory=list)
    remaining_steps: list[ChainStep] = field(default_factory=list)


async def _run_chain(
    steps: list[ChainStep],
    *,
    deadline: float,
    run_step: Callable[[ChainStep, float], Awaitable[tuple[ExtractionResult, str]]],
    on_failure: Callable[[ChainStep, list[dict[str, object]]], Awaitable[None]],
) -> _ChainOutcome:
    """Walk the chain until a step answers, a durable step takes over, or every step fails.

    A durable step hands the run to the AISERVICE queue, so the caller returns immediately.
    Failures that another provider cannot fix (invalid request, truncated answer) are raised
    at once; everything else moves on to the next step within the shared deadline.
    """
    attempts: list[dict[str, object]] = []
    for index, step in enumerate(steps):
        if step.mode == "durable":
            return _ChainOutcome(
                step=step, durable=True, attempts=attempts, remaining_steps=steps[index + 1 :]
            )
        try:
            budget = step_budget(deadline, len(steps) - index)
            result, raw = await run_step(step, budget)
        except Exception as exc:
            attempts.append(_attempt(step, exc))
            await on_failure(step, list(attempts))
            if index == len(steps) - 1 or not should_fallback(exc):
                raise
            logger.warning(
                "analysis step failed, trying the next provider",
                extra={"extra_fields": {"provider": step.provider, "code": attempts[-1]}},
            )
            continue
        return _ChainOutcome(step=step, result=result, raw=raw, attempts=attempts)
    raise ChainExhausted("analysis", attempts)


async def analyze_call(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    owner = uuid4()
    leased_jobs: list[UUID] = []
    result = None
    try:
        result = await _analyze_call(ctx, payload, owner=owner, leased_jobs=leased_jobs)
        return result
    finally:
        if leased_jobs and result != "analysis_steps_queued":
            await analysis_capacity.release(leased_jobs[0], owner)


async def _analyze_call(
    ctx: dict[str, Any],
    payload: dict[str, Any],
    *,
    owner: UUID,
    leased_jobs: list[UUID],
) -> str:
    call_id = UUID(str(payload["call_id"]))
    run_id_raw = payload.get("analysis_run_id")
    reanalysis = bool(payload.get("reanalysis", False))
    recovery = bool(payload.get("recovery", False))
    defer_count = int(payload.get("defer_count") or 0)
    previous_status_raw = payload.get("previous_status")
    client: LlmClient | None = ctx.get("client")
    tenant_hint = UUID(str(payload["tenant_id"])) if payload.get("tenant_id") else None
    tenant_id = await resolve_tenant_for_call(call_id, tenant_hint)
    if tenant_id is None:
        return "missing"
    async with session_scope(tenant_id) as session:
        call = await session.get(Call, call_id)
        if call is None:
            return "missing"
        prior_status = call.status
    log_context(tenant_id=str(tenant_id), call_id=str(call_id))

    # §11 reanalysis re-runs a finished call: it must not re-bill and must restore the state.
    expected = _claimable_call_statuses(reanalysis=reanalysis, recovery=recovery)
    claimable_job_statuses = _claimable_job_statuses(recovery=recovery)

    deferred_outbox_id: UUID | None = None
    async with session_scope(tenant_id) as session:
        tenant = await session.get(Tenant, tenant_id)
        tenant_limit = (
            tenant.max_concurrent_jobs
            if tenant is not None
            else get_settings().max_concurrent_llm_submissions
        )
        queued_job = await pipeline.lock_job_for_claim(
            session,
            tenant_id=tenant_id,
            call_id=call_id,
            kind="llm",
            expected=claimable_job_statuses,
        )
        if queued_job is None:
            # The newest row may already be running or succeeded while an older
            # duplicate is still queued and blocking global admission.
            await pipeline.close_queued_duplicates(
                session, tenant_id=tenant_id, call_id=call_id, kind="llm"
            )
            return "skipped"
        if payload.get("job_id") and str(queued_job.id) != payload["job_id"]:
            return "superseded"
        delivery_id = outbox.delivery_row_id(ctx.get("job_id"))
        if delivery_id is not None:
            newest = await outbox.newest_delivery_id(session, queued_job.id)
            if newest is not None and newest != delivery_id:
                return "superseded"
        await pipeline.supersede_older_queued_jobs(session, keep=queued_job)
        has_tenant_slot = await pipeline.concurrency_slot_free(
            session, tenant_id, tenant_limit, kind="llm", exclude_job_id=queued_job.id
        )
        limit = (await resolve_provider_settings(session)).analysis_concurrency
        has_global_slot = has_tenant_slot and await pipeline.global_analysis_slot_free(
            session, job_id=queued_job.id, limit=limit
        )
        if has_global_slot:
            has_global_slot = await analysis_capacity.acquire(
                queued_job.id, tenant_id, owner, limit
            )
            if has_global_slot:
                leased_jobs.append(queued_job.id)
        if not has_global_slot:
            next_defer_count = defer_count + 1
            deferred_outbox_id = await outbox.stage_deferral(
                session,
                job_id=queued_job.id,
                delivery_id=outbox.delivery_row_id(ctx.get("job_id")),
                tenant_id=tenant_id,
                call_id=call_id,
                kind="llm",
                analysis_run_id=UUID(str(run_id_raw)) if run_id_raw else None,
                reanalysis=reanalysis,
                previous_status=str(previous_status_raw) if previous_status_raw else None,
                recovery=recovery,
                defer_count=next_defer_count,
                available_at=datetime.now(UTC)
                + timedelta(seconds=deferral_delay_seconds(next_defer_count)),
            )
            if deferred_outbox_id is None:
                # A duplicate delivery of an older row: the newest delivery already owns
                # the next attempt, and every extra chain only lengthens the queue.
                logger.info("superseded delivery skipped its deferral")
                return "superseded"
        else:
            claimed = await pipeline.claim_call(
                session,
                call_id,
                tenant_id=tenant_id,
                expected=expected,
                next_status="analyzing",
            )
            if claimed is None:
                # The call already moved past this job. Closing the queued row stops it
                # from being the globally oldest candidate and blocking every analysis.
                await pipeline.close_unclaimable_job(session, queued_job)
                logger.info("llm call state is not claimable")
                return "skipped"
            transcript = (
                await session.execute(
                    select(Transcript).where(
                        Transcript.call_id == call_id, Transcript.tenant_id == tenant_id
                    )
                )
            ).scalar_one_or_none()
            if transcript is None:
                raise RuntimeError("call has no transcript")
            text = with_call_context(
                transcript.corrected_text or transcript.full_text, claimed.direction
            )
            duration_ms = claimed.duration_ms
            previous_status = (
                str(previous_status_raw)
                if reanalysis and previous_status_raw
                else (prior_status if reanalysis and prior_status != "analyzing" else None)
            )
            run = (
                await _load_run(session, call_id, tenant_id, run_id_raw)
                if run_id_raw
                else (
                    await session.execute(
                        select(AnalysisRun)
                        .where(
                            AnalysisRun.call_id == call_id,
                            AnalysisRun.tenant_id == tenant_id,
                        )
                        .order_by(AnalysisRun.created_at.desc())
                        .limit(1)
                    )
                ).scalar_one_or_none()
            )
            if run is None:
                run = await analysis_runs.create(
                    session, tenant_id=tenant_id, call_id=call_id, status="pending"
                )
                session.add(run)
                await session.flush()
            await analysis_runs.ensure_snapshot(session, run)
            run.status = "running"
            run_id = run.id
            prompt_version = run.prompt_version
            run_system_prompt = run.system_prompt
            run_memory_context = run.memory_context
            await pipeline.mark_job(
                session, tenant_id=tenant_id, call_id=call_id, kind="llm", status="running"
            )
    if deferred_outbox_id is not None:
        await outbox.dispatch_one(deferred_outbox_id, tenant_id)
        return "deferred"

    try:
        settings = get_settings()
        assert run is not None
        resumed = parse_chain((run.result or {}).get("_resume_chain", []))
        steps = resumed or await _analysis_steps(run)
        deadline = deadline_after(max(settings.analysis_timeout_seconds, 60.0))

        async def run_step(step: ChainStep, budget: float) -> tuple[ExtractionResult, str]:
            async with session_scope(None, staff=True) as session:
                runtime = await resolve_provider_settings(
                    session,
                    capability="analysis",
                    provider_override=step.provider,
                    model_override=step.model,
                )
            async with asyncio.timeout(budget):
                return await _run_model_analysis(
                    client=client,
                    runtime=runtime,
                    tenant_id=tenant_id,
                    call_id=call_id,
                    text=text,
                    prompt_version=prompt_version,
                    system_prompt=run_system_prompt,
                    memory_context=run_memory_context,
                    model=runtime.llm_model,
                    run_id=run_id,
                )

        async def record_failure(step: ChainStep, attempts: list[dict[str, object]]) -> None:
            await _record_attempts(tenant_id, call_id, attempts)

        outcome = await _run_chain(
            steps, deadline=deadline, run_step=run_step, on_failure=record_failure
        )
        if outcome.durable:
            assert outcome.step is not None
            return await start_analysis(
                tenant_id=tenant_id,
                call_id=call_id,
                run_id=run_id,
                text=text,
                duration_ms=duration_ms,
                reanalysis=reanalysis,
                previous_status=previous_status,
                job_id=queued_job.id,
                capacity_owner=owner,
                provider=outcome.step,
                remaining_steps=outcome.remaining_steps,
            )
        if outcome.result is None or outcome.step is None:
            raise ChainExhausted("analysis", outcome.attempts)
        result = outcome.result
        raw = outcome.raw
        chosen = outcome.step

        notify_outbox_id: UUID | None = None
        async with session_scope(tenant_id) as session:
            # Keep the lock order consistent with claim/failure paths (job, then call).
            # The status is not externally visible until this whole transaction commits.
            await pipeline.mark_job(
                session, tenant_id=tenant_id, call_id=call_id, kind="llm", status="succeeded"
            )
            run = (
                await session.execute(
                    select(AnalysisRun).where(
                        AnalysisRun.id == run_id, AnalysisRun.tenant_id == tenant_id
                    )
                )
            ).scalar_one_or_none()
            if run is not None:
                run.raw_output = raw
                run.ai_provider = chosen.provider
                run.llm_model = chosen.model or run.llm_model
                run.result = result.model_dump(mode="json")
                run.status = "succeeded"

            insight = (
                await session.execute(
                    select(CallInsight).where(
                        CallInsight.call_id == call_id, CallInsight.tenant_id == tenant_id
                    )
                )
            ).scalar_one_or_none()
            if insight is None:
                insight = CallInsight(call_id=call_id, tenant_id=tenant_id)
                session.add(insight)
            insight.summary = result.summary
            insight.keywords = result.keywords
            insight.sentiment = result.sentiment.overall
            insight.sentiment_score = result.sentiment.score
            text_profile = result.sentiment.profile().text
            assert text_profile is not None
            insight.sentiment_profile = merge_sentiment_profile(
                insight.sentiment_profile,
                text=text_profile.model_dump(mode="json"),
            )
            insight.intent = result.intent
            insight.topics = result.topics
            insight.ner = result.ner.model_dump(mode="json")
            insight.action_items = result.action_items
            await sales_insights.sync_from_extraction(
                session,
                tenant_id=tenant_id,
                call_id=call_id,
                analysis_run_id=run_id,
                result=result,
            )
            await session.flush()
            await knowledge.index_call(session, tenant_id, call_id)

            call = (
                await session.execute(
                    select(Call).where(Call.id == call_id, Call.tenant_id == tenant_id)
                )
            ).scalar_one_or_none()
            if call is not None:
                await follow_up_tasks.sync_from_analysis(session, call, result.action_items)
            if reanalysis:
                if call is not None:
                    restored = _status_after_successful_reanalysis(previous_status)
                    call.status = restored
                    call.error_code = None
                    restored_progress = progress.values_for_status(restored)
                    if "progress_pct" in restored_progress:
                        call.progress_pct = int(restored_progress["progress_pct"])
                    call.progress_detail = str(restored_progress["progress_detail"])
                    call.updated_at = datetime.now(UTC)
            else:
                if call is not None:
                    if call.call_type == "voicemail":
                        call.status = "complete"
                        finished_progress = progress.values_for_status("complete")
                        call.progress_pct = int(finished_progress["progress_pct"])
                        call.progress_detail = str(finished_progress["progress_detail"])
                    else:
                        billed = await billing.settle(
                            session,
                            tenant_id=tenant_id,
                            call_id=call_id,
                            actual_duration_ms=duration_ms,
                        )
                        call.billed_seconds = billed
                        call.status = "billed"
                        billed_progress = progress.values_for_status("billed")
                        call.progress_pct = int(billed_progress["progress_pct"])
                        call.progress_detail = str(billed_progress["progress_detail"])
                    call.error_code = None
                    call.updated_at = datetime.now(UTC)
                if call is None or call.call_type != "voicemail":
                    notify_job = Job(
                        tenant_id=tenant_id,
                        call_id=call_id,
                        kind="notify",
                        status="queued",
                        attempt=0,
                    )
                    session.add(notify_job)
                    await session.flush()
                    await processing_events.record(
                        session,
                        tenant_id=tenant_id,
                        call_id=call_id,
                        kind="notify",
                        status="queued",
                        progress_pct=90,
                        message="اطلاع‌رسانی در صف پردازش قرار گرفت",
                        step_key=f"{notify_job.id}:queued:0",
                    )
                    notify_outbox_id = await outbox.stage_job(
                        session,
                        job_id=notify_job.id,
                        tenant_id=tenant_id,
                        call_id=call_id,
                        kind="notify",
                        event="call.complete",
                        available_at=datetime.now(UTC) + timedelta(hours=1),
                    )

        if reanalysis:
            try:
                await queue.enqueue_raw(
                    queue.QUEUE_LLM,
                    "score_operator_call",
                    {
                        "tenant_id": str(tenant_id),
                        "call_id": str(call_id),
                        "analysis_run_id": str(run_id),
                        "notify_outbox_id": None,
                    },
                )
            except Exception:
                logger.exception("failed to enqueue operator score")
            await _enqueue_coaching(tenant_id, call_id, run_id)
            return "reanalyzed"
        try:
            await queue.enqueue_raw(
                queue.QUEUE_LLM,
                "score_operator_call",
                {
                    "tenant_id": str(tenant_id),
                    "call_id": str(call_id),
                    "analysis_run_id": str(run_id),
                    "notify_outbox_id": str(notify_outbox_id),
                },
            )
        except Exception:
            logger.exception("failed to enqueue operator score")
        await _enqueue_coaching(tenant_id, call_id, run_id)
        try:
            await _maybe_warn_low_balance(tenant_id)
        except Exception:  # noqa: BLE001 - low-balance warning is not part of call analysis
            logger.exception("failed to enqueue low balance warning")
        return "analyzed"
    except asyncio.CancelledError:
        # ARQ enforces job_timeout by cancelling the task; a leaked `running` row
        # would keep holding the global analysis slot after the worker is gone.
        await pipeline.handle_cancellation(
            tenant_id=tenant_id,
            call_id=call_id,
            kind="llm",
            analysis_run_id=run_id,
            reanalysis=reanalysis,
            previous_status=previous_status,
        )
        raise
    except Exception as exc:  # noqa: BLE001 - retry policy owns the outcome
        code, detail, retryable = classify_failure(exc, kind="llm")
        async with session_scope(tenant_id) as session:
            run = (
                await session.execute(
                    select(AnalysisRun).where(
                        AnalysisRun.id == run_id, AnalysisRun.tenant_id == tenant_id
                    )
                )
            ).scalar_one_or_none()
            if run is not None:
                run.status = "failed"
        if reanalysis:
            retried = await pipeline.handle_failure(
                tenant_id=tenant_id,
                call_id=call_id,
                kind="llm",
                error_code=code,
                error_detail=detail,
                analysis_run_id=run_id,
                reanalysis=True,
                previous_status=previous_status,
                retryable=retryable,
                expected_job_id=queued_job.id,
            )
            if retried:
                return "retry_scheduled"
            # A terminal reanalysis failure leaves the original insight and billing untouched (§11).
            restored = previous_status or "failed_terminal"
            async with session_scope(tenant_id) as session:
                await session.execute(
                    update(Call)
                    .where(
                        Call.id == call_id,
                        Call.tenant_id == tenant_id,
                        Call.status == "analyzing",
                    )
                    .values(
                        status=restored,
                        error_code=code if restored.startswith("failed") else None,
                        updated_at=datetime.now(UTC),
                        **progress.values_for_status(restored),
                    )
                )
            logger.warning("reanalysis failed", extra={"extra_fields": {"error": repr(exc)}})
            return "reanalysis_failed"
        retried = await pipeline.handle_failure(
            tenant_id=tenant_id,
            call_id=call_id,
            kind="llm",
            error_code=code,
            error_detail=detail,
            analysis_run_id=run_id,
            retryable=retryable,
            expected_job_id=queued_job.id,
        )
        # handle_failure already requeued: re-raising would let ARQ add a second attempt (§6).
        return "retry_scheduled" if retried else "failed_terminal"


async def _load_run(
    session: AsyncSession, call_id: UUID, tenant_id: UUID, run_id_raw: object
) -> AnalysisRun | None:
    """Queue payloads are untrusted: a run only counts when it belongs to this call."""
    try:
        run_id = UUID(str(run_id_raw))
    except ValueError:
        return None
    run = (
        await session.execute(
            select(AnalysisRun).where(
                AnalysisRun.id == run_id,
                AnalysisRun.call_id == call_id,
                AnalysisRun.tenant_id == tenant_id,
            )
        )
    ).scalar_one_or_none()
    return run


async def _maybe_warn_low_balance(tenant_id: UUID) -> None:
    """§10.4 `balance.low`: fires once a day while the tenant stays under the threshold."""
    settings = get_settings()
    async with session_scope(tenant_id) as session:
        cache = (
            await session.execute(
                select(TenantBalanceCache).where(TenantBalanceCache.tenant_id == tenant_id)
            )
        ).scalar_one_or_none()
        tenant = (
            await session.execute(select(Tenant).where(Tenant.id == tenant_id))
        ).scalar_one_or_none()
    if cache is None or tenant is None or cache.seconds > settings.balance_low_threshold_seconds:
        return
    await queue.enqueue_balance_low(tenant_id)


async def _enqueue_coaching(tenant_id: UUID, call_id: UUID, run_id: UUID) -> None:
    """Queue the operator coach; a coaching failure must never affect call completion."""
    try:
        await request_coaching(tenant_id, call_id, run_id)
    except Exception:  # noqa: BLE001 - coaching is an optional enrichment
        logger.exception("failed to enqueue operator coaching")


async def coach_operator_call(_: dict[str, Any], payload: dict[str, Any]) -> str:
    log_context(tenant_id=str(payload["tenant_id"]), call_id=str(payload["call_id"]))
    return await coach_call(
        UUID(str(payload["tenant_id"])),
        UUID(str(payload["call_id"])),
        UUID(str(payload["analysis_run_id"])),
        force=bool(payload.get("force", False)),
    )


async def score_operator_call(_: dict[str, Any], payload: dict[str, Any]) -> str:
    tenant_id = UUID(str(payload["tenant_id"]))
    log_context(tenant_id=str(payload["tenant_id"]), call_id=str(payload["call_id"]))
    result = await score_call(
        tenant_id,
        UUID(str(payload["call_id"])),
        UUID(str(payload["analysis_run_id"])),
    )
    notify_outbox_id = payload.get("notify_outbox_id")
    if notify_outbox_id:
        try:
            outbox_id = UUID(str(notify_outbox_id))
            async with session_scope(tenant_id) as session:
                await session.execute(
                    update(JobOutbox)
                    .where(JobOutbox.id == outbox_id)
                    .values(available_at=datetime.now(UTC))
                )
            await outbox.dispatch_one(outbox_id, tenant_id)
        except Exception:  # noqa: BLE001 - outbox reconciliation retries dispatch
            logger.exception("failed to enqueue notification after operator scoring")
    return result


async def run_assistant_chat(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    if not ctx.get("assistant_dedicated_worker"):
        return await _run_assistant_chat(ctx, payload)
    tenant_id = UUID(payload["tenant_id"])
    async with control_session_scope() as control:
        acquired = await control.scalar(
            select(
                func.pg_try_advisory_xact_lock(
                    func.hashtextextended(f"assistant-worker:{tenant_id}", 0)
                )
            )
        )
        if not acquired:
            raise Retry(defer=5)
        return await _run_assistant_chat(ctx, payload)


async def _run_assistant_chat(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    run_id = UUID(payload["run_id"])
    tenant_id = UUID(payload["tenant_id"])
    log_context(tenant_id=str(tenant_id))
    terminal_completion: dict[str, Any] | None = None
    async with session_scope(tenant_id) as session:
        run = await session.scalar(
            select(AssistantRun).where(AssistantRun.id == run_id).with_for_update()
        )
        if run is None or run.status in {"cancelled", "running"}:
            return "already finished"
        created_at = run.created_at
        if run.status in {"succeeded", "failed"} and run.assistant_message_id:
            assistant_message = await session.get(ChatMessage, run.assistant_message_id)
            conversation = await session.get(ChatConversation, run.conversation_id)
            tool_runs = (
                (
                    await session.execute(
                        select(AssistantToolRun).where(
                            AssistantToolRun.user_message_id == run.user_message_id
                        )
                    )
                )
                .scalars()
                .all()
            )
            if assistant_message is not None:
                message = ChatMessageOut.model_validate(assistant_message).model_copy(
                    update={"tool_runs": [_tool_run_payload(item) for item in tool_runs]}
                )
                terminal_completion = {
                    "message": message.model_dump(mode="json"),
                    "conversation_title": conversation.title if conversation else None,
                }
            owner_id = run.owner_id
            conversation_id, user_message_id = run.conversation_id, run.user_message_id
            status = run.status
        elif run.status == "queued":
            owner_id = run.owner_id
            conversation_id, user_message_id = run.conversation_id, run.user_message_id
            status = "running"
            run.status = status
            run.updated_at = datetime.now(UTC)
            assistant_socket_run_seconds.labels(stage="queue").observe(
                max(0.0, (run.updated_at - created_at).total_seconds())
            )
        else:
            return "already finished"
    if status in {"succeeded", "failed"}:
        if terminal_completion is not None:
            await assistant_socket.publish(
                tenant_id, run_id, "message:completed", terminal_completion
            )
        return "already finished"
    async with session_scope(tenant_id) as session:
        user = await session.get(User, owner_id)
        user_message = await session.get(ChatMessage, user_message_id)
        if user is None or user_message is None:
            raise RuntimeError("assistant owner no longer exists")
        content = user_message.content
        attachments = user_message.attachments or {}
        principal = Principal(
            kind="user",
            id=owner_id,
            tenant_id=tenant_id,
            role=user.role,
            mobile_number=user.mobile_number,
            extension=user.extension,
        )
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/v1/assistant/socket-worker",
            "raw_path": b"/v1/assistant/socket-worker",
            "query_string": b"",
            "headers": [(b"x-forwarded-for", b"127.0.0.1")],
            "server": ("localhost", 8000),
            "client": ("127.0.0.1", 0),
            "root_path": "",
        }
        request = Request(scope)
        request.state.assistant_user_message_id = user_message_id
        request.state.assistant_run_id = run_id
        response = await stream_message(
            conversation_id,
            ChatMessageCreate(
                content=content,
                attachments=AssistantMessageAttachments.model_validate(attachments),
            ),
            request,
            principal,
            session,
        )
        buffer = ""
        completion: dict[str, Any] | None = None
        cancelled = False
        first_delta = True
        async for chunk in response.body_iterator:
            if await ctx["redis"].get(f"assistant:cancel:{run_id}"):
                cancelled = True
                close_iterator = getattr(response.body_iterator, "aclose", None)
                if close_iterator is not None:
                    await close_iterator()
                await session.rollback()
                break
            buffer += chunk.decode() if isinstance(chunk, bytes) else str(chunk)
            frames = buffer.split("\n\n")
            buffer = frames.pop()
            for frame in frames:
                lines = frame.splitlines()
                event = next(
                    (line[6:].strip() for line in lines if line.startswith("event:")),
                    None,
                )
                raw = "\n".join(line[5:].lstrip() for line in lines if line.startswith("data:"))
                if event and raw:
                    data = json.loads(raw)
                    if event == "done":
                        completion = data
                    else:
                        await assistant_socket.publish(tenant_id, run_id, event, data)
                        if first_delta and event == "delta" and data.get("content"):
                            assistant_socket_run_seconds.labels(stage="first_delta").observe(
                                max(0.0, (datetime.now(UTC) - created_at).total_seconds())
                            )
                            first_delta = False
        if buffer.strip():
            lines = buffer.splitlines()
            event = next(
                (line[6:].strip() for line in lines if line.startswith("event:")),
                None,
            )
            raw = "\n".join(line[5:].lstrip() for line in lines if line.startswith("data:"))
            if event == "done" and raw:
                completion = json.loads(raw)
            elif event and raw:
                await assistant_socket.publish(tenant_id, run_id, event, json.loads(raw))
    # The stream session holds a row lock on the run until it commits; finish the
    # bookkeeping below only after leaving it, or the update waits on its own lock.
    if cancelled:
        return "cancelled"
    if completion is None:
        raise RuntimeError("assistant stream ended without completion")
    message = completion["message"]
    async with session_scope(tenant_id) as control:
        run = await control.get(AssistantRun, run_id)
        if run is not None and run.status == "cancelled":
            return "cancelled"
        if (
            run is not None
            and run.status in {"failed", "cancelled"}
            and run.assistant_message_id != UUID(message["id"])
        ):
            return "already failed"
        if run is not None:
            run.assistant_message_id = UUID(message["id"])
            run.status = "succeeded" if message.get("status") != "failed" else "failed"
            run.updated_at = datetime.now(UTC)
    await assistant_socket.publish(tenant_id, run_id, "message:completed", completion)
    assistant_socket_run_seconds.labels(stage="completion").observe(
        max(0.0, (datetime.now(UTC) - created_at).total_seconds())
    )
    return str(message.get("status", "succeeded"))


async def run_messenger_assistant(ctx: dict[str, Any], payload: dict[str, Any]) -> str:
    """Answer one message from a linked messenger chat.

    The payload is a *hint*, not an identity: `tenant_id`, `user_id`, `platform`, `bot_id` and
    `chat_id` were read from the control link when the webhook arrived, and both are re-read here.
    A chat unlinked between the webhook's 200 and this turn must not be answered, and a message a
    stranger forwarded must not act as the user it names.

    Everything that can refuse a turn — no live link, a disabled bot, rate limit, exhausted quota —
    ends as a Persian reply and a settled ledger row. It is never a raised exception: ARQ would
    retry the job, and the reply would arrive twice with no way to reconcile it, because neither
    Telegram nor Bale gives us an idempotency key.
    """
    tenant_id = UUID(payload["tenant_id"])
    user_id = UUID(payload["user_id"])
    bot_id = UUID(payload["bot_id"])
    platform_name = str(payload["platform"])
    chat_id = str(payload["chat_id"])
    text = str(payload.get("text") or "").strip()
    ledger_id = UUID(payload["update_id"])
    received_at_raw = payload.get("received_at")
    received_at = (
        datetime.fromisoformat(str(received_at_raw)) if received_at_raw else datetime.now(UTC)
    )
    if received_at.tzinfo is None:
        received_at = received_at.replace(tzinfo=UTC)
    log_context(tenant_id=str(tenant_id))

    target = await messenger_ingress.open_chat(
        platform=platform_name, bot_id=bot_id, chat_id=chat_id
    )
    if target is None:
        # Unlinked or the bot was disabled between the webhook and now. Settling the row marks it so
        # the pruner keeps it for the retention window and no one retries the turn.
        await messenger_ingress.settle(ledger_id, "ignored")
        messenger_assistant_turns_total.labels(platform=platform_name, result="unlinked").inc()
        return "unlinked"

    # Back-to-back messages: the newest one wins. Ordering is by arrival time, so a job that
    # starts late cannot make an older message look newer; a turn stops at its next checkpoint
    # once a newer message is registered.
    turns = ChatTurns(
        ctx["redis"],
        platform=platform_name,
        bot_id=bot_id,
        chat_id=chat_id,
        ledger_id=ledger_id,
        received_at=received_at,
    )
    await turns.register()
    if await turns.superseded():
        await messenger_ingress.settle(ledger_id, "ignored")
        messenger_assistant_turns_total.labels(platform=platform_name, result="superseded").inc()
        return "superseded"

    # One status bubble, edited as the turn advances, instead of a stack of "still working"
    # lines. The adapter is only used for the status message; the answer still goes through
    # `deliver`, where the send path and its failure handling live.
    progress = messenger_progress.progress_for(
        messenger_registry.build_bot(platform_name, target.token), chat_id
    )
    if progress is not None:
        await progress.start("در حال بررسی درخواست…")

    # A busy tenant database must end as a reply, not as an ARQ retry: the retry would start a
    # second status message and could answer twice, and nothing in the turn is idempotent.
    _TENANT_BUSY = (
        "در حال حاضر ظرفیت پردازش پر است؛ چند لحظه بعد دوباره بفرستید. "
        "اگر باز هم پاسخی نگرفتید با پشتیبانی صداسنج تماس بگیرید."
    )
    try:
        async with session_scope(tenant_id) as session:
            user = await session.get(User, user_id)
            if user is None or user.tenant_id != tenant_id:
                await messenger_ingress.settle(ledger_id, "ignored")
                messenger_assistant_turns_total.labels(
                    platform=platform_name, result="unlinked"
                ).inc()
                return "unlinked"
            principal = Principal(
                kind="user",
                id=user.id,
                tenant_id=tenant_id,
                role=user.role,
                mobile_number=user.mobile_number,
                extension=user.extension,
            )
            conversation = await messenger_assistant.conversation_for(
                session,
                tenant_id=tenant_id,
                owner_id=user.id,
                platform_name=platform_name,
                bot_id=bot_id,
                chat_id=chat_id,
                title=payload.get("chat_title"),
            )
            turn = await messenger_assistant.run_turn(
                session,
                principal=principal,
                conversation=conversation,
                question=text,
                platform_name=platform_name,
                chat_id=chat_id,
                max_chars=target.capabilities.summary_text_chars,
                on_progress=progress.update if progress is not None else None,
                is_cancelled=turns.superseded,
            )
    except TenantDatabaseUnavailable:
        # Two sessions are needed at once (the turn holds one, quota reservation opens another),
        # so a pool sized for one job per tenant can run out under back-to-back messages. The
        # webhook already answered 200; the chat is the only place that can hear about it.
        logger.warning(
            "messenger assistant turn skipped: tenant database busy",
            extra={"extra_fields": {"code": "messenger_tenant_busy", "tenant_id": str(tenant_id)}},
        )
        messenger_assistant_turns_total.labels(platform=platform_name, result="busy").inc()
        await messenger_ingress.settle(ledger_id, "failed")
        if progress is not None:
            await progress.finish(_TENANT_BUSY)
        else:
            await messenger_ingress.send_reply(platform_name, target.token, chat_id, _TENANT_BUSY)
        return "busy"
    if turn.status == "cancelled":
        if progress is not None:
            # An interrupted turn stopped a real answer; an early one never started, and saying
            # "the previous answer stopped" there would be a lie the user cannot check.
            if turn.parts:
                await progress.finish("پاسخ قبلی متوقف شد؛ سؤال جدید در حال بررسی است.")
            else:
                await progress.finish("پیام جدیدتری رسید؛ این درخواست کنار گذاشته شد.")
        messenger_assistant_turns_total.labels(platform=platform_name, result="cancelled").inc()
        await messenger_ingress.settle(ledger_id, "cancelled")
        return "cancelled"
    replaced = False
    if progress is not None and len(turn.parts) == 1 and not turn.files:
        # A one-message answer takes over the status bubble, so the chat never keeps a stale
        # "در حال آماده‌سازی پاسخ…" above the reply.
        replaced = await progress.try_replace(turn.parts[0])
    if replaced:
        sent, reason = True, "ok"
    else:
        if progress is not None:
            await progress.finish("پاسخ آماده شد؛ در ادامه ارسال می‌شود.")
        sent, reason = await messenger_ingress.deliver(target, turn.parts, turn.files)
    messenger_assistant_turns_total.labels(
        platform=platform_name, result=turn.status if sent else "failed"
    ).inc()
    await messenger_ingress.settle(
        ledger_id, _MESSENGER_LEDGER_STATUS.get(turn.status, "failed") if sent else "failed"
    )
    if not sent:
        logger.warning(
            "messenger assistant delivery failed",
            extra={
                "extra_fields": {
                    "code": reason,
                    "platform": platform_name,
                    "bot_key": target.bot.external_id,
                }
            },
        )
    return turn.status if sent else "failed"


# The ledger records what happened to the update, not how the model answered: a successful and a
# refused answer both count as answered. `succeeded`/`refused` were once written verbatim, which
# violated the table's check and turned every delivered bot answer into an ARQ retry.
_MESSENGER_LEDGER_STATUS = {
    "succeeded": "answered",
    "refused": "answered",
    "failed": "failed",
    "cancelled": "cancelled",
}


async def generate_assistant_title(ctx: dict[str, Any], payload: dict[str, str]) -> str:
    tenant_id, owner_id, conversation_id = (
        UUID(payload[field]) for field in ("tenant_id", "owner_id", "conversation_id")
    )
    version = datetime.fromisoformat(payload["version"])
    log_context(tenant_id=str(tenant_id))
    eligible = (
        ChatConversation.id == conversation_id,
        ChatConversation.tenant_id == tenant_id,
        ChatConversation.owner_id == owner_id,
        ChatConversation.title.is_(None),
        ChatConversation.updated_at == version,
    )
    async with session_scope(tenant_id) as session:
        owner = await session.get(User, owner_id)
        if not owner or owner.tenant_id != tenant_id or owner.role not in {"operator", "org_admin"}:
            return "obsolete"
        if not await session.scalar(select(ChatConversation.id).where(*eligible)):
            return "obsolete"
        question = await session.get(ChatMessage, UUID(payload["question_id"]))
        answer = await session.get(ChatMessage, UUID(payload["answer_id"]))
        if (
            question is None
            or answer is None
            or question.conversation_id != conversation_id
            or answer.conversation_id != conversation_id
            or question.role != "user"
            or answer.role != "assistant"
            or answer.status != "succeeded"
            or not answer.model
        ):
            return "obsolete"
        runtime = await resolve_provider_settings(session, capability="assistant")
        content, response, model = question.content, answer.content, answer.model
    client = build_client(runtime, request_namespace=payload["answer_id"], purpose="chat")
    try:
        title = await _generate_conversation_title(client, model, content, response)
    finally:
        await client.close()
    if title is None:
        return "unavailable"
    async with session_scope(tenant_id) as session:
        updated = await session.scalar(
            update(ChatConversation)
            .where(*eligible)
            .values(title=title)
            .returning(ChatConversation.id)
        )
    if updated is None:
        return "obsolete"
    await assistant_socket.publisher().emit(
        "assistant:conversation:title",
        {"conversation_id": str(conversation_id), "title": title},
        room=assistant_socket.room_for(tenant_id, owner_id, conversation_id),
    )
    return "updated"


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging("worker-llm", settings.log_level)
    start_metrics_server(settings)
    # HTTP-backed clients are rebuilt per job from DB-backed platform settings.
    # Only the fixture client is safe and useful to initialize before a DB session.
    ctx["client"] = build_client(settings) if settings.llm_client == "fixture" else None


async def shutdown(ctx: dict[str, Any]) -> None:
    client: LlmClient | None = ctx.get("client")
    if client is not None:
        await client.close()
    await assistant_socket.close()
    await queue.get_queue().close()
    await dispose_engine()


class WorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    functions = [
        generate_scheduled_report,
        generate_assistant_title,
        run_assistant_chat,
        run_messenger_assistant,
        analyze_call,
        start_transcript_correction,
        poll_transcript_correction,
        submit_analysis_step,
        poll_analysis_step,
        advance_analysis_step,
        score_operator_call,
        coach_operator_call,
    ]
    queue_name = queue.QUEUE_LLM
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 3
    job_timeout = 1800
    keep_result = 3600
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)


async def startup_analysis_continuation(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging("worker-llm-continuation", settings.log_level)
    start_metrics_server(settings)


class AnalysisContinuationWorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    functions = [submit_analysis_step, poll_analysis_step, advance_analysis_step]
    queue_name = queue.QUEUE_LLM_CONTINUATION
    on_startup = startup_analysis_continuation
    on_shutdown = shutdown
    max_jobs = 3
    job_timeout = 1800
    keep_result = 3600
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)


async def startup_assistant(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging("worker-assistant", settings.log_level)
    start_metrics_server(settings)
    ctx["assistant_dedicated_worker"] = True


class AssistantWorkerSettings:
    job_serializer = queue.job_serializer
    job_deserializer = queue.job_deserializer
    functions = [run_assistant_chat]
    queue_name = queue.QUEUE_ASSISTANT
    on_startup = startup_assistant
    on_shutdown = shutdown
    # Each active chat holds a tenant connection while publishing through another one.
    max_jobs = max(1, min(3, get_settings().tenant_database_pool_size - 1))
    max_tries = 720
    job_timeout = 1800
    keep_result = 3600
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
