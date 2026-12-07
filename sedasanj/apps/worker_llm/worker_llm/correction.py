from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import resolve_tenant_for_call, session_scope
from app.logging import log_context
from app.models import AnalysisRun, Call, Job, Transcript, TranscriptRevision, Utterance
from app.services import analysis_runs, outbox, pipeline, processing_events, progress
from app.services.ninerouter import is_direct
from app.services.organization_memory import append_untrusted_context
from app.services.platform import resolve_provider_settings
from app.services.provider_errors import ProviderError, classify_failure
from app.services.transcript_corrections import (
    CorrectionClient,
    activate_revision,
    advance_correction_model,
    current_correction_model,
    should_run_text_correction,
    source_segments,
    validate_result,
)

logger = logging.getLogger(__name__)


def _correction_prompt(runtime: Any, revision: TranscriptRevision) -> str:
    return append_untrusted_context(
        runtime.correction_prompt, revision.memory_context or "", "correction"
    )


async def _stage_analysis(
    *,
    tenant_id: UUID,
    call_id: UUID,
    revision_id: UUID,
    session: AsyncSession | None = None,
) -> UUID | None:
    if session is None:
        async with session_scope(tenant_id) as recovery_session:
            return await _stage_analysis(
                tenant_id=tenant_id,
                call_id=call_id,
                revision_id=revision_id,
                session=recovery_session,
            )
    revision = await session.get(TranscriptRevision, revision_id)
    if revision is None or revision.tenant_id != tenant_id:
        raise RuntimeError("correction revision disappeared before analysis staging")
    call = await session.get(Call, call_id)
    active_job = await session.scalar(
        select(Job.id)
        .where(
            Job.tenant_id == tenant_id,
            Job.call_id == call_id,
            Job.kind == "llm",
            Job.status.in_(("queued", "running")),
        )
        .limit(1)
    )
    if active_job is not None:
        # A repeated recovery delivery must not start a second analysis while the
        # existing one is queued or running (and must not reset the call state).
        return None
    run = (
        await session.execute(
            select(AnalysisRun)
            .where(
                AnalysisRun.call_id == call_id,
                AnalysisRun.tenant_id == tenant_id,
                AnalysisRun.status.in_(("pending", "queued")),
            )
            .order_by(AnalysisRun.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if run is None or revision.trigger == "manual":
        run = await analysis_runs.create(
            session, tenant_id=tenant_id, call_id=call_id, status="queued"
        )
        session.add(run)
    else:
        await analysis_runs.ensure_snapshot(session, run)
        run.status = "queued"
    job = Job(
        tenant_id=tenant_id,
        call_id=call_id,
        kind="llm",
        status="queued",
        attempt=0,
        ai_provider=run.ai_provider,
    )
    session.add(job)
    if call is not None:
        call.status = "transcribed"
        values = progress.values_for_status("transcribed")
        call.progress_pct = int(values["progress_pct"])
        call.progress_detail = str(values["progress_detail"])
    await session.flush()
    await pipeline.supersede_older_queued_jobs(session, keep=job)
    await processing_events.record(
        session,
        tenant_id=tenant_id,
        call_id=call_id,
        kind="llm",
        status="queued",
        progress_pct=58,
        message="تحلیل متن تصحیح‌شده در صف پردازش قرار گرفت",
        step_key=f"{job.id}:queued:0",
    )
    previous_status = (revision.metrics or {}).get("previous_status")
    reanalysis = revision.trigger == "manual" or isinstance(previous_status, str)
    if reanalysis:
        run.result = {
            **(run.result or {}),
            "_reanalysis": True,
            "_previous_status": previous_status or "complete",
        }
    return await outbox.stage_job(
        session,
        job_id=job.id,
        tenant_id=tenant_id,
        call_id=call_id,
        kind="llm",
        analysis_run_id=run.id,
        reanalysis=reanalysis,
        previous_status=previous_status if reanalysis else None,
    )


async def _dispatch_correction(outbox_id: UUID, tenant_id: UUID) -> None:
    try:
        await outbox.dispatch_one(outbox_id, tenant_id)
    except Exception:
        logger.exception("correction dispatch deferred to the outbox")


async def _keep_source_text(
    session: Any,
    *,
    transcript: Transcript,
    revision: TranscriptRevision,
    segments: list[dict[str, Any]],
    runtime: Any,
    reason: str,
) -> None:
    result: dict[str, Any] = {
        "model": None,
        "segments": [
            {"id": row["id"], "corrected_text": row["text"], "uncertain": True} for row in segments
        ],
        "uncertain_items": [],
        "finish_reason": "stop",
    }
    validated, uncertain = validate_result(
        segments, result, max_uncertain_ratio=runtime.correction_max_uncertain_ratio
    )
    await activate_revision(
        session,
        transcript=transcript,
        revision=revision,
        segments=validated,
        uncertain_items=uncertain,
        result=result,
    )
    revision.metrics = {
        **(revision.metrics or {}),
        "correction_fallback": "source_text",
        "correction_fallback_reason": reason[:500],
    }
    await pipeline.mark_job(
        session,
        tenant_id=revision.tenant_id,
        call_id=transcript.call_id,
        kind="correction",
        status="succeeded",
    )


async def _fail(tenant_id: UUID, call_id: UUID, revision_id: UUID, exc: Exception) -> str:
    code, detail, retryable = classify_failure(exc, kind="llm")
    async with session_scope(tenant_id) as session:
        revision = await session.get(TranscriptRevision, revision_id)
        runtime = await resolve_provider_settings(session)
        previous_status = (revision.metrics or {}).get("previous_status") if revision else None
        reanalysis = revision is not None and (
            revision.trigger == "manual" or isinstance(previous_status, str)
        )
        if revision is not None:
            revision.error_code = code
            revision.error_detail = detail[:2000]
    retried = await pipeline.handle_failure(
        tenant_id=tenant_id,
        call_id=call_id,
        kind="correction",
        correction_run_id=revision_id,
        reanalysis=reanalysis,
        error_code=code,
        error_detail=detail,
        retryable=retryable,
        max_attempts_override=runtime.correction_max_retries,
    )
    if not retried:
        async with session_scope(tenant_id) as session:
            revision = await session.get(TranscriptRevision, revision_id)
            if revision is not None:
                revision.status = "failed"
                revision.completed_at = datetime.now(UTC)
                if reanalysis:
                    call = await session.get(Call, call_id)
                    if call is not None:
                        call.status = str(
                            (revision.metrics or {}).get("previous_status") or "complete"
                        )
                        call.error_code = None
    return "retry_scheduled" if retried else "failed_terminal"


async def start_transcript_correction(_: dict[str, Any], payload: dict[str, Any]) -> str:
    call_id = UUID(str(payload["call_id"]))
    revision_id = UUID(str(payload["correction_run_id"]))
    tenant_hint = UUID(str(payload["tenant_id"])) if payload.get("tenant_id") else None
    tenant_id = await resolve_tenant_for_call(call_id, tenant_hint)
    if tenant_id is None:
        return "missing"
    log_context(tenant_id=str(tenant_id), call_id=str(call_id))
    try:
        async with session_scope(tenant_id) as session:
            prior_status = await session.scalar(
                select(TranscriptRevision.status).where(
                    TranscriptRevision.id == revision_id,
                    TranscriptRevision.tenant_id == tenant_id,
                )
            )
        if prior_status is None:
            return "missing"
        if prior_status == "succeeded":
            # The correction finished but the process died before the analysis was
            # staged; the recovery delivery completes the hand-off.
            outbox_id = await _stage_analysis(
                tenant_id=tenant_id, call_id=call_id, revision_id=revision_id
            )
            if outbox_id is not None:
                await _dispatch_correction(outbox_id, tenant_id)
            return "recovered_analysis"
        if prior_status == "failed":
            return "skipped"
        async with session_scope(tenant_id) as session:
            revision = await session.get(TranscriptRevision, revision_id)
            if revision is None:
                return "missing"
            transcript = await session.get(Transcript, call_id)
            if transcript is None:
                raise RuntimeError("call has no transcript")
            utterances = list(
                (
                    await session.execute(
                        select(Utterance)
                        .where(Utterance.call_id == call_id, Utterance.tenant_id == tenant_id)
                        .order_by(Utterance.t_start_ms, Utterance.channel, Utterance.id)
                    )
                ).scalars()
            )
            segments = source_segments(utterances)
            if not segments:
                raise RuntimeError("call has no transcript segments")
            runtime = await resolve_provider_settings(
                session, capability="correction", provider_override=revision.ai_provider
            )
            revision.status = "running"
            revision.started_at = revision.started_at or datetime.now(UTC)
            await pipeline.mark_job(
                session, tenant_id=tenant_id, call_id=call_id, kind="correction", status="running"
            )
            if not should_run_text_correction(revision.mode, revision.trigger):
                result = {
                    "model": transcript.asr_model,
                    "segments": [
                        {"id": row["id"], "corrected_text": row["text"], "uncertain": False}
                        for row in segments
                    ],
                    "uncertain_items": [],
                    "finish_reason": "stop",
                }
                validated, uncertain = validate_result(
                    segments, result, max_uncertain_ratio=runtime.correction_max_uncertain_ratio
                )
                await activate_revision(
                    session,
                    transcript=transcript,
                    revision=revision,
                    segments=validated,
                    uncertain_items=uncertain,
                    result=result,
                )
                await pipeline.mark_job(
                    session,
                    tenant_id=tenant_id,
                    call_id=call_id,
                    kind="correction",
                    status="succeeded",
                )
                dispatch_analysis = True
            elif revision.provider_task_id:
                dispatch_analysis = False
            else:
                if not revision.text_models and is_direct(runtime.active_ai_provider):
                    revision.text_models = list(runtime.correction_text_models)
                client = CorrectionClient(runtime)
                try:
                    if is_direct(runtime.active_ai_provider):
                        async with asyncio.timeout(runtime.correction_timeout_seconds):
                            while True:
                                try:
                                    model = current_correction_model(revision)
                                except ProviderError as exc:
                                    if runtime.correction_failure_policy != "continue_with_source":
                                        raise
                                    await _keep_source_text(
                                        session,
                                        transcript=transcript,
                                        revision=revision,
                                        segments=segments,
                                        runtime=runtime,
                                        reason=str(exc),
                                    )
                                    dispatch_analysis = True
                                    break
                                try:
                                    result = await client.complete_direct(
                                        segments,
                                        _correction_prompt(runtime, revision),
                                        model=model,
                                    )
                                    validated, uncertain = validate_result(
                                        segments,
                                        result,
                                        max_uncertain_ratio=runtime.correction_max_uncertain_ratio,
                                    )
                                except (ProviderError, ValueError) as exc:
                                    try:
                                        advance_correction_model(revision, error=str(exc))
                                    except Exception:
                                        if (
                                            runtime.correction_failure_policy
                                            != "continue_with_source"
                                        ):
                                            raise exc from None
                                        await _keep_source_text(
                                            session,
                                            transcript=transcript,
                                            revision=revision,
                                            segments=segments,
                                            runtime=runtime,
                                            reason=f"همه مدل‌های تصحیح ناموفق بودند ({exc})",
                                        )
                                        dispatch_analysis = True
                                        break
                                    continue
                                revision.provider_model = model
                                await activate_revision(
                                    session,
                                    transcript=transcript,
                                    revision=revision,
                                    segments=validated,
                                    uncertain_items=uncertain,
                                    result=result,
                                )
                                await pipeline.mark_job(
                                    session,
                                    tenant_id=tenant_id,
                                    call_id=call_id,
                                    kind="correction",
                                    status="succeeded",
                                )
                                dispatch_analysis = True
                                break
                    else:
                        try:
                            model = current_correction_model(revision)
                        except ProviderError as exc:
                            if runtime.correction_failure_policy != "continue_with_source":
                                raise
                            await _keep_source_text(
                                session,
                                transcript=transcript,
                                revision=revision,
                                segments=segments,
                                runtime=runtime,
                                reason=str(exc),
                            )
                            dispatch_analysis = True
                            model = None
                        if model is not None:
                            revision.provider_task_id = await client.submit(
                                revision,
                                segments,
                                _correction_prompt(runtime, revision),
                                model=model,
                            )
                            revision.provider_submitted_at = datetime.now(UTC)
                            dispatch_analysis = False
                finally:
                    await client.close()
            if dispatch_analysis:
                outbox_id = await _stage_analysis(
                    tenant_id=tenant_id, call_id=call_id, revision_id=revision_id, session=session
                )
        if dispatch_analysis:
            if outbox_id is not None:
                await _dispatch_correction(outbox_id, tenant_id)
            return "succeeded"
        return await poll_transcript_correction({}, payload)
    except asyncio.CancelledError:
        reanalysis, previous_status = await _cancellation_context(tenant_id, revision_id)
        await pipeline.handle_cancellation(
            tenant_id=tenant_id,
            call_id=call_id,
            kind="correction",
            correction_run_id=revision_id,
            reanalysis=reanalysis,
            previous_status=previous_status,
        )
        raise
    except Exception as exc:  # noqa: BLE001
        return await _fail(tenant_id, call_id, revision_id, exc)


async def _cancellation_context(tenant_id: UUID, revision_id: UUID) -> tuple[bool, str | None]:
    """Correction reanalysis must not turn a manual run into a first-time run."""
    try:
        async with session_scope(tenant_id) as session:
            revision = await session.get(TranscriptRevision, revision_id)
            previous_status = (
                (revision.metrics or {}).get("previous_status") if revision is not None else None
            )
            reanalysis = revision is not None and (
                revision.trigger == "manual" or isinstance(previous_status, str)
            )
            return reanalysis, previous_status if isinstance(previous_status, str) else None
    except Exception:  # noqa: BLE001 - shutdown best effort; the retry still runs
        logger.exception("failed to load correction context for cancellation")
        return False, None


async def poll_transcript_correction(_: dict[str, Any], payload: dict[str, Any]) -> str:
    analysis_outbox_id: UUID | None = None
    call_id = UUID(str(payload["call_id"]))
    revision_id = UUID(str(payload["correction_run_id"]))
    tenant_id = UUID(str(payload["tenant_id"]))
    log_context(tenant_id=str(tenant_id), call_id=str(call_id))
    try:
        async with session_scope(tenant_id) as session:
            revision = await session.get(TranscriptRevision, revision_id)
            transcript = await session.get(Transcript, call_id)
            if revision is None or transcript is None or not revision.provider_task_id:
                raise RuntimeError("correction provider task is missing")
            runtime = await resolve_provider_settings(
                session, capability="correction", provider_override=revision.ai_provider
            )
            if (
                revision.started_at is not None
                and (datetime.now(UTC) - revision.started_at).total_seconds()
                > runtime.correction_timeout_seconds
            ):
                raise TimeoutError("correction processing deadline exceeded")
            utterances = list(
                (
                    await session.execute(
                        select(Utterance)
                        .where(Utterance.call_id == call_id, Utterance.tenant_id == tenant_id)
                        .order_by(Utterance.t_start_ms, Utterance.channel, Utterance.id)
                    )
                ).scalars()
            )
            segments = source_segments(utterances)
            client = CorrectionClient(runtime)
            return_value: tuple[str, UUID | None]
            try:
                state = await client.status(revision.provider_task_id)
                status = state.get("status")
                if status in {"queued", "running", "retrying"}:
                    job = (
                        await session.execute(
                            select(Job)
                            .where(Job.call_id == call_id, Job.kind == "correction")
                            .order_by(Job.created_at.desc(), Job.id.desc())
                            .limit(1)
                        )
                    ).scalar_one()
                    outbox_id = await outbox.stage(
                        session,
                        tenant_id=tenant_id,
                        job_id=job.id,
                        queue_name="q:llm",
                        function_name="poll_transcript_correction",
                        payload={**payload, "tenant_id": str(tenant_id)},
                        available_at=datetime.now(UTC) + timedelta(seconds=3),
                    )
                    return_value = ("polling", outbox_id)
                elif status in {"succeeded", "partially_succeeded"}:
                    revision.status = "validating"
                    result = await client.result(revision.provider_task_id)
                    try:
                        validated, uncertain = validate_result(
                            segments,
                            result,
                            max_uncertain_ratio=runtime.correction_max_uncertain_ratio,
                        )
                    except ValueError as exc:
                        model: str | None
                        try:
                            model = advance_correction_model(revision, error=str(exc))
                        except Exception:  # noqa: BLE001
                            model = None
                        if model is None:
                            # Every model returned invalid output. Do not block the whole call:
                            # keep the original ASR text (all segments flagged uncertain) and
                            # continue with analysis; the reasons stay in revision.metrics.
                            logger.warning(
                                "correction fell back to source text",
                                extra={
                                    "extra_fields": {
                                        "error_code": "correction_validation_failed",
                                        "reasons": (revision.metrics or {}).get(
                                            "text_model_failures"
                                        ),
                                    }
                                },
                            )
                            await _keep_source_text(
                                session,
                                transcript=transcript,
                                revision=revision,
                                segments=segments,
                                runtime=runtime,
                                reason=str(exc),
                            )
                            return_value = ("succeeded", None)
                        else:
                            revision.status = "running"
                            revision.provider_task_id = await client.submit(
                                revision,
                                segments,
                                _correction_prompt(runtime, revision),
                                model=model,
                            )
                            revision.provider_submitted_at = datetime.now(UTC)
                            job = (
                                await session.execute(
                                    select(Job)
                                    .where(Job.call_id == call_id, Job.kind == "correction")
                                    .order_by(Job.created_at.desc(), Job.id.desc())
                                    .limit(1)
                                )
                            ).scalar_one()
                            outbox_id = await outbox.stage(
                                session,
                                tenant_id=tenant_id,
                                job_id=job.id,
                                queue_name="q:llm",
                                function_name="poll_transcript_correction",
                                payload={**payload, "tenant_id": str(tenant_id)},
                                available_at=datetime.now(UTC) + timedelta(seconds=3),
                            )
                            return_value = ("polling", outbox_id)
                    else:
                        await activate_revision(
                            session,
                            transcript=transcript,
                            revision=revision,
                            segments=validated,
                            uncertain_items=uncertain,
                            result=result,
                        )
                        await pipeline.mark_job(
                            session,
                            tenant_id=tenant_id,
                            call_id=call_id,
                            kind="correction",
                            status="succeeded",
                        )
                        return_value = ("succeeded", None)
                elif status == "failed":
                    error_detail = str(state.get("error") or state.get("error_code") or status)
                    try:
                        model = advance_correction_model(revision, error=error_detail)
                    except Exception:
                        if runtime.correction_failure_policy != "continue_with_source":
                            raise
                        logger.warning(
                            "correction fell back to source text after provider failure",
                            extra={"extra_fields": {"error_code": "correction_provider_failed"}},
                        )
                        await _keep_source_text(
                            session,
                            transcript=transcript,
                            revision=revision,
                            segments=segments,
                            runtime=runtime,
                            reason=error_detail,
                        )
                        return_value = ("succeeded", None)
                    else:
                        revision.provider_task_id = await client.submit(
                            revision,
                            segments,
                            _correction_prompt(runtime, revision),
                            model=model,
                        )
                        revision.provider_submitted_at = datetime.now(UTC)
                        job = (
                            await session.execute(
                                select(Job)
                                .where(Job.call_id == call_id, Job.kind == "correction")
                                .order_by(Job.created_at.desc(), Job.id.desc())
                                .limit(1)
                            )
                        ).scalar_one()
                        outbox_id = await outbox.stage(
                            session,
                            tenant_id=tenant_id,
                            job_id=job.id,
                            queue_name="q:llm",
                            function_name="poll_transcript_correction",
                            payload={**payload, "tenant_id": str(tenant_id)},
                            available_at=datetime.now(UTC) + timedelta(seconds=3),
                        )
                        return_value = ("polling", outbox_id)
                else:
                    raise RuntimeError(str(state.get("error") or state.get("error_code") or status))
            finally:
                await client.close()
            if return_value[0] == "succeeded":
                analysis_outbox_id = await _stage_analysis(
                    tenant_id=tenant_id, call_id=call_id, revision_id=revision_id, session=session
                )
        if return_value[0] == "polling" and return_value[1] is not None:
            await _dispatch_correction(return_value[1], tenant_id)
            return "polling"
        if analysis_outbox_id is not None:
            await _dispatch_correction(analysis_outbox_id, tenant_id)
        return "succeeded"
    except asyncio.CancelledError:
        reanalysis, previous_status = await _cancellation_context(tenant_id, revision_id)
        await pipeline.handle_cancellation(
            tenant_id=tenant_id,
            call_id=call_id,
            kind="correction",
            correction_run_id=revision_id,
            reanalysis=reanalysis,
            previous_status=previous_status,
        )
        raise
    except Exception as exc:  # noqa: BLE001
        return await _fail(tenant_id, call_id, revision_id, exc)
