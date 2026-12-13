from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select
from tests.plan_helpers import requires_postgres, scratch  # noqa: F401

from app import db
from app.config import get_settings
from app.errors import ApiError
from app.models import (
    AsrStreamShadowJob,
    AudioObject,
    Call,
    CallOperatorAssignment,
    Job,
    PbxExtension,
    StorageRollout,
    Tenant,
    User,
)
from app.routers.ingest import ingest_missed_call
from app.schemas import MissedCallIngest
from app.services import ingest


@requires_postgres
@pytest.mark.usefixtures("scratch")
@pytest.mark.parametrize("shadow_mode", ["off", "other_tenant", "unsupported", "enabled"])
async def test_recording_promotes_missed_call_and_waits_for_durable_audio(
    monkeypatch, wav_factory, shadow_mode
) -> None:
    monkeypatch.setenv("STORAGE_PILOT_ENABLED", "true")
    tenant_id = uuid4()
    monkeypatch.setenv(
        "ASR_STREAM_LAB_TENANT_ID", str(uuid4() if shadow_mode == "other_tenant" else tenant_id)
    )
    monkeypatch.setenv("ASR_STREAM_LAB_AUTO_MODEL", "" if shadow_mode == "off" else "fixture")
    get_settings.cache_clear()
    principal = SimpleNamespace(tenant_id=tenant_id)
    started = datetime.now(UTC)
    ended = started + timedelta(seconds=1)
    async with db.session_scope(staff=True) as session:
        session.add(Tenant(id=tenant_id, name=f"pbx-{tenant_id}", price_per_minute_toman=2000))
        await session.flush()
        session.add(
            StorageRollout(tenant_id=tenant_id, rotation=True, gift_bytes=0, gift_revision=0)
        )
        operator_id = uuid4()
        session.add(
            User(
                id=operator_id,
                tenant_id=tenant_id,
                email=f"{operator_id}@example.test",
                role="operator",
                extension="101",
                display_name="Test Operator",
                password_hash="unused",
            )
        )
        await session.flush()
        session.add_all(
            [
                PbxExtension(tenant_id=tenant_id, extension="101", user_id=operator_id),
                PbxExtension(tenant_id=tenant_id, extension="102"),
                PbxExtension(tenant_id=tenant_id, extension="103"),
            ]
        )
    event = MissedCallIngest(
        asterisk_uniqueid="1730000000.1",
        call_type="busy",
        caller_number="101",
        dialed_number="103",
        direction="internal",
        caller_extension="101",
        dialed_extension="103",
        pbx_evidence="direct",
        started_at=started,
        ended_at=ended,
    )
    async with db.session_scope(tenant_id) as session:
        missed = await ingest_missed_call(principal, session, event)
        assert missed["call_type"] == "busy"

    writing = asyncio.Event()
    finish = asyncio.Event()
    audio = wav_factory(channels=2, seconds=241 if shadow_mode == "unsupported" else 1)

    async def put(key: str, payload: bytes) -> None:
        assert key == f"{tenant_id}/{missed['call_id']}.wav"
        assert payload == audio
        writing.set()
        await finish.wait()

    storage = SimpleNamespace(bucket="test", put=AsyncMock(side_effect=put))
    monkeypatch.setattr(ingest, "get_storage", lambda: storage)
    monkeypatch.setattr(ingest.plan_credit, "current_plan_term", AsyncMock(return_value=None))
    entitlement = SimpleNamespace(price_per_minute_toman=2000)
    monkeypatch.setattr(ingest.entitlements, "effective", AsyncMock(return_value=entitlement))
    monkeypatch.setattr(
        ingest.entitlements, "require_upload_consumption", AsyncMock(return_value=entitlement)
    )
    monkeypatch.setattr(ingest.token_quota, "require_budget", AsyncMock())
    reserve = AsyncMock(return_value=None)
    monkeypatch.setattr(ingest.billing, "reserve", reserve)
    monkeypatch.setattr(ingest.outbox, "dispatch_one", AsyncMock())

    async def upload(payload: bytes = audio):
        return await ingest.accept_upload(
            tenant_id=tenant_id,
            payload=payload,
            asterisk_uniqueid=event.asterisk_uniqueid,
            idempotency_key=event.asterisk_uniqueid,
            caller_number="101",
            dialed_number="102",
            direction="internal",
            caller_extension="101",
            dialed_extension="102",
            pbx_evidence="direct",
            started_at=started,
            ended_at=ended,
        )

    with pytest.raises(ApiError) as invalid:
        await upload(b"")
    assert invalid.value.status_code == 415
    async with db.session_scope(tenant_id) as session:
        assert (await session.get(Call, missed["call_id"])).status == "missed"

    first = asyncio.create_task(upload())
    try:
        await asyncio.wait_for(writing.wait(), timeout=10)
        with pytest.raises(ApiError) as in_flight:
            await upload()
        assert in_flight.value.retryable
    finally:
        finish.set()
        accepted = await first
    assert not accepted.replayed and accepted.accepted.call_id == missed["call_id"]
    assert (await upload()).replayed
    reserve.assert_awaited_once()
    storage.put.assert_awaited_once()

    async with db.session_scope(tenant_id) as session:
        late = await ingest_missed_call(principal, session, event)
        assert late == {"call_id": missed["call_id"], "call_type": "answered", "replayed": True}
        call = (await session.scalars(select(Call).where(Call.tenant_id == tenant_id))).one()
        assert (call.status, call.direction, call.dialed_number) == ("stored", "internal", "102")
        stored = (
            await session.scalars(select(AudioObject).where(AudioObject.tenant_id == tenant_id))
        ).one()
        assert (stored.id, stored.channels, stored.bytes) == (call.audio_id, 2, len(audio))
        job = (await session.scalars(select(Job).where(Job.tenant_id == tenant_id))).one()
        assert job.call_id == call.id
        shadow = (
            await session.scalars(
                select(AsrStreamShadowJob).where(AsrStreamShadowJob.call_id == call.id)
            )
        ).one_or_none()
        if shadow_mode in {"off", "other_tenant"}:
            assert shadow is None
        else:
            assert (
                shadow
                and shadow.auto_audio_id == stored.id
                and shadow.asset_sha256 == stored.sha256
            )
            assert shadow.mode == "channelized_call" and shadow.upload_id == shadow.id
            assert shadow.error_code == (
                "asr_stream_invalid_audio" if shadow_mode == "unsupported" else None
            )
            assert (shadow.completed_at is not None) == (shadow_mode == "unsupported")
        assignments = (
            await session.scalars(
                select(CallOperatorAssignment).where(CallOperatorAssignment.call_id == call.id)
            )
        ).all()
        assert len(assignments) == 2
        assert sum(assignment.superseded_at is None for assignment in assignments) == 1
