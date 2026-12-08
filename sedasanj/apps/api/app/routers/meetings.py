"""Meetings: app pairing, chunked upload from Jalase-Negar and the panel's meeting views."""

from __future__ import annotations

import json
import logging
import math
import re
import secrets
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, Query, Request, Response, UploadFile, status
from fastapi import Path as PathParam
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope, session_scope
from app.deps import (
    ApiKeySession,
    ControlSession,
    MeetingActorDep,
    MeetingsKeyDep,
    OperatorDep,
    PublicSession,
    TenantSession,
    UserDep,
    client_ip,
)
from app.errors import ApiError
from app.models import (
    ApiKey,
    AudioObject,
    JalaseNegarRelease,
    Meeting,
    MeetingAttendee,
    MeetingChunk,
    MeetingDocument,
    MeetingEvent,
    MeetingMinutes,
    MeetingPairingCode,
    MeetingSegment,
    MeetingSpeaker,
    SpeakerProfile,
    Tenant,
    User,
)
from app.schemas import (
    DocumentEdit,
    MeetingAttendeeOut,
    MeetingChunkOut,
    MeetingConfigValidation,
    MeetingDetail,
    MeetingDeviceOut,
    MeetingEventOut,
    MeetingFinishIn,
    MeetingFinishOut,
    MeetingLimits,
    MeetingListItem,
    MeetingMinutesOut,
    MeetingPage,
    MeetingPairedTenant,
    MeetingPairedUser,
    MeetingPairIn,
    MeetingPairingCodeCreate,
    MeetingPairingCodeOut,
    MeetingPairOut,
    MeetingPatch,
    MeetingSegmentOut,
    MeetingSessionIn,
    MeetingSessionOut,
    MeetingSpeakerOut,
    MeetingStatusOut,
    MeetingTranscriptIn,
    MeetingTranscriptOut,
)
from app.security import generate_api_key, hash_api_key
from app.services import (
    audit,
    billing,
    diarization_proxy,
    document_pdf,
    entitlements,
    jalase_accounts,
    jalase_output_types,
    meeting_documents,
    meeting_ingest,
    meeting_progress,
    plan_credit,
    ratelimit,
    speaker_profiles,
    token_quota,
)
from app.services.api_scopes import MOBILE_KEY_SCOPES
from app.services.audio_lifecycle import (
    has_audio_reference,
    protect_tenant_media,
    retire_audio,
    stream_audio,
)
from app.services.call_export import to_jalali
from app.services.meeting_audio import diarization_upload_name
from app.services.meeting_scope import (
    apply_meeting_scope,
    sees_all,
)
from app.services.queue import (
    JOB_MEETING_AUDIO,
    JOB_MEETING_CHUNK,
    JOB_MEETING_MINUTES,
    QUEUE_MEETING,
    get_queue,
)
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/meetings", tags=["meetings"])

PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAIRING_CODE_LENGTH = 8
UPLOAD_READ_BYTES = 1024 * 1024
_RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


def _limits() -> MeetingLimits:
    settings = get_settings()
    return MeetingLimits(
        chunk_max_bytes=settings.meeting_chunk_max_bytes,
        chunk_seconds_target=settings.meeting_chunk_seconds_target,
        chunk_seconds_max=settings.meeting_chunk_seconds_max,
    )


def _normalize_pairing_code(raw: str) -> str:
    return re.sub(r"[\s-]+", "", raw).upper()


def _not_found() -> ApiError:
    return ApiError("meeting_not_found", "جلسه پیدا نشد؛ فهرست جلسه‌ها را تازه کنید")


async def _tenant_active_check(session: AsyncSession, tenant_id: UUID) -> Tenant:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("unauthorized", "tenant not found")
    if tenant.status != "active":
        raise ApiError("tenant_suspended", f"tenant is {tenant.status}")
    return tenant


async def _require_session_upload(
    session: AsyncSession, tenant: Tenant
) -> entitlements.Entitlements:
    now = datetime.now(UTC)
    plan_term = await plan_credit.current_plan_term(tenant.id, now)
    if plan_term is not None:
        await plan_credit.ensure_term_credit(session, tenant.id, plan_term, now)
    plan_price = plan_term.price_per_minute_toman if plan_term is not None else 0
    entitlement = await entitlements.effective(session, tenant.id)
    entitlement = await entitlements.require_upload_consumption(
        session,
        tenant.id,
        price_per_minute_toman=plan_price if plan_price > 0 else entitlement.price_per_minute_toman,
    )
    try:
        await token_quota.require_budget(session, tenant.id)
    except ApiError as exc:
        if exc.code != "token_quota_exceeded" or tenant.product != jalase_accounts.PRODUCT:
            raise
        raise ApiError(
            "token_quota_exceeded",
            "ساعت پلن شما تمام شده است؛ از «پلن و مصرف» پلن بگیرید یا ساعت شارژ کنید.",
        ) from exc
    return entitlement


# --------------------------------------------------------------------------- pairing and devices


@router.post(
    "/devices/pairing-codes",
    response_model=MeetingPairingCodeOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_pairing_code(
    payload: MeetingPairingCodeCreate,
    request: Request,
    session: ControlSession,
    principal: UserDep,
) -> MeetingPairingCodeOut:
    """One-time code (shown in the QR/config file) that the app swaps for its own token."""
    assert principal.tenant_id is not None
    await ratelimit.enforce(f"meeting-pairing-code:{principal.id}", 10)
    settings = get_settings()
    code = "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(PAIRING_CODE_LENGTH))
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.meeting_pairing_ttl_minutes)
    session.add(
        MeetingPairingCode(
            tenant_id=principal.tenant_id,
            user_id=principal.id,
            code_hash=hash_api_key(code),
            label=(payload.label or "").strip() or None,
            expires_at=expires_at,
        )
    )
    await session.flush()
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="meeting.pairing_code.create",
        payload={"expires_at": expires_at.isoformat()},
        ip=client_ip(request),
    )
    return MeetingPairingCodeOut(
        pairing_code=code, expires_at=expires_at, server_url=settings.public_base_url
    )


@router.post("/devices/pair", response_model=MeetingPairOut, status_code=status.HTTP_201_CREATED)
async def pair_device(
    payload: MeetingPairIn, request: Request, session: PublicSession
) -> MeetingPairOut:
    """Swap a pairing code for a personal token; the token is returned exactly once."""
    out, _key_id, _tenant_id, _user_id = await redeem_pairing_code(
        session, payload, client_ip(request)
    )
    return out


async def redeem_pairing_code(
    session: AsyncSession, payload: MeetingPairIn, ip: str | None
) -> tuple[MeetingPairOut, UUID, UUID, UUID]:
    """Consume a pairing code; returns the token plus the new key, tenant and user ids."""
    settings = get_settings()
    await ratelimit.enforce(
        f"meeting-pair:{ip or 'unknown'}", settings.rate_limit_meeting_pairing_per_minute
    )
    invalid = ApiError(
        "meeting_pairing_invalid", "کد جفت‌سازی نامعتبر یا منقضی است؛ در پنل کد جدید بسازید"
    )
    now = datetime.now(UTC)
    code = (
        await session.execute(
            select(MeetingPairingCode)
            .where(
                MeetingPairingCode.code_hash
                == hash_api_key(_normalize_pairing_code(payload.pairing_code))
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if code is None or code.used_at is not None or code.expires_at <= now:
        raise invalid
    user = await session.get(User, code.user_id)
    if user is None or user.tenant_id != code.tenant_id:
        raise invalid
    tenant = await _tenant_active_check(session, code.tenant_id)

    active = int(
        (
            await session.execute(
                select(func.count())
                .select_from(ApiKey)
                .where(
                    ApiKey.user_id == user.id,
                    ApiKey.kind == "mobile",
                    ApiKey.revoked_at.is_(None),
                )
            )
        ).scalar_one()
    )
    if active >= settings.meeting_token_limit:
        raise ApiError(
            "meeting_token_limit",
            f"حداکثر {settings.meeting_token_limit} دستگاه فعال مجاز است؛ یک دستگاه را ابطال کنید",
        )

    secret, prefix, key_hash = generate_api_key()
    api_key = ApiKey(
        tenant_id=code.tenant_id,
        user_id=user.id,
        kind="mobile",
        key_hash=key_hash,
        key_prefix=prefix,
        label=payload.device_label.strip(),
        archive_format="gzip",
        scopes=list(MOBILE_KEY_SCOPES),
    )
    session.add(api_key)
    code.used_at = now
    await session.flush()
    await audit.record(
        session,
        actor_type="user",
        actor_id=user.id,
        tenant_id=code.tenant_id,
        action="meeting.device.pair",
        payload={
            "api_key_id": str(api_key.id),
            "platform": payload.platform,
            "app_version": payload.app_version,
        },
        ip=ip,
    )
    out = MeetingPairOut(
        token=secret,
        token_prefix=prefix,
        user=MeetingPairedUser(display_name=user.display_name),
        tenant=MeetingPairedTenant(name=tenant.name, id=str(tenant.id)),
        limits=_limits(),
    )
    return out, api_key.id, code.tenant_id, user.id


@router.get("/devices")
async def list_devices(
    session: ControlSession, principal: UserDep
) -> dict[str, list[MeetingDeviceOut]]:
    rows = (
        (
            await session.execute(
                select(ApiKey)
                .where(
                    ApiKey.user_id == principal.id,
                    ApiKey.kind == "mobile",
                    ApiKey.tenant_id == principal.tenant_id,
                )
                .order_by(ApiKey.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return {
        "items": [
            MeetingDeviceOut(
                id=row.id,
                label=row.label,
                token_prefix=row.key_prefix,
                last_used_at=row.last_used_at,
                created_at=row.created_at,
                revoked_at=row.revoked_at,
            )
            for row in rows
        ]
    }


@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_device(
    device_id: UUID, request: Request, session: ControlSession, principal: UserDep
) -> None:
    revoked = await session.execute(
        update(ApiKey)
        .where(
            ApiKey.id == device_id,
            ApiKey.user_id == principal.id,
            ApiKey.kind == "mobile",
            ApiKey.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
        .returning(ApiKey.id)
    )
    if revoked.scalar_one_or_none() is None:
        raise ApiError("not_found", "دستگاه پیدا نشد؛ فهرست دستگاه‌ها را تازه کنید")
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="meeting.device.revoke",
        payload={"api_key_id": str(device_id)},
        ip=client_ip(request),
    )


@router.get("/config/validate", response_model=MeetingConfigValidation)
async def validate_config(principal: MeetingsKeyDep) -> MeetingConfigValidation:
    """Connection test for the app; also lets it compare its clock with the server."""
    assert principal.tenant_id is not None and principal.user_id is not None
    async with session_scope(None, staff=True) as session:
        user = await session.get(User, principal.user_id)
        tenant = await session.get(Tenant, principal.tenant_id)
    if user is None or tenant is None:
        raise ApiError("unauthorized", "user no longer exists")
    return MeetingConfigValidation(
        ok=True,
        user=MeetingPairedUser(display_name=user.display_name),
        tenant=MeetingPairedTenant(name=tenant.name, id=str(tenant.id)),
        limits=_limits(),
        server_time=datetime.now(UTC),
    )


# --------------------------------------------------------------------------- app: session cycle


async def _owned_meeting(
    session: AsyncSession,
    meeting_id: UUID,
    principal_user_id: UUID,
    tenant_id: UUID,
    *,
    lock: bool = False,
) -> Meeting:
    stmt = select(Meeting).where(
        Meeting.id == meeting_id,
        Meeting.tenant_id == tenant_id,
        Meeting.owner_user_id == principal_user_id,
    )
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    meeting = (await session.execute(stmt)).scalar_one_or_none()
    if meeting is None:
        raise _not_found()
    return meeting


async def _save_attendees(
    session: AsyncSession, meeting: Meeting, payload: MeetingSessionIn
) -> None:
    """Store the people marked as present; ones the server has not synced yet keep their name."""
    unique = {a.profile_client_id: a for a in payload.attendees}
    if not unique:
        return
    resolved = await speaker_profiles.resolve_profile_ids(
        session,
        tenant_id=meeting.tenant_id,
        user_id=meeting.owner_user_id,
        client_ids=set(unique),
    )
    for client_id, attendee in unique.items():
        session.add(
            MeetingAttendee(
                tenant_id=meeting.tenant_id,
                meeting_id=meeting.id,
                profile_client_id=client_id,
                profile_id=resolved.get(client_id),
                name=attendee.name,
            )
        )
    await session.flush()


@router.post("/sessions", response_model=MeetingSessionOut)
async def create_session(
    payload: MeetingSessionIn,
    response: Response,
    principal: MeetingsKeyDep,
    session: ApiKeySession,
) -> MeetingSessionOut:
    """Start (or resume) a meeting; idempotent on the app's own `client_meeting_id`."""
    assert principal.tenant_id is not None and principal.user_id is not None
    tenant_id, user_id = principal.tenant_id, principal.user_id
    settings = get_settings()

    existing = (
        await session.execute(
            select(Meeting).where(
                Meeting.tenant_id == tenant_id,
                Meeting.client_meeting_id == payload.client_meeting_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.owner_user_id != user_id:
            raise _not_found()
        return MeetingSessionOut(
            meeting_id=existing.id,
            status=existing.status,
            received_seqs=await meeting_ingest.received_seqs(session, existing.id),
            chunk_max_bytes=settings.meeting_chunk_max_bytes,
            input_kind=existing.input_kind,
            transcript_received=existing.transcript_sha256 is not None,
        )

    tenant = await _tenant_active_check(session, tenant_id)
    entitlement = await _require_session_upload(session, tenant)
    # A personal Jalase-Negar account is metered by LLM tokens only; the minute ledger is for
    # organizations.  Keeping both meters made the app show hours that could not be used.
    personal = tenant.product == jalase_accounts.PRODUCT
    balance = None if personal else await billing.get_balance(session, tenant_id)
    if balance is not None and balance.seconds < settings.meeting_min_balance_seconds:
        raise ApiError(
            "insufficient_credit",
            f"برای شروع جلسه حداقل {settings.meeting_min_balance_seconds // 60} دقیقه اعتبار "
            "لازم است؛ حساب را شارژ کنید",
        )

    output_type_code: str | None = None
    output_type_input_values: dict[str, str] = {}
    if payload.output_type is not None:
        async with control_session_scope() as control:
            output_type, version = await jalase_output_types.published_version(
                control, payload.output_type
            )
            output_type_input_values = jalase_output_types.validate_input_values(
                version.input_fields, payload.output_type_input_values
            )
        output_type_code = output_type.code

    meeting = Meeting(
        tenant_id=tenant_id,
        owner_user_id=user_id,
        client_meeting_id=payload.client_meeting_id,
        title=(payload.title or "").strip() or None,
        status="receiving",
        started_at=payload.started_at,
        sample_rate=payload.sample_rate,
        channels=payload.channels,
        app_version=payload.app_version,
        input_kind=payload.input_kind,
        output_type_code=output_type_code,
        output_type_input_values=output_type_input_values,
    )
    try:
        async with session.begin_nested():
            session.add(meeting)
            await session.flush()
    except IntegrityError:
        # Two requests raced on the same client_meeting_id: hand back the winner.
        winner = (
            await session.execute(
                select(Meeting).where(
                    Meeting.tenant_id == tenant_id,
                    Meeting.client_meeting_id == payload.client_meeting_id,
                )
            )
        ).scalar_one_or_none()
        if winner is None or winner.owner_user_id != user_id:
            raise _not_found() from None
        return MeetingSessionOut(
            meeting_id=winner.id,
            status=winner.status,
            received_seqs=await meeting_ingest.received_seqs(session, winner.id),
            chunk_max_bytes=settings.meeting_chunk_max_bytes,
            input_kind=winner.input_kind,
            transcript_received=winner.transcript_sha256 is not None,
        )

    await _save_attendees(session, meeting, payload)

    if balance is not None:
        block = min(settings.meeting_reserve_block_seconds, balance.seconds)
        reservation = await billing.reserve(
            session,
            tenant=tenant,
            meeting_id=meeting.id,
            block=0,
            duration_ms=block * 1000,
            price_per_minute_toman=entitlement.price_per_minute_toman,
        )
        meeting.reserved_seconds = reservation.seconds
        meeting.reserved_blocks = 1
    meeting_progress.set_stage(meeting, "receiving", progress_pct=0)
    await meeting_progress.record_event(
        session,
        meeting,
        step_key="receiving",
        kind="pipeline",
        status="receiving",
        detail=meeting_progress.STAGE_LABELS["receiving"],
    )
    response.status_code = status.HTTP_201_CREATED
    return MeetingSessionOut(
        meeting_id=meeting.id,
        status=meeting.status,
        received_seqs=[],
        chunk_max_bytes=settings.meeting_chunk_max_bytes,
        input_kind=meeting.input_kind,
    )


@router.post("/{meeting_id}/resume-upload", response_model=MeetingSessionOut)
async def resume_upload(
    meeting_id: UUID, request: Request, principal: MeetingsKeyDep
) -> MeetingSessionOut:
    assert principal.tenant_id is not None and principal.user_id is not None
    tenant_id = principal.tenant_id
    async with protect_tenant_media(tenant_id), session_scope(tenant_id) as session:
        meeting = await _owned_meeting(session, meeting_id, principal.user_id, tenant_id, lock=True)
        if meeting.input_kind != "text" or meeting.finish_requested_at is not None:
            raise ApiError("meeting_closed", "ارسال این جلسه بسته است؛ وضعیت جلسه را بررسی کنید")
        if meeting.status == "canceled" and meeting.error_code == "ingest_abandoned":
            tenant = await _tenant_active_check(session, tenant_id)
            await _require_session_upload(session, tenant)
            await meeting_ingest.reopen_abandoned(session, meeting, tenant)
            meeting_progress.set_stage(meeting, "receiving", progress_pct=0)
            await audit.record(
                session,
                actor_type="api_key",
                actor_id=principal.id,
                tenant_id=tenant_id,
                action="meeting.upload.resume",
                payload={"meeting_id": str(meeting.id), "received_chunks": meeting.received_chunks},
                ip=client_ip(request),
            )
        if meeting.status != "receiving":
            raise ApiError("meeting_closed", "ارسال این جلسه بسته است؛ وضعیت جلسه را بررسی کنید")
        return MeetingSessionOut(
            meeting_id=meeting.id,
            status=meeting.status,
            received_seqs=await meeting_ingest.received_seqs(session, meeting.id),
            chunk_max_bytes=get_settings().meeting_chunk_max_bytes,
            input_kind=meeting.input_kind,
            transcript_received=meeting.transcript_sha256 is not None,
        )


async def _spool_upload(upload: UploadFile, target: Path, max_bytes: int) -> int:
    size = 0
    with target.open("wb") as handle:
        while block := await upload.read(UPLOAD_READ_BYTES):
            size += len(block)
            if size > max_bytes:
                raise ApiError(
                    "meeting_chunk_too_large",
                    f"تکه از سقف {max_bytes // (1024 * 1024)} مگابایت بزرگ‌تر است؛ "
                    "تکه‌ها را کوتاه‌تر کنید",
                )
            handle.write(block)
    return size


@router.put("/{meeting_id}/chunks/{seq}", response_model=MeetingChunkOut)
async def put_chunk(
    meeting_id: UUID,
    seq: Annotated[int, PathParam(ge=0, le=100000)],
    principal: MeetingsKeyDep,
    audio: Annotated[UploadFile, File()],
    t_start_ms: Annotated[int, Form(ge=0)],
    t_end_ms: Annotated[int, Form(ge=0)],
    sha256: Annotated[str, Form(min_length=64, max_length=64, pattern="^[0-9a-fA-F]{64}$")],
    device_text: Annotated[str | None, Form(max_length=200_000)] = None,
) -> MeetingChunkOut:
    """Idempotent on (meeting, seq): the same hash replays, a different hash is a conflict."""
    assert principal.tenant_id is not None and principal.user_id is not None
    settings = get_settings()
    parsed_text: list[dict[str, Any]] | None = None
    if device_text:
        try:
            decoded = json.loads(device_text)
        except json.JSONDecodeError:
            raise ApiError("invalid_request", "device_text باید JSON معتبر باشد") from None
        if not isinstance(decoded, list):
            raise ApiError("invalid_request", "device_text باید فهرست باشد")
        parsed_text = cast("list[dict[str, Any]]", decoded)

    with tempfile.TemporaryDirectory(prefix="meeting-chunk-") as tmp:
        path = Path(tmp) / f"{seq}.wav"
        size = await _spool_upload(audio, path, settings.meeting_chunk_max_bytes)
        if size == 0:
            raise ApiError(
                "meeting_chunk_invalid_audio", "فایل صدا خالی است؛ تکه را دوباره بفرستید"
            )
        accepted: meeting_ingest.ChunkAccepted | None = None
        async with session_scope(principal.tenant_id) as session:
            meeting = await _owned_meeting(
                session, meeting_id, principal.user_id, principal.tenant_id, lock=True
            )
            text_mode = meeting.input_kind == "text"
            accepted = await meeting_ingest.accept_chunk(
                session,
                meeting,
                seq,
                meeting_ingest.ChunkUpload(
                    path=path,
                    declared_sha256=sha256,
                    t_start_ms=t_start_ms,
                    t_end_ms=t_end_ms,
                    device_text=parsed_text,
                ),
            )

    assert accepted is not None
    # Queue after the commit so a worker never sees a chunk that is not yet visible. A failed
    # enqueue is harmless: the chunk stays `received` and the reconciler picks it up.
    # Text meetings keep the audio for playback only; nothing is transcribed on the server.
    if (
        not text_mode
        and accepted.status == "received"
        and await meeting_ingest.enqueue_chunk(principal.tenant_id, meeting_id, accepted.chunk_id)
    ):
        async with session_scope(principal.tenant_id) as session:
            await meeting_ingest.mark_queued(session, accepted.chunk_id)
    return MeetingChunkOut(seq=accepted.seq, status=accepted.status)


@router.put("/{meeting_id}/transcript", response_model=MeetingTranscriptOut)
async def put_transcript(
    meeting_id: UUID, payload: MeetingTranscriptIn, request: Request, principal: MeetingsKeyDep
) -> MeetingTranscriptOut:
    """Upload the on-device transcript of a text meeting; idempotent on its content hash.

    On a completed meeting a changed text is an edit made in the app: it replaces the stored
    text and queues a new minutes version, without billing the meeting again.
    """
    assert principal.tenant_id is not None and principal.user_id is not None
    rebuild_version: int | None = None
    async with session_scope(principal.tenant_id) as session:
        meeting = await _owned_meeting(
            session, meeting_id, principal.user_id, principal.tenant_id, lock=True
        )
        was_complete = meeting.status == "complete"
        accepted = await meeting_ingest.accept_transcript(session, meeting, payload)
        if was_complete and not accepted.replay:
            # Rebuilding minutes from edited text is new AI work.  It used to enqueue the
            # rebuild without checking the plan, so an exhausted account could keep
            # generating transcripts for free.
            try:
                await token_quota.require_ai_work(session, principal.tenant_id)
            except ApiError as exc:
                if exc.code == "token_quota_exceeded":
                    raise ApiError(
                        "token_quota_exceeded",
                        "ساعت پردازش این حساب تمام شده است؛ برای ساخت دوبارهٔ صورت‌جلسه، "
                        "پلن را تمدید کنید یا ساعت اضافه بخرید.",
                    ) from exc
                if exc.code == "subscription_inactive":
                    raise ApiError(
                        "subscription_inactive",
                        "پلن این حساب فعال نیست؛ برای ساخت دوبارهٔ صورت‌جلسه آن را تمدید کنید.",
                    ) from exc
                raise
            rebuild_version = await _begin_minutes_rebuild(session, meeting, step="transcript-edit")
            await audit.record(
                session,
                actor_type="api_key",
                actor_id=principal.id,
                tenant_id=principal.tenant_id,
                action="meeting.transcript_edit",
                payload={"meeting_id": str(meeting.id), "segments": accepted.segments},
                ip=client_ip(request),
            )
    if rebuild_version is not None:
        await _enqueue_minutes(principal.tenant_id, meeting_id, rebuild_version)
    return MeetingTranscriptOut(
        segments=accepted.segments, sha256=accepted.sha256, replay=accepted.replay
    )


@router.get("/{meeting_id}/status", response_model=MeetingStatusOut)
async def meeting_status(meeting_id: UUID, principal: MeetingActorDep) -> MeetingStatusOut:
    assert principal.tenant_id is not None
    async with session_scope(principal.tenant_id) as session:
        meeting = (
            await session.execute(
                apply_meeting_scope(select(Meeting).where(Meeting.id == meeting_id), principal)
            )
        ).scalar_one_or_none()
        if meeting is None:
            raise _not_found()
        return MeetingStatusOut(
            status=meeting.status,
            received_seqs=await meeting_ingest.received_seqs(session, meeting.id),
            processed_seqs=await meeting_ingest.processed_seqs(session, meeting.id),
            progress_pct=meeting.progress_pct,
            progress_detail=meeting.progress_detail,
            error_code=meeting.error_code,
        )


def _org_diarization_prefix(meeting_id: UUID) -> str:
    return f"/v1/meetings/{meeting_id}/diarize"


@router.post("/{meeting_id}/diarize/audio", status_code=status.HTTP_202_ACCEPTED)
async def diarize_org_meeting_audio(
    meeting_id: UUID,
    principal: MeetingsKeyDep,
    file: Annotated[UploadFile, File(description="Whole-meeting WAV recorded on the device.")],
    num_speakers: Annotated[int | None, Form(ge=1, le=10)] = None,
) -> dict[str, object]:
    """Diarize an organization meeting's WAV before its chunks finish uploading."""
    assert principal.tenant_id is not None
    async with session_scope(principal.tenant_id) as session:
        await _visible_meeting(session, meeting_id, principal)
    runtime = await diarization_proxy.resolve_runtime()
    async with diarization_proxy.spooled_upload(file, prefix=f"diarize-{meeting_id}-") as path:
        return await diarization_proxy.post_audio(
            meeting_id=meeting_id,
            path=path,
            filename=diarization_upload_name(meeting_id),
            num_speakers=num_speakers,
            status_prefix=_org_diarization_prefix(meeting_id),
            runtime=runtime,
        )


@router.get("/{meeting_id}/diarize/{task_id}")
async def diarize_org_meeting_task(
    meeting_id: UUID,
    task_id: str,
    principal: MeetingsKeyDep,
) -> dict[str, object]:
    """Poll an organization meeting's diarization task."""
    assert principal.tenant_id is not None
    async with session_scope(principal.tenant_id) as session:
        await _visible_meeting(session, meeting_id, principal)
    runtime = await diarization_proxy.resolve_runtime()
    return await diarization_proxy.task_payload(
        meeting_id=meeting_id,
        task_id=task_id,
        status_prefix=_org_diarization_prefix(meeting_id),
        runtime=runtime,
    )


@router.post(
    "/{meeting_id}/finish",
    response_model=MeetingFinishOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def finish_meeting(
    meeting_id: UUID, payload: MeetingFinishIn, principal: MeetingsKeyDep
) -> MeetingFinishOut:
    """Close the recording. Missing chunks keep the meeting open and are listed to the app."""
    assert principal.tenant_id is not None and principal.user_id is not None
    async with session_scope(principal.tenant_id) as session:
        meeting = await _owned_meeting(
            session, meeting_id, principal.user_id, principal.tenant_id, lock=True
        )
        if meeting.status in ("processing", "complete"):
            return MeetingFinishOut(meeting_id=meeting.id, status=meeting.status)
        if meeting.status != "receiving":
            raise ApiError("meeting_closed", "این جلسه بسته شده است؛ جلسه‌ی جدید شروع کنید")
        text_mode = meeting.input_kind == "text"
        output_type_code = meeting.output_type_code
        output_type_input_values = meeting.output_type_input_values
        have = set(await meeting_ingest.received_seqs(session, meeting.id))
        # A text meeting may carry audio for playback; when it does, every chunk must be in.
        missing = [seq for seq in range(payload.total_chunks) if seq not in have]
        if missing:
            raise ApiError(
                "meeting_incomplete_chunks",
                "بعضی تکه‌ها هنوز نرسیده‌اند؛ آن‌ها را دوباره بفرستید و پایان جلسه را تکرار کنید",
                extra={"missing_seqs": missing[:1000]},
            )
        now = datetime.now(UTC)
        if text_mode:
            await meeting_ingest.prepare_text_finish(session, meeting, payload.duration_ms)
        meeting.status = "processing"
        meeting.ended_at = payload.ended_at
        meeting.finish_requested_at = now
        meeting.total_chunks = payload.total_chunks
        if not text_mode:
            meeting.duration_ms = payload.duration_ms
        meeting.updated_at = now
        if text_mode:
            meeting_progress.set_stage(meeting, "minutes", progress_pct=5)
        else:
            meeting.progress_pct = meeting_progress.compute_progress(
                total_chunks=meeting.total_chunks,
                received_chunks=meeting.received_chunks,
                processed_chunks=meeting.processed_chunks,
            )
            meeting_progress.set_stage(meeting, "processing")
        await meeting_progress.record_event(
            session,
            meeting,
            step_key="finished",
            kind="pipeline",
            status="processing",
            detail=meeting_progress.STAGE_LABELS["minutes" if text_mode else "processing"],
        )
        result = MeetingFinishOut(meeting_id=meeting.id, status=meeting.status)
    if text_mode:
        # After the commit, so the worker always finds the processing meeting.
        if output_type_code in (None, "minutes"):
            await _enqueue_minutes(principal.tenant_id, meeting_id, 1)
        else:
            await _enqueue_selected_document(
                principal.tenant_id, meeting_id, output_type_code, output_type_input_values
            )
        if payload.total_chunks > 0:
            await _enqueue_audio(principal.tenant_id, meeting_id)
    return result


@router.post("/{meeting_id}/cancel", response_model=MeetingFinishOut)
async def cancel_meeting(
    meeting_id: UUID, request: Request, principal: MeetingsKeyDep
) -> MeetingFinishOut:
    assert principal.tenant_id is not None and principal.user_id is not None
    async with session_scope(principal.tenant_id) as session:
        meeting = await _owned_meeting(
            session, meeting_id, principal.user_id, principal.tenant_id, lock=True
        )
        if meeting.status == "canceled" and meeting.error_code != "ingest_abandoned":
            return MeetingFinishOut(meeting_id=meeting.id, status=meeting.status)
        if meeting.status == "complete":
            raise ApiError("meeting_closed", "جلسه‌ی کامل‌شده را نمی‌توان لغو کرد؛ آن را حذف کنید")
        await meeting_ingest.release_meeting(session, meeting)
        meeting.status = "canceled"
        meeting.error_code = None
        meeting.updated_at = datetime.now(UTC)
        meeting_progress.set_stage(meeting, "canceled")
        await meeting_progress.record_event(
            session,
            meeting,
            step_key="canceled",
            kind="pipeline",
            status="canceled",
            detail=meeting_progress.STAGE_LABELS["canceled"],
        )
        await audit.record(
            session,
            actor_type="api_key",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="meeting.cancel",
            payload={"meeting_id": str(meeting.id)},
            ip=client_ip(request),
        )
        return MeetingFinishOut(meeting_id=meeting.id, status=meeting.status)


# --------------------------------------------------------------------------- panel


def _page_count(total: int, page_size: int) -> int:
    return max(1, math.ceil(total / page_size))


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _list_item(meeting: Meeting, owner_name: str | None, audio_available: bool) -> dict[str, Any]:
    return {
        "id": meeting.id,
        "owner_user_id": meeting.owner_user_id,
        "owner_name": owner_name,
        "title": meeting.title,
        "status": meeting.status,
        "started_at": meeting.started_at,
        "ended_at": meeting.ended_at,
        "duration_ms": meeting.duration_ms,
        "speaker_count": meeting.speaker_count,
        "progress_pct": meeting.progress_pct,
        "progress_detail": meeting.progress_detail,
        "error_code": meeting.error_code,
        "audio_available": audio_available,
        "input_kind": meeting.input_kind,
    }


@router.get("", response_model=MeetingPage)
async def list_meetings(
    session: TenantSession,
    principal: UserDep,
    q: Annotated[str | None, Query(max_length=200)] = None,
    meeting_status: Annotated[str | None, Query(alias="status", max_length=40)] = None,
    owner_id: UUID | None = None,
    date_from: Annotated[datetime | None, Query(alias="from")] = None,
    date_to: Annotated[datetime | None, Query(alias="to")] = None,
    output_type: Annotated[str | None, Query(max_length=40, pattern=r"^[a-z0-9_]+$")] = None,
    page: Annotated[int, Query(ge=1, le=100000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> MeetingPage:
    stmt = apply_meeting_scope(select(Meeting), principal)
    if output_type:
        # Only meetings that have a finished document of this Jalase-Negar category.
        stmt = stmt.where(
            Meeting.id.in_(
                select(MeetingDocument.meeting_id).where(
                    MeetingDocument.output_type_code == output_type,
                    MeetingDocument.status == "done",
                )
            )
        )
    if owner_id is not None:
        if not sees_all(principal) and owner_id != principal.id:
            raise ApiError("forbidden", "فقط مدیر سازمان می‌تواند جلسه‌های دیگران را فیلتر کند")
        stmt = stmt.where(Meeting.owner_user_id == owner_id)
    if q and q.strip():
        stmt = stmt.where(Meeting.title.ilike(f"%{_escape_like(q.strip())}%", escape="\\"))
    if meeting_status:
        stmt = stmt.where(Meeting.status == meeting_status)
    if date_from is not None:
        stmt = stmt.where(Meeting.started_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(Meeting.started_at <= date_to)
    total = int(
        (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    )
    rows = (
        await session.execute(
            stmt.add_columns(User.display_name, User.email, AudioObject.deleted_at)
            .outerjoin(User, User.id == Meeting.owner_user_id)
            .outerjoin(AudioObject, AudioObject.id == Meeting.audio_id)
            .order_by(Meeting.started_at.desc(), Meeting.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    items = [
        MeetingListItem(
            **_list_item(
                row[0],
                row[1] or row[2],
                row[0].audio_id is not None and row[3] is None,
            )
        )
        for row in rows
    ]
    return MeetingPage(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=_page_count(total, page_size),
    )


async def _visible_meeting(
    session: AsyncSession, meeting_id: UUID, principal: Any, *, lock: bool = False
) -> Meeting:
    stmt = apply_meeting_scope(select(Meeting).where(Meeting.id == meeting_id), principal)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    meeting = (await session.execute(stmt)).scalar_one_or_none()
    if meeting is None:
        raise _not_found()
    return meeting


async def _audio_available(session: AsyncSession, meeting: Meeting) -> bool:
    if meeting.audio_id is None:
        return False
    audio = await session.get(AudioObject, meeting.audio_id)
    return audio is not None and audio.deleted_at is None


def _minutes_out(row: MeetingMinutes) -> MeetingMinutesOut:
    structured = row.structured if isinstance(row.structured, dict) else {}
    decisions = structured.get("decisions")
    actions = structured.get("action_items")
    return MeetingMinutesOut(
        summary=str(structured.get("summary") or ""),
        decisions=[str(item) for item in decisions] if isinstance(decisions, list) else [],
        action_items=(
            [item for item in actions if isinstance(item, dict)]
            if isinstance(actions, list)
            else []
        ),
        version=row.version,
        content_md=row.content_md,
        structured=row.structured,
        model=row.model,
        provider=row.provider,
        is_selected=row.is_selected,
        created_at=row.created_at,
    )


async def _selected_minutes(session: AsyncSession, meeting_id: UUID) -> MeetingMinutes | None:
    return (
        await session.execute(
            select(MeetingMinutes)
            .where(MeetingMinutes.meeting_id == meeting_id)
            .order_by(MeetingMinutes.is_selected.desc(), MeetingMinutes.version.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


def _minutes_markdown(minutes: MeetingMinutesOut) -> str:
    if minutes.content_md.strip():
        return minutes.content_md
    parts = [minutes.summary]
    if minutes.decisions:
        parts.append("## تصمیم‌ها\n\n" + "\n".join(f"- {item}" for item in minutes.decisions))
    if minutes.action_items:
        actions = []
        for item in minutes.action_items:
            text = str(item.get("text") or "")
            if item.get("assignee"):
                text += f" (مسئول: {item['assignee']})"
            if item.get("due"):
                text += f" - مهلت: {item['due']}"
            actions.append(f"- {text}")
        parts.append("## اقدام‌ها\n\n" + "\n".join(actions))
    return "\n\n".join(part for part in parts if part.strip())


@router.get("/app-download")
async def latest_app_download(response: Response, session: ControlSession) -> dict[str, str]:
    latest = (
        await session.execute(
            select(JalaseNegarRelease.id, JalaseNegarRelease.artifact_key)
            .where(JalaseNegarRelease.status == "published")
            .order_by(JalaseNegarRelease.version_code.desc())
            .limit(1)
        )
    ).one_or_none()
    if latest is None:
        raise ApiError(
            "jalase_negar_release_not_found",
            "هنوز نسخه‌ای از جلسه‌نگار منتشر نشده است؛ بعداً دوباره بررسی کنید",
        )
    try:
        available = await get_storage().exists(latest.artifact_key)
    except Exception:  # noqa: BLE001 - storage outages use the same retryable API error
        logger.warning("jalase_negar_download_lookup_failed release_id=%s", latest.id)
        available = False
    if not available:
        raise ApiError(
            "release_file_unavailable",
            "فایل جلسه‌نگار در دسترس نیست؛ چند دقیقه دیگر دوباره تلاش کنید",
        )
    response.headers["Cache-Control"] = "no-store"
    return {"download_path": f"/v1/jalase-negar/android/releases/{latest.id}/download"}


@router.get("/{meeting_id}", response_model=MeetingDetail)
async def get_meeting(
    meeting_id: UUID, session: TenantSession, principal: UserDep
) -> MeetingDetail:
    meeting = await _visible_meeting(session, meeting_id, principal)
    owner = await session.get(User, meeting.owner_user_id)
    segments = (
        (
            await session.execute(
                select(MeetingSegment)
                .where(MeetingSegment.meeting_id == meeting.id)
                .order_by(MeetingSegment.t_start_ms, MeetingSegment.id)
            )
        )
        .scalars()
        .all()
    )
    speakers = (
        (
            await session.execute(
                select(MeetingSpeaker)
                .where(MeetingSpeaker.meeting_id == meeting.id)
                .order_by(MeetingSpeaker.speaker_idx)
            )
        )
        .scalars()
        .all()
    )
    linked = {s.profile_id for s in speakers if s.profile_id}
    profile_clients: dict[UUID, UUID] = {}
    if linked:
        profile_clients = dict(
            (
                await session.execute(
                    select(SpeakerProfile.id, SpeakerProfile.client_id).where(
                        SpeakerProfile.id.in_(linked)
                    )
                )
            )
            .tuples()
            .all()
        )
    attendees = (
        (
            await session.execute(
                select(MeetingAttendee)
                .where(MeetingAttendee.meeting_id == meeting.id)
                .order_by(MeetingAttendee.name)
            )
        )
        .scalars()
        .all()
    )
    selected = await _selected_minutes(session, meeting.id)
    events = (
        (
            await session.execute(
                select(MeetingEvent)
                .where(MeetingEvent.meeting_id == meeting.id)
                .order_by(MeetingEvent.created_at, MeetingEvent.id)
            )
        )
        .scalars()
        .all()
    )
    return MeetingDetail(
        **_list_item(
            meeting,
            (owner.display_name or owner.email) if owner is not None else None,
            await _audio_available(session, meeting),
        ),
        segments=[
            MeetingSegmentOut(
                id=s.id,
                t_start_ms=s.t_start_ms,
                t_end_ms=s.t_end_ms,
                speaker_idx=s.speaker_idx,
                text=s.text,
                overlap=s.overlap,
                speaker_confidence=s.speaker_confidence,
            )
            for s in segments
        ],
        speakers=[
            MeetingSpeakerOut(
                speaker_idx=s.speaker_idx,
                label=s.label,
                user_id=s.user_id,
                total_ms=s.total_ms,
                profile_client_id=profile_clients.get(s.profile_id) if s.profile_id else None,
            )
            for s in speakers
        ],
        attendees=[
            MeetingAttendeeOut(profile_client_id=a.profile_client_id, name=a.name)
            for a in attendees
        ],
        minutes=_minutes_out(selected) if selected is not None else None,
        processing_events=[
            MeetingEventOut(
                id=e.id,
                step_key=e.step_key,
                kind=e.kind,
                status=e.status,
                detail=e.detail,
                created_at=e.created_at,
            )
            for e in events
        ],
    )


@router.get("/{meeting_id}/minutes/pdf", response_class=Response)
async def download_meeting_minutes(
    meeting_id: UUID, session: TenantSession, principal: UserDep
) -> Response:
    meeting = await _visible_meeting(session, meeting_id, principal)
    selected = await _selected_minutes(session, meeting.id)
    markdown = _minutes_markdown(_minutes_out(selected)) if selected is not None else ""
    if not markdown.strip():
        raise ApiError(
            "document_not_ready",
            "صورت‌جلسه هنوز آماده نیست؛ وضعیت پردازش جلسه را بررسی کنید.",
        )
    owner = await session.get(User, meeting.owner_user_id)
    metadata = [("زمان جلسه", to_jalali(meeting.started_at).translate(document_pdf.DIGITS))]
    if owner:
        metadata.append(("برگزارکننده", owner.display_name or owner.email))
    if meeting.duration_ms is not None:
        minutes, seconds = divmod(round(meeting.duration_ms / 1000), 60)
        metadata.append(("مدت", f"{minutes}:{seconds:02d}".translate(document_pdf.DIGITS)))
    assert selected is not None
    metadata.append(("نسخه صورت‌جلسه", document_pdf.number(selected.version)))
    return await document_pdf.download(
        document_pdf.Document(
            title=meeting.title or "جلسه بدون عنوان",
            kind="صورت‌جلسه",
            metadata=metadata,
            markdown=markdown,
        ),
        "meeting-minutes",
        meeting.id,
    )


def _parse_range(header: str | None, length: int) -> tuple[int, int] | None:
    if not header:
        return None
    match = _RANGE.match(header.strip())
    if match is None or (not match.group(1) and not match.group(2)):
        return None
    if match.group(1):
        first = int(match.group(1))
        last = int(match.group(2)) if match.group(2) else length - 1
    else:
        suffix = int(match.group(2))
        first, last = max(length - suffix, 0), length - 1
    last = min(last, length - 1)
    if first > last or first >= length:
        raise ApiError("invalid_request", "Range خارج از اندازه‌ی فایل است")
    return first, last


@router.get("/{meeting_id}/audio/content")
async def get_meeting_audio(
    meeting_id: UUID, request: Request, session: TenantSession, principal: UserDep
) -> Response:
    """Whole-meeting WAV once it is assembled, with `Range` support for seeking."""
    meeting = await _visible_meeting(session, meeting_id, principal)
    audio = await session.get(AudioObject, meeting.audio_id) if meeting.audio_id else None
    if audio is None or audio.deleted_at is not None:
        raise ApiError(
            "not_found",
            "صدای کامل جلسه هنوز آماده نیست یا طبق سیاست نگهداری حذف شده است",
        )
    window = _parse_range(request.headers.get("range"), int(audio.bytes))
    if window is None or window[0] == 0:
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="meeting.audio.download",
            payload={"meeting_id": str(meeting.id)},
            ip=client_ip(request),
        )
    storage = get_storage()
    length = int(audio.bytes)

    headers = {"Accept-Ranges": "bytes"}
    if window is None:
        headers["Content-Length"] = str(length)
        return StreamingResponse(
            stream_audio(storage, audio), media_type="audio/wav", headers=headers
        )
    first, last = window
    headers["Content-Range"] = f"bytes {first}-{last}/{length}"
    headers["Content-Length"] = str(last - first + 1)
    return StreamingResponse(
        stream_audio(storage, audio, byte_range=window),
        status_code=status.HTTP_206_PARTIAL_CONTENT,
        media_type="audio/wav",
        headers=headers,
    )


@router.patch("/{meeting_id}", response_model=MeetingDetail)
async def update_meeting(
    meeting_id: UUID,
    payload: MeetingPatch,
    request: Request,
    session: TenantSession,
    principal: OperatorDep,
) -> MeetingDetail:
    assert principal.tenant_id is not None
    meeting = await _visible_meeting(session, meeting_id, principal, lock=True)
    changed: list[str] = []
    if "title" in payload.model_fields_set:
        meeting.title = (payload.title or "").strip() or None
        changed.append("title")
    if payload.speakers:
        wanted = {item.speaker_idx: item for item in payload.speakers}
        rows = (
            (
                await session.execute(
                    select(MeetingSpeaker).where(
                        MeetingSpeaker.meeting_id == meeting.id,
                        MeetingSpeaker.speaker_idx.in_(list(wanted)),
                    )
                )
            )
            .scalars()
            .all()
        )
        if len(rows) != len(wanted):
            raise ApiError(
                "invalid_request", "گوینده‌ی انتخاب‌شده در این جلسه نیست؛ جزئیات را تازه کنید"
            )
        linked = {item.user_id for item in wanted.values() if item.user_id is not None}
        if linked:
            found = set(
                (
                    await session.execute(
                        select(User.id).where(
                            User.id.in_(linked), User.tenant_id == principal.tenant_id
                        )
                    )
                ).scalars()
            )
            if found != linked:
                raise ApiError("invalid_request", "کاربر انتخاب‌شده در این سازمان نیست")
        for row in rows:
            item = wanted[row.speaker_idx]
            row.label = item.label.strip()
            row.user_id = item.user_id
        changed.append("speakers")
    if changed:
        meeting.updated_at = datetime.now(UTC)
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="meeting.update",
            payload={"meeting_id": str(meeting.id), "fields": changed},
            ip=client_ip(request),
        )
    return await get_meeting(meeting_id, session, principal)


@router.delete("/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meeting(
    meeting_id: UUID, request: Request, session: TenantSession, principal: OperatorDep
) -> None:
    """Owner or org_admin. Held credit is returned and every stored chunk is removed."""
    assert principal.tenant_id is not None
    meeting = await _visible_meeting(session, meeting_id, principal, lock=True)
    await meeting_ingest.release_meeting(session, meeting)
    audio_ids = set(
        (
            await session.execute(
                select(MeetingChunk.audio_id).where(
                    MeetingChunk.meeting_id == meeting.id, MeetingChunk.audio_id.is_not(None)
                )
            )
        ).scalars()
    )
    if meeting.audio_id is not None:
        audio_ids.add(meeting.audio_id)
    if audio_ids:
        for audio in (
            (
                await session.execute(
                    select(AudioObject).where(
                        AudioObject.tenant_id == principal.tenant_id,
                        AudioObject.id.in_(audio_ids),
                        ~has_audio_reference(principal.tenant_id, other_than_meeting=meeting.id),
                    )
                )
            )
            .scalars()
            .all()
        ):
            await retire_audio(session, audio)
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="meeting.delete",
        payload={"meeting_id": str(meeting.id), "owner_user_id": str(meeting.owner_user_id)},
        ip=client_ip(request),
    )
    await session.execute(delete(Meeting).where(Meeting.id == meeting.id))


async def _begin_minutes_rebuild(session: AsyncSession, meeting: Meeting, *, step: str) -> int:
    """Put a completed meeting back to `processing` for a new minutes version; returns it."""
    version = int(
        (
            await session.execute(
                select(func.coalesce(func.max(MeetingMinutes.version), 0)).where(
                    MeetingMinutes.meeting_id == meeting.id
                )
            )
        ).scalar_one()
    )
    meeting.status = "processing"
    meeting.error_code = None
    meeting.updated_at = datetime.now(UTC)
    meeting_progress.set_stage(meeting, "minutes", progress_pct=80)
    await meeting_progress.record_event(
        session,
        meeting,
        step_key=f"{step}:{version + 1}",
        kind="minutes",
        status="queued",
        detail=meeting_progress.STAGE_LABELS["minutes"],
    )
    return version + 1


@router.post("/{meeting_id}/reanalyze", status_code=status.HTTP_202_ACCEPTED)
async def reanalyze_meeting(
    meeting_id: UUID, request: Request, principal: OperatorDep
) -> dict[str, str]:
    """Build a new minutes version from the existing transcript; never re-billed."""
    assert principal.tenant_id is not None
    async with session_scope(principal.tenant_id) as session:
        await token_quota.require_ai_work(session, principal.tenant_id)
        meeting = await _visible_meeting(session, meeting_id, principal, lock=True)
        if meeting.status != "complete":
            raise ApiError(
                "meeting_closed",
                "بازتحلیل فقط برای جلسه‌ی کامل‌شده ممکن است؛ منتظر پایان پردازش بمانید",
            )
        version = await _begin_minutes_rebuild(session, meeting, step="reanalyze")
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="meeting.reanalyze",
            payload={"meeting_id": str(meeting.id)},
            ip=client_ip(request),
        )
    await _enqueue_minutes(principal.tenant_id, meeting_id, version)
    return {"status": "processing"}


async def _enqueue_minutes(tenant_id: UUID, meeting_id: UUID, version: int) -> None:
    try:
        await get_queue().enqueue(
            QUEUE_MEETING,
            JOB_MEETING_MINUTES,
            {"tenant_id": str(tenant_id), "meeting_id": str(meeting_id), "version": version},
            job_id=f"meeting-minutes:{meeting_id}:{version}:{uuid4().hex[:8]}",
        )
    except Exception:
        logger.warning(
            "meeting minutes enqueue failed",
            extra={"extra_fields": {"meeting_id": str(meeting_id)}},
            exc_info=True,
        )


async def _enqueue_selected_document(
    tenant_id: UUID, meeting_id: UUID, code: str, input_values: dict[str, str]
) -> None:
    """A text meeting whose chosen category is not the builtin minutes: generate it through
    the generic output-types engine instead of the dedicated minutes pipeline."""
    try:
        async with control_session_scope() as control:
            output_type, version = await jalase_output_types.published_version(control, code)
        async with session_scope(tenant_id) as session:
            document, should_enqueue = await meeting_documents.create_and_enqueue(
                session,
                tenant_id=tenant_id,
                meeting_id=meeting_id,
                code=output_type.code,
                version_number=version.version,
                input_values=input_values,
            )
        if should_enqueue:
            await meeting_documents.enqueue_document(tenant_id, document.id)
    except Exception:
        logger.warning(
            "meeting document auto-enqueue failed",
            extra={"extra_fields": {"meeting_id": str(meeting_id), "output_type": code}},
            exc_info=True,
        )


async def _enqueue_audio(tenant_id: UUID, meeting_id: UUID) -> None:
    """Queue the joining of a text meeting's audio chunks; the worker reconciler retries."""
    try:
        await get_queue().enqueue(
            QUEUE_MEETING,
            JOB_MEETING_AUDIO,
            {"tenant_id": str(tenant_id), "meeting_id": str(meeting_id)},
            job_id=f"meeting-audio:{meeting_id}",
        )
    except Exception:
        logger.warning(
            "meeting audio enqueue failed; the reconciler will retry",
            extra={"extra_fields": {"meeting_id": str(meeting_id)}},
            exc_info=True,
        )


@router.post("/{meeting_id}/retry", status_code=status.HTTP_202_ACCEPTED)
async def retry_meeting(
    meeting_id: UUID, request: Request, principal: OperatorDep
) -> dict[str, str]:
    """Re-run whatever failed: chunks that could not be transcribed, or the minutes."""
    assert principal.tenant_id is not None
    failed_ids: list[UUID] = []
    async with session_scope(principal.tenant_id) as session:
        meeting = await _visible_meeting(session, meeting_id, principal, lock=True)
        if meeting.status not in ("failed_retryable", "failed_terminal", "processing"):
            raise ApiError(
                "meeting_closed", "فقط جلسه‌ی ناموفق یا در حال پردازش را می‌توان دوباره امتحان کرد"
            )
        failed_ids = list(
            (
                await session.execute(
                    select(MeetingChunk.id).where(
                        MeetingChunk.meeting_id == meeting.id, MeetingChunk.status == "failed"
                    )
                )
            ).scalars()
        )
        if failed_ids:
            await session.execute(
                update(MeetingChunk)
                .where(MeetingChunk.id.in_(failed_ids))
                .values(status="received", attempts=0, error_code=None, updated_at=func.now())
            )
        meeting.status = "processing"
        meeting.error_code = None
        meeting.updated_at = datetime.now(UTC)
        meeting_progress.set_stage(meeting, "processing")
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="meeting.retry",
            payload={"meeting_id": str(meeting.id), "chunks": len(failed_ids)},
            ip=client_ip(request),
        )
    queue = get_queue()
    for chunk_id in failed_ids:
        try:
            await queue.enqueue(
                QUEUE_MEETING,
                JOB_MEETING_CHUNK,
                {
                    "tenant_id": str(principal.tenant_id),
                    "meeting_id": str(meeting_id),
                    "chunk_id": str(chunk_id),
                },
                job_id=f"{meeting_ingest.chunk_job_id(chunk_id)}:retry:{uuid4().hex[:8]}",
            )
        except Exception:
            logger.warning(
                "meeting retry enqueue failed",
                extra={"extra_fields": {"meeting_id": str(meeting_id)}},
                exc_info=True,
            )
    if not failed_ids:
        await _enqueue_minutes(principal.tenant_id, meeting_id, 0)
    return {"status": "processing"}


@router.get("/{meeting_id}/minutes")
async def list_minutes(
    meeting_id: UUID, session: TenantSession, principal: UserDep
) -> dict[str, list[MeetingMinutesOut]]:
    meeting = await _visible_meeting(session, meeting_id, principal)
    rows = (
        (
            await session.execute(
                select(MeetingMinutes)
                .where(MeetingMinutes.meeting_id == meeting.id)
                .order_by(MeetingMinutes.version.desc())
            )
        )
        .scalars()
        .all()
    )
    return {"items": [_minutes_out(row) for row in rows]}


@router.patch("/{meeting_id}/minutes/{version}", response_model=MeetingMinutesOut)
async def edit_minutes(
    meeting_id: UUID,
    version: int,
    payload: DocumentEdit,
    request: Request,
    session: TenantSession,
    principal: OperatorDep,
) -> MeetingMinutesOut:
    meeting = await _visible_meeting(session, meeting_id, principal, lock=True)
    chosen = await _selected_minutes(session, meeting.id)
    if meeting.status != "complete" or chosen is None:
        raise ApiError("document_not_ready", "منتظر پایان پردازش جلسه بمانید و دوباره تلاش کنید.")
    if chosen.version != version or chosen.content_md != payload.expected_content:
        raise ApiError(
            "document_edit_conflict",
            "صورت‌جلسه تغییر کرده است؛ متن خود را کپی کنید و صفحه را تازه کنید.",
        )
    chosen.content_md = payload.content
    chosen.structured = {"summary": payload.content, "decisions": [], "action_items": []}
    meeting.updated_at = datetime.now(UTC)
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="meeting.minutes.edit",
        payload={"meeting_id": str(meeting.id), "version": version},
        ip=client_ip(request),
    )
    return _minutes_out(chosen)


@router.post("/{meeting_id}/minutes/{version}/select", response_model=MeetingMinutesOut)
async def select_minutes(
    meeting_id: UUID,
    version: int,
    request: Request,
    session: TenantSession,
    principal: OperatorDep,
) -> MeetingMinutesOut:
    meeting = await _visible_meeting(session, meeting_id, principal, lock=True)
    chosen = (
        await session.execute(
            select(MeetingMinutes).where(
                MeetingMinutes.meeting_id == meeting.id, MeetingMinutes.version == version
            )
        )
    ).scalar_one_or_none()
    if chosen is None:
        raise ApiError("not_found", "نسخه‌ی صورت‌جلسه پیدا نشد؛ فهرست نسخه‌ها را تازه کنید")
    await session.execute(
        update(MeetingMinutes)
        .where(MeetingMinutes.meeting_id == meeting.id)
        .values(is_selected=(MeetingMinutes.version == version))
    )
    chosen.is_selected = True
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="meeting.minutes.select",
        payload={"meeting_id": str(meeting.id), "version": version},
        ip=client_ip(request),
    )
    return _minutes_out(chosen)
