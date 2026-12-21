from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import session_scope
from app.errors import ApiError
from app.logging import log_context
from app.metrics import credit_rejects_total, ingest_total, upload_latency_seconds
from app.models import (
    AsrStreamShadowJob,
    AudioObject,
    Call,
    CallOperatorAssignment,
    CreditReservation,
    Job,
    Tenant,
)
from app.schemas import IngestAccepted
from app.services import (
    billing,
    call_parties,
    entitlements,
    outbox,
    plan_credit,
    processing_events,
    progress,
    storage_admission,
    token_quota,
)
from app.services.audio import probe_wav_bytes, probe_wav_file
from app.services.phone_numbers import latin_digits, normalize_call_number
from app.services.platform import capability_model, effective_models
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

DIRECTIONS = ("inbound", "outbound", "internal")


@dataclass(frozen=True)
class IngestResult:
    accepted: IngestAccepted
    replayed: bool


def call_number_issues(
    raw_caller: str | None,
    raw_dialed: str | None,
    caller_number: str | None,
    dialed_number: str | None,
    *,
    require_caller: bool = True,
) -> list[str]:
    """Name the missing call numbers without echoing their values.

    Dialplan labels such as "recordcheck" normalize to an empty string because they
    contain no digits; the message says so instead of the generic "required" text.
    """
    issues: list[str] = []
    if require_caller and not caller_number:
        issues.append(
            "caller_number is missing"
            if not (raw_caller or "").strip()
            else "caller_number contains no dialable digits"
        )
    if not dialed_number:
        issues.append(
            "dialed_number is missing"
            if not (raw_dialed or "").strip()
            else "dialed_number contains no dialable digits"
        )
    return issues


def resolve_uniqueid(raw: str | None) -> str:
    value = (raw or "").strip()
    return value or f"manual-{uuid4()}"


def resolve_window(
    started_at: datetime | None, ended_at: datetime | None, duration_ms: int
) -> tuple[datetime, datetime]:
    span = timedelta(milliseconds=max(duration_ms, 0))
    if started_at is None and ended_at is None:
        ended = datetime.now(UTC)
        return ended - span, ended
    if started_at is None:
        assert ended_at is not None
        return ended_at - span, ended_at
    if ended_at is None:
        return started_at, started_at + span
    if ended_at < started_at:
        raise ApiError("invalid_request", "ended_at must be after started_at")
    return started_at, ended_at


async def accept_upload(
    *,
    tenant_id: UUID,
    payload: bytes | Path,
    asterisk_uniqueid: str,
    caller_number: str | None,
    dialed_number: str,
    started_at: datetime | None,
    ended_at: datetime | None,
    direction: str | None = None,
    agent_extension: str | None = None,
    caller_extension: str | None = None,
    dialed_extension: str | None = None,
    pbx_evidence: str | None = None,
    pbx_host_uuid: UUID | None = None,
    manual_operator_id: UUID | None = None,
    campaign_id: str | None = None,
    source: str | None = None,
    external_reference: str | None = None,
    idempotency_key: str | None = None,
    call_type: str = "answered",
    billable: bool = True,
    voicemail_context: str | None = None,
    voicemail_folder: str | None = None,
    voicemail_message_id: str | None = None,
) -> IngestResult:
    """§4.3 upload contract: validate, reserve credit, store, queue ASR."""
    upload_started = time.monotonic()
    settings = get_settings()
    unique_id = resolve_uniqueid(asterisk_uniqueid)
    raw_caller, raw_dialed = caller_number, dialed_number
    caller_number = normalize_call_number(caller_number or "") or None
    dialed_number = normalize_call_number(dialed_number)
    if agent_extension is not None:
        agent_extension = latin_digits(agent_extension.strip()) or None
    if caller_extension is not None:
        caller_extension = latin_digits(caller_extension.strip()) or None
    if dialed_extension is not None:
        dialed_extension = latin_digits(dialed_extension.strip()) or None
    if not dialed_number and pbx_evidence:
        dialed_number = raw_dialed.strip()
    issues = call_number_issues(
        raw_caller,
        raw_dialed,
        caller_number,
        dialed_number,
        require_caller=call_type != "voicemail",
    )
    if issues:
        raise ApiError("invalid_request", "; ".join(issues))
    if direction is not None and direction not in DIRECTIONS:
        raise ApiError("invalid_request", f"direction must be one of {', '.join(DIRECTIONS)}")
    if idempotency_key is not None and idempotency_key.strip() not in ("", unique_id):
        logger.info(
            "idempotency key differs from the asterisk uniqueid; deduplicating on the uniqueid",
            extra={"extra_fields": {"asterisk_uniqueid": unique_id}},
        )

    # A caller that sends an Idempotency-Key opted in to payload binding: replaying the same
    # unique ID with different parties is a client bug, not a retry.
    replay = await _replay(
        tenant_id,
        unique_id,
        parties=(caller_number, dialed_number) if idempotency_key else None,
        promote_missed=call_type == "answered",
    )
    if replay is not None:
        ingest_total.labels(result="replay").inc()
        upload_latency_seconds.labels(result="replay").observe(time.monotonic() - upload_started)
        return IngestResult(accepted=replay, replayed=True)

    payload_size = payload.stat().st_size if isinstance(payload, Path) else len(payload)
    if payload_size == 0:
        raise ApiError("unsupported_audio", "empty upload")
    if payload_size > settings.max_extracted_audio_bytes:
        raise ApiError(
            "unsupported_audio",
            f"audio exceeds {settings.max_extracted_audio_bytes // (1024 * 1024)} MB",
        )

    probe = (
        await probe_wav_file(payload)
        if isinstance(payload, Path)
        else await probe_wav_bytes(payload)
    )
    started_at, ended_at = resolve_window(started_at, ended_at, probe.duration_ms)

    client_ms = max(int((ended_at - started_at).total_seconds() * 1000), 0)
    if client_ms and abs(client_ms - probe.duration_ms) / max(client_ms, 1) > (
        settings.duration_mismatch_tolerance
    ):
        logger.warning(
            "client timestamps disagree with probed duration; trusting the file",
            extra={
                "extra_fields": {
                    "client_ms": client_ms,
                    "probed_ms": probe.duration_ms,
                    "asterisk_uniqueid": unique_id,
                }
            },
        )

    now = datetime.now(UTC)
    plan_term = await plan_credit.current_plan_term(tenant_id, now) if billable else None
    plan_price = plan_term.price_per_minute_toman if plan_term is not None else 0
    storage = get_storage()
    try:
        async with session_scope(tenant_id) as session:
            tenant = await session.get(Tenant, tenant_id)
            if tenant is None:
                raise ApiError("unauthorized", "tenant not found")
            if billable:
                if plan_term is not None:
                    await plan_credit.ensure_term_credit(session, tenant_id, plan_term, now)
                entitlement = await entitlements.effective(session, tenant_id)
                entitlement = await entitlements.require_upload_consumption(
                    session,
                    tenant_id,
                    price_per_minute_toman=(
                        plan_price if plan_price > 0 else entitlement.price_per_minute_toman
                    ),
                )
                # New AI work is refused once the plan's LLM tokens are used up; calls already
                # accepted keep processing.
                await token_quota.require_budget(session, tenant_id)
            else:
                # Not billed per minute (voicemail), but still needs a running subscription:
                # an expired tenant must not keep consuming ASR and LLM work for free.
                await entitlements.require_consumption(session, tenant_id)
                await token_quota.require_budget(session, tenant_id)

            parties = await call_parties.resolve(
                session,
                tenant_id,
                host_uuid=pbx_host_uuid,
                caller=raw_caller,
                dialed=raw_dialed,
                direction=direction,
                agent=agent_extension,
                caller_extension=caller_extension,
                dialed_extension=dialed_extension,
                evidence=pbx_evidence,
                call_type=call_type,
            )
            call_values = dict(
                tenant_id=tenant_id,
                asterisk_uniqueid=unique_id,
                caller_number=caller_number,
                dialed_number=dialed_number,
                direction=parties.direction,
                agent_extension=parties.agent_extension,
                caller_extension=parties.caller_extension,
                dialed_extension=parties.dialed_extension,
                pbx_evidence=parties.evidence,
                raw_caller_number=raw_caller,
                raw_dialed_number=raw_dialed,
                campaign_id=(campaign_id or "").strip() or None,
                source=(source or "").strip() or None,
                external_reference=(external_reference or "").strip() or None,
                call_type=call_type,
                voicemail_context=voicemail_context,
                voicemail_folder=voicemail_folder,
                voicemail_message_id=voicemail_message_id,
                started_at=started_at,
                ended_at=ended_at,
                duration_ms=probe.duration_ms,
                status="received",
                **progress.values_for_status("received"),
            )
            call = None
            if call_type == "answered":
                call = await session.scalar(
                    select(Call)
                    .where(
                        Call.tenant_id == tenant_id,
                        Call.asterisk_uniqueid == unique_id,
                        Call.status == "missed",
                        Call.audio_id.is_(None),
                    )
                    .with_for_update()
                )
            if call is None:
                call = Call(**call_values)
                session.add(call)
            else:
                for field, value in call_values.items():
                    setattr(call, field, value)
                call.updated_at = now
                # The missed event may have assigned a different operator or party role.
                await session.execute(
                    update(CallOperatorAssignment)
                    .where(
                        CallOperatorAssignment.tenant_id == tenant_id,
                        CallOperatorAssignment.call_id == call.id,
                        CallOperatorAssignment.superseded_at.is_(None),
                    )
                    .values(superseded_at=now)
                )
            await session.flush()
            if manual_operator_id is not None and agent_extension is not None:
                session.add(
                    CallOperatorAssignment(
                        tenant_id=tenant_id,
                        call_id=call.id,
                        operator_id=manual_operator_id,
                        agent_extension=agent_extension,
                        party_role="uploader",
                        assignment_source="manual_operator_upload",
                    )
                )
            else:
                await call_parties.assign(session, call, parties)
            log_context(call_id=str(call.id))
            received = progress.values_for_status("received")
            await processing_events.record(
                session,
                tenant_id=tenant_id,
                call_id=call.id,
                kind="pipeline",
                status="received",
                progress_pct=int(received["progress_pct"]),
                message=str(received["progress_detail"]),
            )

            reservation = None
            if billable:
                try:
                    reservation = await billing.reserve(
                        session,
                        tenant=tenant,
                        call_id=call.id,
                        duration_ms=probe.duration_ms,
                        price_per_minute_toman=entitlement.price_per_minute_toman,
                    )
                except ApiError as exc:
                    if exc.code == "insufficient_credit":
                        credit_rejects_total.inc()
                        ingest_total.labels(result="insufficient_credit").inc()
                    raise

                call.status = "reserved"
                reserved = progress.values_for_status("reserved")
                call.progress_pct = int(reserved["progress_pct"])
                call.progress_detail = str(reserved["progress_detail"])
                await processing_events.record(
                    session,
                    tenant_id=tenant_id,
                    call_id=call.id,
                    kind="pipeline",
                    status="reserved",
                    progress_pct=int(reserved["progress_pct"]),
                    message=str(reserved["progress_detail"]),
                )
            call_id = call.id
            object_key = f"{tenant_id}/{call_id}.wav"
            admission = await storage_admission.reserve(
                session,
                tenant_id,
                key=object_key,
                bucket=storage.bucket,
                size=probe.bytes,
                timezone=tenant.timezone,
                product=tenant.product,
            )
            reservation_id = reservation.id if reservation is not None else None
            retention_days = tenant.audio_retention_days
    except IntegrityError:
        replay = await _replay(
            tenant_id,
            unique_id,
            parties=(caller_number, dialed_number) if idempotency_key else None,
            promote_missed=call_type == "answered",
        )
        if replay is None:
            raise ApiError(
                "internal", "upload conflicted with a failed attempt; retry", retryable=True
            ) from None
        ingest_total.labels(result="replay").inc()
        upload_latency_seconds.labels(result="replay").observe(time.monotonic() - upload_started)
        return IngestResult(accepted=replay, replayed=True)

    try:
        if isinstance(payload, Path):
            await storage.put_path(object_key, payload)
        else:
            await storage.put(object_key, payload)
    except Exception as exc:
        async with session_scope(tenant_id) as session:
            if admission is not None:
                await storage_admission.discard(session, tenant_id, object_key)
            if billable:
                await billing.release(session, tenant_id=tenant_id, call_id=call_id)
            await session.execute(
                update(Call)
                .where(Call.id == call_id)
                .values(
                    status="failed_terminal",
                    error_code="storage_unavailable",
                    **progress.values_for_status("failed_terminal"),
                )
            )
            await processing_events.record(
                session,
                tenant_id=tenant_id,
                call_id=call_id,
                kind="pipeline",
                level="error",
                status="failed_terminal",
                message="ذخیره فایل صوتی ناموفق بود",
                error_code="storage_unavailable",
                error_detail=(
                    "ذخیره‌سازی یا ثبت فایل صوتی ناموفق بود؛ دوباره تلاش می‌شود. "
                    "کد مرجع: storage_unavailable"
                ),
            )
        upload_latency_seconds.labels(result="storage_error").observe(
            time.monotonic() - upload_started
        )
        ingest_total.labels(result="storage_error").inc()
        logger.exception(
            "audio storage failed",
            extra={"extra_fields": {"tenant_id": str(tenant_id), "call_id": str(call_id)}},
        )
        raise ApiError("internal", "could not store audio") from exc

    try:
        async with session_scope(tenant_id) as session:
            audio = AudioObject(
                tenant_id=tenant_id,
                bucket=storage.bucket,
                object_key=object_key,
                sha256=probe.sha256,
                bytes=probe.bytes,
                sample_rate=probe.sample_rate,
                channels=probe.channels,
                duration_ms=probe.duration_ms,
                expires_at=datetime.now(UTC) + timedelta(days=retention_days),
            )
            session.add(audio)
            await session.flush()
            await storage_admission.commit(session, audio, admission)
            await session.execute(
                update(Call)
                .where(Call.id == call_id, Call.status == ("reserved" if billable else "received"))
                .values(
                    audio_id=audio.id,
                    status="stored",
                    updated_at=datetime.now(UTC),
                    **progress.values_for_status("stored"),
                )
            )
            if (
                settings.asr_stream_lab_tenant_id == tenant_id
                and settings.asr_stream_lab_auto_model
            ):
                shadow_id = uuid4()
                unsupported = (
                    probe.codec != "pcm_s16le"
                    or probe.sample_rate not in (8000, 16000)
                    or probe.channels not in (1, 2)
                    or not 0 < probe.duration_ms <= 240_000
                    or not 0 < probe.bytes <= 16 * 1024 * 1024
                )
                session.add(
                    AsrStreamShadowJob(
                        id=shadow_id,
                        tenant_id=tenant_id,
                        call_id=call_id,
                        upload_id=shadow_id,
                        auto_audio_id=audio.id,
                        asset_sha256=audio.sha256,
                        mode="channelized_call" if probe.channels == 2 else "mono_call",
                        model=settings.asr_stream_lab_auto_model,
                        error_code="asr_stream_invalid_audio" if unsupported else None,
                        completed_at=datetime.now(UTC) if unsupported else None,
                    )
                )
            stored = progress.values_for_status("stored")
            await processing_events.record(
                session,
                tenant_id=tenant_id,
                call_id=call_id,
                kind="pipeline",
                status="stored",
                progress_pct=int(stored["progress_pct"]),
                message=str(stored["progress_detail"]),
            )
            models = await effective_models(session)
            job = Job(
                tenant_id=tenant_id,
                call_id=call_id,
                kind="asr",
                status="queued",
                attempt=0,
                ai_provider=models["asr_ai_provider"],
                ai_model=capability_model(models, "asr"),
            )
            session.add(job)
            await session.flush()
            await processing_events.record(
                session,
                tenant_id=tenant_id,
                call_id=call_id,
                kind="asr",
                status="queued",
                progress_pct=int(stored["progress_pct"]),
                message="تبدیل گفتار در صف پردازش قرار گرفت",
                step_key=f"{job.id}:queued:0",
            )
            outbox_id = await outbox.stage_job(
                session,
                job_id=job.id,
                tenant_id=tenant_id,
                call_id=call_id,
                kind="asr",
            )
    except Exception as exc:
        async with session_scope(tenant_id) as session:
            if admission is not None:
                await storage_admission.discard(session, tenant_id, object_key)
            else:
                from app.services.audio_lifecycle import queue_delete

                await queue_delete(session, tenant_id, storage.bucket, object_key, probe.bytes)
            if billable:
                await billing.release(session, tenant_id=tenant_id, call_id=call_id)
            await session.execute(
                update(Call)
                .where(Call.id == call_id)
                .values(
                    status="failed_terminal",
                    error_code="internal",
                    **progress.values_for_status("failed_terminal"),
                )
            )
            await processing_events.record(
                session,
                tenant_id=tenant_id,
                call_id=call_id,
                kind="pipeline",
                level="error",
                status="failed_terminal",
                message="ثبت اطلاعات فایل صوتی ناموفق بود",
                error_code="internal",
                error_detail=(
                    "ذخیره‌سازی یا ثبت فایل صوتی ناموفق بود؛ دوباره تلاش می‌شود. "
                    "کد مرجع: storage_unavailable"
                ),
            )
        upload_latency_seconds.labels(result="metadata_error").observe(
            time.monotonic() - upload_started
        )
        ingest_total.labels(result="metadata_error").inc()
        raise ApiError("internal", "could not record the upload") from exc

    try:
        await outbox.dispatch_one(outbox_id, tenant_id)
    except Exception:
        logger.exception(
            "immediate ASR dispatch failed; durable dispatcher will retry",
            extra={"extra_fields": {"call_id": str(call_id)}},
        )
    upload_latency_seconds.labels(result="accepted").observe(time.monotonic() - upload_started)
    ingest_total.labels(result="accepted").inc()
    return IngestResult(
        accepted=IngestAccepted(call_id=call_id, status="queued", reservation_id=reservation_id),
        replayed=False,
    )


async def _reservation_id(session: AsyncSession, call_id: UUID) -> UUID | None:
    result = await session.execute(
        select(CreditReservation.id).where(CreditReservation.call_id == call_id)
    )
    return result.scalar_one_or_none()


async def _replay(
    tenant_id: UUID,
    unique_id: str,
    parties: tuple[str | None, str] | None = None,
    *,
    promote_missed: bool = False,
) -> IngestAccepted | None:
    """Resolve an upload retry against an existing call with the same unique ID.

    With `parties` (caller, dialed), a replay whose numbers differ from the stored call raises
    `conflict_idempotency`. A metadata-only missed event is provisional until audio arrives.
    """
    async with session_scope(tenant_id) as session:
        existing = (
            await session.execute(
                select(Call).where(Call.tenant_id == tenant_id, Call.asterisk_uniqueid == unique_id)
            )
        ).scalar_one_or_none()
        if existing is None:
            return None
        if promote_missed and existing.status == "missed" and existing.audio_id is None:
            return None
        if existing.status == "failed_terminal" and existing.audio_id is None:
            # Upload-stage failure: no audio was stored, so a 200 replay would make the
            # FreePBX module delete its only copy. Retire the dead row (its credit hold was
            # already released) so this retry ingests the recording as a fresh call.
            await session.execute(
                update(Call)
                .where(
                    Call.id == existing.id,
                    Call.asterisk_uniqueid == unique_id,
                    Call.status == "failed_terminal",
                )
                .values(asterisk_uniqueid=f"{unique_id}#failed-{existing.id}")
            )
            return None
        if parties is not None and (existing.caller_number, existing.dialed_number) != parties:
            raise ApiError(
                "conflict_idempotency",
                "این شناسه تماس قبلاً با شماره‌های دیگری ثبت شده؛ برای تماس جدید شناسه جدید بفرستید",
            )
        if existing.audio_id is None and existing.status in {"received", "reserved"}:
            raise ApiError(
                "internal",
                "ذخیرهٔ صوت هنوز کامل نشده است. ارسال را دوباره امتحان کنید.",
                retryable=True,
            )
        return IngestAccepted(
            call_id=existing.id,
            status=existing.status,
            reservation_id=await _reservation_id(session, existing.id),
        )
