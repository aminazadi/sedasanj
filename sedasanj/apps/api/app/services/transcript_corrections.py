from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, normalize_api_key
from app.models import (
    AsrTranscriptRevision,
    Call,
    Job,
    Transcript,
    TranscriptRevision,
    TranscriptRevisionSegment,
    Utterance,
)
from app.services import outbox, processing_events, progress
from app.services.call_speakers import render_turns
from app.services.ninerouter import (
    TRUNCATION_RETRY_CAP,
    direct_client,
    is_direct,
    retry_json_chat,
)
from app.services.organization_memory import build_context
from app.services.provider_errors import ProviderError, classify_http, inspect_payload
from app.services.voicesanj import VOICESANJ_USER_AGENT

ACTIVE_STATUSES = ("queued", "running", "validating")
NUMBER_TOKEN = re.compile(r"[0-9۰-۹٠-٩]+(?:[./:-][0-9۰-۹٠-٩]+)*")


def profile_version(runtime: Settings) -> str:
    payload = {
        "mode": runtime.correction_mode,
        "audio_models": runtime.correction_audio_models,
        "text_models": runtime.correction_text_models,
        "prompt": runtime.correction_prompt,
        "strictness": runtime.correction_strictness,
        "uncertain_ratio": runtime.correction_max_uncertain_ratio,
    }
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()[:16]


def revision_mode(runtime: Settings, trigger: str) -> str:
    return "text_only" if trigger == "manual" else runtime.correction_mode


def should_run_text_correction(mode: str, trigger: str) -> bool:
    return trigger == "manual" or mode != "audio_only"


def correction_model_index(revision: TranscriptRevision) -> int:
    metrics = revision.metrics or {}
    value = metrics.get("text_model_index", 0)
    return value if isinstance(value, int) and value >= 0 else 0


def current_correction_model(revision: TranscriptRevision) -> str:
    index = correction_model_index(revision)
    if index >= len(revision.text_models):
        raise ProviderError(
            "correction_provider_failed",
            "همه مدل‌های تصحیح متن ناموفق بودند.",
            retryable=False,
        )
    return revision.text_models[index]


def advance_correction_model(revision: TranscriptRevision, *, error: str | None = None) -> str:
    index = correction_model_index(revision)
    failures = list((revision.metrics or {}).get("text_model_failures") or [])
    failures.append(
        {
            "model": revision.text_models[index],
            "error": (error or "model_failed")[:1000],
        }
    )
    revision.metrics = {
        **(revision.metrics or {}),
        "text_model_index": index + 1,
        "text_model_failures": failures,
    }
    revision.provider_task_id = None
    revision.provider_submitted_at = None
    return current_correction_model(revision)


async def create_revision(
    session: AsyncSession,
    *,
    call: Call,
    transcript: Transcript,
    runtime: Settings,
    trigger: str,
    reanalysis_previous_status: str | None = None,
) -> tuple[TranscriptRevision, Job, UUID, bool]:
    existing = (
        await session.execute(
            select(TranscriptRevision)
            .where(
                TranscriptRevision.call_id == call.id,
                TranscriptRevision.tenant_id == call.tenant_id,
                TranscriptRevision.status.in_(ACTIVE_STATUSES),
            )
            .order_by(TranscriptRevision.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing is not None:
        job = (
            await session.execute(
                select(Job)
                .where(
                    Job.call_id == call.id,
                    Job.tenant_id == call.tenant_id,
                    Job.kind == "correction",
                )
                .order_by(Job.created_at.desc())
                .limit(1)
            )
        ).scalar_one()
        return existing, job, UUID(int=0), False

    source_hash = hashlib.sha256(transcript.full_text.encode()).hexdigest()
    version = profile_version(runtime)
    memory = await build_context(session, call.tenant_id, "correction")
    identity = f"{call.id}:{source_hash}:{version}:{memory.sha256}"
    if trigger == "manual":
        identity = f"{identity}:{uuid4()}"
    idempotency_key = "correction-" + hashlib.sha256(identity.encode()).hexdigest()
    previous_status = reanalysis_previous_status or (call.status if trigger == "manual" else None)
    revision = TranscriptRevision(
        call_id=call.id,
        tenant_id=call.tenant_id,
        idempotency_key=idempotency_key,
        source_sha256=source_hash,
        asr_revision_id=transcript.active_asr_revision_id,
        profile_version=version,
        trigger=trigger,
        mode=revision_mode(runtime, trigger),
        status="queued",
        audio_models=list(runtime.correction_audio_models),
        text_models=list(runtime.correction_text_models),
        ai_provider=runtime.active_ai_provider,
        raw_text=transcript.full_text,
        memory_snapshot=memory.snapshot,
        memory_context=memory.text,
        memory_sha256=memory.sha256,
        metrics={"previous_status": previous_status} if previous_status else {},
    )
    session.add(revision)
    job = Job(
        tenant_id=call.tenant_id,
        call_id=call.id,
        kind="correction",
        status="queued",
        attempt=0,
        ai_provider=runtime.active_ai_provider,
    )
    session.add(job)
    call.status = "correcting"
    call.error_code = None
    values = progress.values_for_status("correcting")
    call.progress_pct = int(values["progress_pct"])
    call.progress_detail = str(values["progress_detail"])
    call.updated_at = datetime.now(UTC)
    await session.flush()
    await processing_events.record(
        session,
        tenant_id=call.tenant_id,
        call_id=call.id,
        kind="correction",
        status="queued",
        progress_pct=52,
        message="تصحیح هوشمند متن در صف پردازش قرار گرفت",
        step_key=f"{job.id}:queued:0",
    )
    outbox_id = await outbox.stage_job(
        session,
        job_id=job.id,
        tenant_id=call.tenant_id,
        call_id=call.id,
        kind="correction",
        correction_run_id=revision.id,
    )
    return revision, job, outbox_id, True


def source_segments(utterances: list[Utterance]) -> list[dict[str, Any]]:
    return [
        {
            "id": str(item.id),
            "channel": item.channel,
            "t_start_ms": item.t_start_ms,
            "t_end_ms": max(item.t_end_ms, item.t_start_ms + 1),
            "text": item.text,
            "confidence": item.confidence,
            "metadata": item.metadata_json,
        }
        for item in utterances
    ]


def correction_response_format(segment_ids: list[str]) -> dict[str, Any]:
    """Strict JSON schema fixing the segment count, ids and field names of the output."""
    segment = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "id": {"type": "string", "enum": segment_ids},
            "corrected_text": {"type": "string"},
            "uncertain": {"type": "boolean"},
        },
        "required": ["id", "corrected_text", "uncertain"],
    }
    item = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "segment_id": {"type": "string", "enum": segment_ids},
            "source": {"type": "string"},
            "suggestion": {"type": "string"},
            "reason": {"type": "string"},
        },
        "required": ["segment_id", "source", "suggestion", "reason"],
    }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "transcript_correction",
            "strict": True,
            "schema": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "segments": {
                        "type": "array",
                        "minItems": len(segment_ids),
                        "maxItems": len(segment_ids),
                        "items": segment,
                    },
                    "uncertain_items": {"type": "array", "items": item},
                },
                "required": ["segments", "uncertain_items"],
            },
        },
    }


def correction_output_budget(runtime: Settings) -> int:
    """Output-token room one correction request may plan for.

    A correction answer repeats every segment it was sent, so it grows with the call
    length. The global ``llm_max_tokens`` default (1200) is far below what a normal
    call needs; a budget that small cannot ever finish and the provider cuts the JSON
    at the cap. Corrections therefore plan for at least 4096 tokens, still bounded by
    the same ceiling the client widens to on a truncation.
    """
    return min(TRUNCATION_RETRY_CAP, max(int(runtime.llm_max_tokens), 4096))


def estimate_correction_tokens(segments: list[dict[str, Any]]) -> int:
    """Roughly how many output tokens the corrected JSON body needs.

    Persian chat text costs about one token per two characters; every segment also
    repeats its id and keys, which dominates for short turns. The estimate only
    decides batch boundaries — an underestimate costs one wider retry, never a
    failed call.
    """
    characters = sum(len(str(segment.get("text") or "")) for segment in segments)
    return characters // 2 + 48 * len(segments) + 64


def _split_after(segments: list[dict[str, Any]]) -> int:
    """Split near the character midpoint so both halves cost the same."""
    total = sum(len(str(segment.get("text") or "")) for segment in segments)
    running = 0
    for index, segment in enumerate(segments[:-1], start=1):
        running += len(str(segment.get("text") or ""))
        if running * 2 >= total:
            return index
    return len(segments) // 2


def _source_text_result(segments: list[dict[str, Any]]) -> dict[str, Any]:
    """Keep the ASR text for segments no single request can correct."""
    rows = [
        {"id": segment["id"], "corrected_text": str(segment.get("text") or ""), "uncertain": True}
        for segment in segments
    ]
    uncertain_items = [
        {
            "segment_id": segment["id"],
            "source": str(segment.get("text") or ""),
            "suggestion": str(segment.get("text") or ""),
            "reason": "این بخش برای تصحیح در یک درخواست بزرگ‌تر از سقف خروجی مدل بود.",
        }
        for segment in segments
    ]
    return {
        "segments": rows,
        "uncertain_items": uncertain_items,
        "finish_reason": "stop",
        "normalized_from": "source_text",
    }


def _merge_results(parts: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "segments": [row for part in parts for row in part.get("segments") or []],
        "uncertain_items": [row for part in parts for row in part.get("uncertain_items") or []],
        "finish_reason": "stop",
    }


AskBatch = Callable[[list[dict[str, Any]]], Awaitable[dict[str, Any]]]


async def _split_and_complete(
    segments: list[dict[str, Any]],
    *,
    budget: int,
    ask: AskBatch,
) -> dict[str, Any]:
    cut = _split_after(segments)
    left = await _complete_in_batches(segments[:cut], budget=budget, ask=ask)
    right = await _complete_in_batches(segments[cut:], budget=budget, ask=ask)
    return _merge_results([left, right])


async def _complete_in_batches(
    segments: list[dict[str, Any]],
    *,
    budget: int,
    ask: AskBatch,
) -> dict[str, Any]:
    """Correct every segment, splitting the request when its answer cannot fit.

    A long call sends more text than the model's output ceiling can repeat back as
    JSON, and the provider cuts the answer at ``max_tokens``. Bisecting the segment
    list keeps every request inside the budget, and a single segment that still does
    not fit keeps its source text (flagged uncertain) instead of failing the call.
    """
    if not segments:
        return {"segments": [], "uncertain_items": [], "finish_reason": "stop"}
    if len(segments) > 1 and estimate_correction_tokens(segments) > budget:
        return await _split_and_complete(segments, budget=budget, ask=ask)
    try:
        return dict(await ask(segments))
    except ProviderError as exc:
        if exc.stop_reason != "length":
            raise
        if len(segments) > 1:
            return await _split_and_complete(segments, budget=budget, ask=ask)
        # One segment alone is over the ceiling: publish its ASR text, flagged for
        # review, rather than failing a call that is otherwise correctable.
        return _source_text_result(segments)


class CorrectionClient:
    def __init__(self, runtime: Settings) -> None:
        self._runtime = runtime
        self._direct = is_direct(runtime.active_ai_provider)
        self._ninerouter = direct_client(runtime) if self._direct else None
        base = (runtime.voicesanj_base_url or "").rstrip("/")
        key = normalize_api_key(runtime.voicesanj_api_key)
        if not self._direct and (not base or not key):
            raise ProviderError(
                "correction_provider_configuration",
                "آدرس یا کلید AISERVICE برای تصحیح متن تنظیم نشده است.",
                retryable=False,
            )
        self._base = base
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=15, read=30, write=30, pool=15),
            headers={
                "Authorization": f"Bearer {key}",
                "User-Agent": VOICESANJ_USER_AGENT,
                "Accept": "application/json",
            },
            http2=False,
        )

    async def close(self) -> None:
        if self._ninerouter is not None:
            await self._ninerouter.close()
        await self._client.aclose()

    async def complete_direct(
        self,
        segments: list[dict[str, Any]],
        prompt: str,
        *,
        model: str,
    ) -> dict[str, Any]:
        if self._ninerouter is None:
            raise RuntimeError("direct 9Router correction is not active")
        budget = correction_output_budget(self._runtime)
        result = await _complete_in_batches(
            list(segments),
            budget=budget,
            ask=lambda batch: self._ask_direct(batch, prompt, model, budget),
        )
        result.setdefault("model", model)
        result.setdefault("finish_reason", "stop")
        return result

    async def _ask_direct(
        self,
        segments: list[dict[str, Any]],
        prompt: str,
        model: str,
        max_tokens: int,
    ) -> dict[str, Any]:
        if self._ninerouter is None:
            raise RuntimeError("direct 9Router correction is not active")
        contract = (
            "Only return JSON with keys segments and uncertain_items. "
            "segments must contain exactly one object per source segment, in the same order, "
            "with id, corrected_text and uncertain. Do not add or remove facts, names, numbers, "
            "URLs or Latin tokens. uncertain_items must be an array."
        )
        messages = [
            {
                "role": "system",
                "content": (
                    f"{contract}\n\n{prompt.strip()}\n\n{self._runtime.ninerouter_direct_prompt.strip()}"
                ).strip(),
            },
            {
                "role": "user",
                "content": json.dumps({"segments": segments}, ensure_ascii=False),
            },
        ]
        return await retry_json_chat(
            self._ninerouter,
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            response_format=correction_response_format([str(row["id"]) for row in segments]),
        )

    async def submit(
        self,
        revision: TranscriptRevision,
        segments: list[dict[str, Any]],
        prompt: str,
        *,
        model: str,
    ) -> str:
        if self._direct:
            raise RuntimeError("direct 9Router correction does not create remote tasks")
        body: dict[str, Any] = {
            "model": model,
            "segments": segments,
            "operation": "correction",
            "style": "formal",
            "prompt": prompt,
            "max_tokens": self._runtime.llm_max_tokens,
        }
        response = await self._client.post(
            f"{self._base}/v1/text/process",
            headers={
                "Idempotency-Key": (
                    f"{revision.idempotency_key}-text-{correction_model_index(revision)}"
                )
            },
            json=body,
        )
        self._check(response, 202)
        payload = response.json()
        task_id = payload.get("task_id") if isinstance(payload, dict) else None
        if not isinstance(task_id, str) or not task_id:
            raise ProviderError("correction_provider_response", "شناسه کار تصحیح نامعتبر است.")
        return task_id

    async def status(self, task_id: str) -> dict[str, Any]:
        response = await self._client.get(f"{self._base}/v1/tasks/{task_id}")
        self._check(response, 200)
        payload = response.json()
        if not isinstance(payload, dict):
            raise ProviderError("correction_provider_response", "وضعیت کار تصحیح نامعتبر است.")
        inspect_payload(payload, kind="llm")
        return payload

    async def result(self, task_id: str) -> dict[str, Any]:
        response = await self._client.get(f"{self._base}/v1/tasks/{task_id}/result")
        self._check(response, 200)
        payload = response.json()
        if not isinstance(payload, dict):
            raise ProviderError("correction_provider_response", "خروجی تصحیح نامعتبر است.")
        if isinstance(payload.get("results"), list):
            successful = [row for row in payload["results"] if row.get("status") == "succeeded"]
            if not successful:
                raise ProviderError(
                    "correction_provider_failed",
                    "همه مدل‌های تصحیح ناموفق بودند.",
                    retryable=False,
                )
            payload = successful[0].get("result") or successful[0]
        return dict(payload)

    @staticmethod
    def _check(response: httpx.Response, expected: int) -> None:
        if response.status_code == expected:
            return
        classified = classify_http(response.status_code, response.text, kind="llm")
        if classified is not None:
            raise classified
        raise ProviderError(
            "correction_provider_http",
            f"AISERVICE پاسخ HTTP {response.status_code} داد.",
            retryable=response.status_code >= 500,
        )


def _normalize_monolithic_result(source: list[dict[str, Any]], result: dict[str, Any]) -> None:
    rows = result.get("segments")
    monolithic: str | None = None
    if isinstance(rows, str):
        monolithic = rows.strip()
    elif isinstance(rows, list) and len(rows) == 1 and len(source) > 1:
        item = rows[0]
        item_id = str(item.get("id") or "").strip().lower() if isinstance(item, dict) else ""
        if isinstance(item, dict) and item_id in {"", "all", "transcript"}:
            monolithic = str(item.get("corrected_text") or item.get("text") or "").strip()
        elif isinstance(item, str):
            monolithic = item.strip()
    elif not isinstance(rows, list):
        value = result.get("corrected_text") or result.get("text") or result.get("output")
        if isinstance(value, str):
            monolithic = value.strip()
    if not monolithic:
        return
    lines = [line.strip() for line in monolithic.splitlines() if line.strip()]
    if len(lines) == len(source):
        pieces = lines
    else:
        words = monolithic.split()
        weights = [max(1, len(str(item.get("text") or "").split())) for item in source]
        total_weight = sum(weights)
        pieces = []
        start = 0
        consumed = 0
        for index, (original, weight) in enumerate(zip(source, weights, strict=True)):
            consumed += weight
            end = (
                len(words)
                if index == len(source) - 1
                else round(len(words) * consumed / total_weight)
            )
            piece = " ".join(words[start:end]).strip()
            pieces.append(piece or str(original.get("text") or "").strip())
            start = end
    normalized_rows = []
    normalized_uncertain = list(result.get("uncertain_items") or [])
    for original, piece in zip(source, pieces, strict=True):
        normalized_rows.append({"id": original["id"], "corrected_text": piece, "uncertain": True})
        normalized_uncertain.append(
            {
                "segment_id": original["id"],
                "source": original["text"],
                "suggestion": piece,
                "reason": "خروجی مدل یکپارچه بود و مرزبندی بخش‌ها به‌صورت خودکار بازسازی شد.",
            }
        )
    result["segments"] = normalized_rows
    result["uncertain_items"] = normalized_uncertain
    result["normalized_from"] = "monolithic_text"


def validate_result(
    source: list[dict[str, Any]], result: dict[str, Any], *, max_uncertain_ratio: float
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    finish_reason = result.get("finish_reason")
    if finish_reason not in (None, "stop"):
        raise ValueError(f"correction output is incomplete: {finish_reason}")
    _normalize_monolithic_result(source, result)
    rows = result.get("segments")
    uncertain_items = result.get("uncertain_items") or []
    if not isinstance(rows, list) or len(rows) != len(source):
        raise ValueError("correction segment count changed")
    if not isinstance(uncertain_items, list):
        raise ValueError("correction uncertain_items is invalid")
    uncertain_ids = {
        str(item.get("segment_id"))
        for item in uncertain_items
        if isinstance(item, dict) and item.get("segment_id")
    }
    validated: list[dict[str, Any]] = []
    fallback_items: list[dict[str, Any]] = []
    for original, corrected in zip(source, rows, strict=True):
        if not isinstance(corrected, dict) or str(corrected.get("id")) != original["id"]:
            raise ValueError("correction segment ids or order changed")
        text = str(corrected.get("corrected_text") or "").strip()
        is_uncertain = bool(corrected.get("uncertain")) or original["id"] in uncertain_ids
        words = text.split()
        reason: str | None = None
        if not text:
            reason = "empty segment"
        elif (
            NUMBER_TOKEN.findall(original["text"]) != NUMBER_TOKEN.findall(text)
            and not is_uncertain
        ):
            reason = "critical number changed without an uncertain item"
        elif len(words) >= 8 and len(set(words)) <= max(2, len(words) // 5):
            reason = "abnormal repetition"
        if reason is not None:
            # Keep the original ASR text for this one segment instead of rejecting the whole
            # correction: nothing unsafe is published and the segment is flagged for review.
            fallback_items.append(
                {
                    "segment_id": original["id"],
                    "source": original["text"],
                    "suggestion": text,
                    "reason": "تصحیح این بخش نامعتبر بود و متن اصلی حفظ شد.",
                }
            )
            text = str(original["text"]).strip()
            is_uncertain = True
        validated.append({**original, "corrected_text": text, "uncertain": is_uncertain})
    if len(fallback_items) * 2 > len(validated):
        raise ValueError("correction rejected for most segments")
    uncertain_items = [*uncertain_items, *fallback_items]
    normalized_uncertain = [
        item if isinstance(item, dict) else {"reason": str(item)} for item in uncertain_items
    ]
    ratio = sum(1 for item in validated if item["uncertain"]) / max(len(validated), 1)
    result["validation_metrics"] = {
        "uncertain_count": sum(1 for item in validated if item["uncertain"]),
        "uncertain_ratio": ratio,
        "uncertain_warning": ratio > max_uncertain_ratio,
        "uncertain_warning_threshold": max_uncertain_ratio,
    }
    return validated, normalized_uncertain


async def activate_revision(
    session: AsyncSession,
    *,
    transcript: Transcript,
    revision: TranscriptRevision,
    segments: list[dict[str, Any]],
    uncertain_items: list[dict[str, Any]],
    result: dict[str, Any],
) -> None:
    for position, item in enumerate(segments):
        session.add(
            TranscriptRevisionSegment(
                revision_id=revision.id,
                tenant_id=revision.tenant_id,
                source_utterance_id=UUID(item["id"]),
                position=position,
                channel=item["channel"],
                t_start_ms=item["t_start_ms"],
                t_end_ms=item["t_end_ms"],
                source_text=item["text"],
                corrected_text=item["corrected_text"],
                confidence=item.get("confidence"),
                uncertain=item["uncertain"],
                metadata_json=item.get("metadata"),
            )
        )
    call = await session.get(Call, transcript.call_id)
    asr = (
        await session.get(AsrTranscriptRevision, transcript.active_asr_revision_id)
        if transcript.active_asr_revision_id
        else None
    )
    corrected_text = render_turns(
        ((item["channel"], item["t_start_ms"], item["corrected_text"]) for item in segments),
        call.direction if call else None,
        asr.speaker_mode if asr else None,
    )
    now = datetime.now(UTC)
    revision.status = "succeeded"
    revision.corrected_text = corrected_text
    revision.provider_model = str(result.get("model") or "") or None
    revision.uncertain_items = uncertain_items
    revision.metrics = {
        **(revision.metrics or {}),
        "usage": result.get("usage"),
        "finish_reason": result.get("finish_reason"),
        "normalized_from": result.get("normalized_from"),
        **(result.get("validation_metrics") or {}),
    }
    revision.completed_at = now
    revision.activated_at = now
    transcript.corrected_text = corrected_text
    transcript.corrected_at = now
    transcript.active_revision_id = revision.id
