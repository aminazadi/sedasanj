from __future__ import annotations

import asyncio
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, File, Form, Header, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.config import get_settings
from app.db import control_session_scope
from app.deps import ApiKeySession, IngestKeyDep
from app.errors import ApiError
from app.models import ApiKey, Call, Tenant
from app.schemas import (
    ExtensionSyncIn,
    ExtensionSyncOut,
    IngestAccepted,
    IngestConfigValidation,
    MissedCallIngest,
)
from app.security import verify_password
from app.services import billing, call_parties, extensions, ratelimit
from app.services.archives import prepare_agent_audio
from app.services.ingest import accept_upload

router = APIRouter(prefix="/v1/ingest", tags=["ingest"])


@router.post("/extensions/sync", response_model=ExtensionSyncOut)
async def sync_extensions(
    principal: IngestKeyDep, session: ApiKeySession, payload: ExtensionSyncIn
) -> ExtensionSyncOut:
    """Replace the tenant's PBX extension list with the one sent by the FreePBX module."""
    assert principal.tenant_id is not None
    await ratelimit.enforce(f"extensions-sync:{principal.id}", 30)
    outcome = await extensions.sync(
        session,
        principal.tenant_id,
        ((item.extension, item.name) for item in payload.extensions),
        payload.host_uuid,
    )
    return ExtensionSyncOut(
        created=outcome.created,
        updated=outcome.updated,
        deactivated=outcome.deactivated,
        total=len(payload.extensions),
    )


@router.post("/missed-calls", status_code=status.HTTP_201_CREATED)
async def ingest_missed_call(
    principal: IngestKeyDep,
    session: ApiKeySession,
    payload: MissedCallIngest,
    pbx_host_uuid: Annotated[UUID | None, Header(alias="X-CBI-PBX-Host")] = None,
) -> dict[str, object]:
    """Accept an idempotent metadata-only no-answer, busy, congestion, failed, or canceled call event."""
    tenant_id = principal.tenant_id
    assert tenant_id is not None
    unique_id = payload.asterisk_uniqueid.strip()
    if not unique_id:
        raise ApiError("invalid_request", "asterisk_uniqueid is required")
    duration_ms = max(0, int((payload.ended_at - payload.started_at).total_seconds() * 1000))
    parties = await call_parties.resolve(
        session,
        tenant_id,
        host_uuid=pbx_host_uuid,
        caller=payload.caller_number,
        dialed=payload.dialed_number,
        direction=payload.direction,
        agent=payload.agent_extension,
        caller_extension=payload.caller_extension,
        dialed_extension=payload.dialed_extension,
        evidence=payload.pbx_evidence,
        call_type=payload.call_type,
    )
    values = {
        "tenant_id": tenant_id,
        "audio_id": None,
        "asterisk_uniqueid": unique_id,
        "caller_number": payload.caller_number.strip(),
        "dialed_number": payload.dialed_number.strip(),
        "direction": parties.direction,
        "agent_extension": parties.agent_extension,
        "caller_extension": parties.caller_extension,
        "dialed_extension": parties.dialed_extension,
        "pbx_evidence": parties.evidence,
        "raw_caller_number": payload.caller_number,
        "raw_dialed_number": payload.dialed_number,
        "campaign_id": (payload.campaign_id or "").strip() or None,
        "source": (payload.source or "").strip() or None,
        "external_reference": (payload.external_reference or "").strip() or None,
        "started_at": payload.started_at,
        "ended_at": payload.ended_at,
        "duration_ms": duration_ms,
        "billed_seconds": None,
        "status": "missed",
        "call_type": payload.call_type,
    }
    statement = (
        pg_insert(Call)
        .values(**values)
        .on_conflict_do_nothing(index_elements=[Call.tenant_id, Call.asterisk_uniqueid])
        .returning(Call)
    )
    call = (await session.execute(statement)).scalar_one_or_none()
    if call is None:
        existing = (
            await session.execute(
                select(Call).where(Call.tenant_id == tenant_id, Call.asterisk_uniqueid == unique_id)
            )
        ).scalar_one()
        return {"call_id": existing.id, "call_type": existing.call_type, "replayed": True}
    await call_parties.assign(session, call, parties)
    await session.flush()
    return {"call_id": call.id, "call_type": call.call_type, "replayed": False}


async def _control_api_key(key_id: UUID) -> ApiKey:
    async with control_session_scope() as control:
        api_key = await control.get(ApiKey, key_id)
        if api_key is None or api_key.revoked_at is not None:
            raise ApiError("unauthorized", "API key no longer exists")
        return api_key


@router.get("/health")
async def ingest_health(principal: IngestKeyDep, session: ApiKeySession) -> dict[str, object]:
    """Connectivity + key check used by the agent and the install page (§11)."""
    assert principal.tenant_id is not None
    tenant = await session.get(Tenant, principal.tenant_id)
    balance = await billing.get_balance(session, principal.tenant_id)
    api_key = await _control_api_key(principal.id)
    return {
        "status": "ok",
        "tenant": tenant.name if tenant else None,
        "tenant_id": str(principal.tenant_id),
        "balance_seconds": balance.seconds,
        "balance_minutes": round(balance.seconds / 60, 1),
        "server_time": datetime.now(UTC).isoformat(),
        "archive_format": api_key.archive_format if api_key else None,
        "archive_password_configured": bool(api_key and api_key.archive_password_hash),
    }


async def _validate_archive_password(api_key: ApiKey, archive_password: str | None) -> bool:
    password_configured = api_key.archive_password_hash is not None
    if password_configured:
        if not archive_password:
            raise ApiError("archive_password_required", "zip password is required")
        valid_password = await asyncio.to_thread(
            verify_password, api_key.archive_password_hash or "", archive_password
        )
        if not valid_password:
            raise ApiError("archive_password_invalid", "zip password is invalid")
        return True
    if archive_password:
        raise ApiError("archive_password_invalid", "this API key has no archive password")
    return True


@router.post("/config/validate", response_model=IngestConfigValidation)
async def validate_ingest_config(
    principal: IngestKeyDep,
    session: ApiKeySession,
    archive_password: Annotated[str | None, Header(alias="X-CBI-Archive-Password")] = None,
    pbx_host_uuid: Annotated[UUID | None, Header(alias="X-CBI-PBX-Host")] = None,
) -> IngestConfigValidation:
    """Validate an agent's API key, archive mode, and optional ZIP password."""
    assert principal.tenant_id is not None
    tenant = await session.get(Tenant, principal.tenant_id)
    api_key = await _control_api_key(principal.id)
    await _validate_archive_password(api_key, archive_password)
    balance = await billing.get_balance(session, principal.tenant_id)
    return IngestConfigValidation(
        tenant=tenant.name if tenant else None,
        tenant_id=principal.tenant_id,
        balance_seconds=balance.seconds,
        balance_minutes=round(balance.seconds / 60, 1),
        server_time=datetime.now(UTC),
        archive_format=cast(Literal["wav", "gzip", "zip"], api_key.archive_format),
        archive_password_configured=api_key.archive_password_hash is not None,
        archive_password_valid=True,
    )


@router.post("/calls", response_model=IngestAccepted, status_code=status.HTTP_201_CREATED)
async def ingest_call(
    principal: IngestKeyDep,
    response: Response,
    session: ApiKeySession,
    file: Annotated[UploadFile, File()],
    asterisk_uniqueid: Annotated[str, Form()],
    caller_number: Annotated[str, Form()],
    dialed_number: Annotated[str, Form()],
    started_at: Annotated[datetime, Form()],
    ended_at: Annotated[datetime | None, Form()] = None,
    direction: Annotated[str | None, Form()] = None,
    agent_extension: Annotated[str | None, Form()] = None,
    caller_extension: Annotated[str | None, Form(max_length=20)] = None,
    dialed_extension: Annotated[str | None, Form(max_length=20)] = None,
    pbx_evidence: Annotated[str | None, Form(pattern="^(cdr|ambiguous|direct)$")] = None,
    campaign_id: Annotated[str | None, Form()] = None,
    source: Annotated[str | None, Form()] = None,
    external_reference: Annotated[str | None, Form()] = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    archive_password: Annotated[str | None, Header(alias="X-CBI-Archive-Password")] = None,
    pbx_host_uuid: Annotated[UUID | None, Header(alias="X-CBI-PBX-Host")] = None,
) -> IngestAccepted:
    """Upload one call archive, validate its WAV, reserve credit, store it, and queue ASR.

    The API key selects WAV (legacy), GZIP, or ZIP. ZIP may require an AES-256 password in
    `X-CBI-Archive-Password`. The archive must contain exactly one root-level PCM WAV. Reusing
    the same Asterisk unique ID returns the original call.
    """
    tenant_id = principal.tenant_id
    assert tenant_id is not None
    unique_id = asterisk_uniqueid.strip()
    if not unique_id:
        raise ApiError("invalid_request", "asterisk_uniqueid is required")

    api_key = await _control_api_key(principal.id)
    password_configured = api_key.archive_password_hash is not None
    await _validate_archive_password(api_key, archive_password)

    with tempfile.TemporaryDirectory(prefix="cbi-ingest-") as tmp:
        audio_path = await prepare_agent_audio(
            file,
            api_key.archive_format,
            archive_password,
            password_configured,
            Path(tmp),
            get_settings(),
        )
        result = await accept_upload(
            tenant_id=tenant_id,
            payload=audio_path,
            asterisk_uniqueid=unique_id,
            caller_number=caller_number,
            dialed_number=dialed_number,
            started_at=started_at,
            ended_at=ended_at,
            direction=direction,
            agent_extension=agent_extension,
            caller_extension=caller_extension,
            dialed_extension=dialed_extension,
            pbx_evidence=pbx_evidence,
            pbx_host_uuid=pbx_host_uuid,
            campaign_id=campaign_id,
            source=source,
            external_reference=external_reference,
            idempotency_key=idempotency_key,
        )
    if result.replayed:
        response.status_code = status.HTTP_200_OK
    return result.accepted


@router.post("/voicemails", response_model=IngestAccepted, status_code=status.HTTP_201_CREATED)
async def ingest_voicemail(
    principal: IngestKeyDep,
    response: Response,
    session: ApiKeySession,
    file: Annotated[UploadFile, File()],
    asterisk_uniqueid: Annotated[str, Form()],
    mailbox: Annotated[str, Form()],
    started_at: Annotated[datetime, Form()],
    context: Annotated[str, Form()] = "default",
    folder: Annotated[str, Form()] = "INBOX",
    message_id: Annotated[str | None, Form()] = None,
    caller_number: Annotated[str | None, Form()] = None,
    archive_password: Annotated[str | None, Header(alias="X-CBI-Archive-Password")] = None,
    pbx_host_uuid: Annotated[UUID | None, Header(alias="X-CBI-PBX-Host")] = None,
) -> IngestAccepted:
    tenant_id = principal.tenant_id
    assert tenant_id is not None
    unique_id = asterisk_uniqueid.strip()
    mailbox_value = mailbox.strip()
    context_value = context.strip()
    folder_value = folder.strip()
    if not unique_id or not mailbox_value or not context_value or not folder_value:
        raise ApiError("invalid_request", "voicemail identity and mailbox metadata are required")
    if folder_value.lower() == "tmp":
        raise ApiError("invalid_request", "temporary voicemail folders cannot be ingested")

    api_key = await _control_api_key(principal.id)
    password_configured = api_key.archive_password_hash is not None
    await _validate_archive_password(api_key, archive_password)
    with tempfile.TemporaryDirectory(prefix="cbi-voicemail-") as tmp:
        audio_path = await prepare_agent_audio(
            file,
            api_key.archive_format,
            archive_password,
            password_configured,
            Path(tmp),
            get_settings(),
        )
        result = await accept_upload(
            tenant_id=tenant_id,
            payload=audio_path,
            asterisk_uniqueid=unique_id,
            caller_number=caller_number,
            dialed_number=mailbox_value,
            started_at=started_at,
            ended_at=None,
            direction="inbound",
            source="freepbx_voicemail",
            pbx_host_uuid=pbx_host_uuid,
            external_reference=unique_id,
            idempotency_key=unique_id,
            call_type="voicemail",
            billable=False,
            voicemail_context=context_value,
            voicemail_folder=folder_value,
            voicemail_message_id=message_id.strip() if message_id else None,
        )
    if result.replayed:
        response.status_code = status.HTTP_200_OK
    return result.accepted
