from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema
from starlette.requests import Request

from app.config import get_settings
from app.db import TenantDatabaseUnavailable
from app.deps import Principal
from app.errors import ApiError
from app.main import app
from app.models import (
    AudioDeletion,
    AudioObject,
    AuditEvent,
    Base,
    Order,
    OrderItem,
    PlatformSetting,
    StorageManagedAudio,
    StoragePlanVersion,
    StorageReservation,
    StorageRollout,
    StorageTerm,
    Tenant,
)
from app.routers import admin, jalase_negar_app
from app.services import storage_admission, storage_gifts, storage_inventory, storage_plans


def test_observation_endpoints_are_mounted() -> None:
    paths = app.other_asgi_app.openapi()["paths"]
    assert "/v1/account/storage/observation" in paths
    assert "/v1/jalase-negar/storage" in paths
    assert "/v1/admin/tenants/{tenant_id}/storage/observation" in paths
    assert set(paths["/v1/admin/settings/storage-gifts"]) == {"get", "put"}
    assert set(paths["/v1/admin/storage/plans"]) == {"get", "post"}
    assert "/v1/billing/storage/orders" in paths


def test_storage_retention_rounds_up_to_the_next_local_run() -> None:
    accepted = datetime(2026, 12, 1, 10, 30, tzinfo=UTC)
    assert storage_admission.deletion_time(accepted, 2, 180, "Asia/Tehran") == datetime(
        2026, 12, 3, 23, 30, tzinfo=UTC
    )
    before_dst = datetime(2026, 3, 7, 5, tzinfo=UTC)
    assert storage_admission.deletion_time(before_dst, 1, 150, "America/New_York") == datetime(
        2026, 3, 8, 7, tzinfo=UTC
    )


@pytest.mark.parametrize("value", [-1, True, 1.5, "1", storage_gifts.MAX_GIFT_GIB + 1])
def test_gifts_accept_only_whole_gib_in_range(value: Any) -> None:
    with pytest.raises(ValidationError):
        storage_gifts.StorageGifts(revision=0, sedasanj_gib=value, jalase_negar_gib=1)


async def test_invalid_stored_policy_is_reported_without_echoing_its_value(caplog) -> None:
    contribution = PlatformSetting(key=storage_gifts.SETTING_KEY, value="bad-json-value")
    with pytest.raises(ApiError) as error:
        await storage_gifts.load(AsyncMock(get=AsyncMock(return_value=contribution)))
    assert error.value.code == "database_unavailable"
    assert "bad-json-value" not in caplog.text


async def test_database_failure_uses_retryable_error(monkeypatch, caplog) -> None:
    tenant_id = uuid4()

    def unavailable():
        raise TenantDatabaseUnavailable(tenant_id, "schema_revision_mismatch")

    monkeypatch.setattr(storage_inventory, "control_session_scope", unavailable)
    with pytest.raises(ApiError) as error:
        await storage_inventory.storage_observation(tenant_id)
    assert (error.value.status_code, error.value.retry_after) == (503, 30)
    assert error.value.retryable
    assert "Storage observation could not read" in caplog.text


async def test_storage_gift_change_requires_fresh_credentials(monkeypatch) -> None:
    update = AsyncMock()
    monkeypatch.setattr(admin.ratelimit, "enforce", AsyncMock())
    monkeypatch.setattr(admin.storage_gifts, "update", update)
    monkeypatch.setattr(
        admin,
        "_verify_sensitive_staff_action",
        AsyncMock(side_effect=ApiError("unauthorized", "invalid")),
    )
    staff = Principal("staff", uuid4(), None, "super_admin")
    form = admin.StorageGiftsUpdate(
        settings=storage_gifts.StorageGifts(revision=0, sedasanj_gib=12, jalase_negar_gib=1),
        reason="Adjusted gift defaults",
        current_password="invalid-proof",
    )
    with pytest.raises(ApiError) as error:
        await admin.update_storage_gifts(form, Request({"type": "http"}), staff, AsyncMock())
    assert error.value.code == "unauthorized"
    update.assert_not_awaited()


@pytest.fixture
async def storage_sessions(monkeypatch) -> AsyncIterator[async_sessionmaker]:
    database_url = os.environ.get("STORAGE_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("isolated PostgreSQL database not supplied")
    database = make_url(database_url).database or ""
    assert "scratch" in database or "test" in database, "use a disposable test database"
    schema = f"storage_test_{uuid4().hex}"
    engine = create_async_engine(database_url)
    scoped = engine.execution_options(schema_translate_map={None: schema})
    sessions = async_sessionmaker(scoped, expire_on_commit=False)
    try:
        async with scoped.begin() as connection:
            await connection.execute(
                text("CREATE EXTENSION IF NOT EXISTS citext WITH SCHEMA public")
            )
            await connection.execute(CreateSchema(schema))
            tables = [
                Tenant.__table__,
                AudioObject.__table__,
                AudioDeletion.__table__,
                PlatformSetting.__table__,
                AuditEvent.__table__,
                Order.__table__,
                OrderItem.__table__,
                StoragePlanVersion.__table__,
                StorageTerm.__table__,
                StorageRollout.__table__,
                StorageManagedAudio.__table__,
                StorageReservation.__table__,
            ]
            await connection.run_sync(lambda conn: Base.metadata.create_all(conn, tables=tables))
        monkeypatch.setattr(storage_inventory, "control_session_scope", sessions.begin)
        monkeypatch.setattr(storage_inventory, "session_scope", lambda _: sessions.begin())
        monkeypatch.setattr(jalase_negar_app, "control_session_scope", sessions.begin)
        yield sessions
    finally:
        async with engine.begin() as connection:
            await connection.execute(DropSchema(schema, cascade=True, if_exists=True))
        await engine.dispose()


async def test_storage_order_term_and_concurrent_reservations(
    storage_sessions, monkeypatch
) -> None:
    monkeypatch.setenv("STORAGE_PILOT_ENABLED", "true")
    get_settings.cache_clear()
    now = datetime.now(UTC)
    tenant_id = uuid4()
    gib = storage_gifts.GIB
    try:
        async with storage_sessions.begin() as session:
            tenant = Tenant(id=tenant_id, name="Storage tenant", price_per_minute_toman=0)
            session.add(tenant)
            await session.flush()
            first = await storage_plans.draft(
                session,
                storage_plans.PlanDraft(
                    product="sedasanj",
                    code="archive",
                    name="Archive",
                    capacity_gib=1,
                    price_toman=2000,
                    term_days=30,
                    retention_days=15,
                    delete_minute=180,
                ),
            )
            await storage_plans.transition(session, first.id, "publish")
            session.add(
                StorageRollout(
                    tenant_id=tenant_id, enforce=True, retention=True, gift_bytes=0, gift_revision=0
                )
            )
            order = Order(
                tenant_id=tenant_id,
                id=uuid4(),
                number="ST-test",
                kind="storage_capacity",
                amount_toman=2000,
                callback_token="test-callback",
                idempotency_key="test-order",
                customer_name="Test",
                customer_email="test@example.test",
                customer_mobile="",
            )
            session.add(order)
            await session.flush()
            item = OrderItem(
                tenant_id=tenant_id,
                order_id=order.id,
                kind="storage_capacity",
                quantity=1,
                description="storage",
                unit_price_toman=2000,
                total_toman=2000,
                metadata_json={
                    "version_id": str(first.id),
                    "capacity_bytes": gib,
                    "term_days": 30,
                    "retention_days": 15,
                    "delete_minute": 180,
                },
            )
            session.add(item)
            await session.flush()
            await storage_plans.apply_purchase(session, item, now)
            await storage_plans.apply_purchase(session, item, now)
            await storage_plans.transition(session, first.id, "retire")

        async def hold(key: str):
            async with storage_sessions.begin() as session:
                return await storage_admission.reserve(
                    session, tenant_id, key=key, bucket="audio", size=gib, timezone="Asia/Tehran"
                )

        outcomes = await asyncio.gather(hold("first"), hold("second"), return_exceptions=True)
        assert sum(isinstance(outcome, storage_admission.Admission) for outcome in outcomes) == 1
        assert [outcome.code for outcome in outcomes if isinstance(outcome, ApiError)] == [
            "storage_quota_exceeded"
        ]
        report = await storage_inventory.storage_observation(tenant_id)
        assert (report.mode, report.paid_bytes, report.reserved_bytes) == ("enforce", gib, gib)
        assert report.remaining_bytes == 0
        async with storage_sessions.begin() as session:
            assert len(list(await session.scalars(select(StorageTerm)))) == 1
    finally:
        get_settings.cache_clear()


async def test_storage_observation_deduplicates_live_keys_and_isolates_accounts(
    storage_sessions,
) -> None:
    organization, personal, deleted = uuid4(), uuid4(), uuid4()
    now = datetime.now(UTC)
    async with storage_sessions.begin() as session:
        session.add_all(
            [
                Tenant(id=organization, name="Organization", price_per_minute_toman=0),
                Tenant(
                    id=personal, name="Personal", price_per_minute_toman=0, product="jalase_negar"
                ),
                Tenant(id=deleted, name="Deleted", price_per_minute_toman=0, status="deleted"),
            ]
        )
        await session.flush()
        for owner, bucket, key, size, removed in (
            (organization, "audio", "shared", 100, None),
            (organization, "audio", "shared", 120, None),
            (organization, "secondary", "shared", 25, None),
            (organization, "audio", "retired", 55, now),
            (personal, "audio", "shared", storage_gifts.GIB + 1, None),
        ):
            session.add(
                AudioObject(
                    tenant_id=owner,
                    bucket=bucket,
                    object_key=key,
                    bytes=size,
                    deleted_at=removed,
                    expires_at=now - timedelta(days=1),
                    sha256="0" * 64,
                    sample_rate=16000,
                    channels=1,
                    duration_ms=1000,
                )
            )
        session.add_all(
            [
                AudioDeletion(
                    tenant_id=organization, bucket="audio", object_key="shared", bytes=120
                ),
                AudioDeletion(
                    tenant_id=organization, bucket="audio", object_key="retired", bytes=55
                ),
            ]
        )

    org_usage = await storage_inventory.storage_observation(organization)
    assert org_usage.mode == "observe"
    assert org_usage.gift_bytes == 10 * storage_gifts.GIB
    assert org_usage.live_audio_bytes == 145
    assert org_usage.pending_audio_cleanup_bytes == 55
    assert org_usage.available_gift_bytes == org_usage.gift_bytes - 200

    personal_usage = await storage_inventory.storage_observation(personal)
    assert personal_usage.gift_bytes == storage_gifts.GIB
    assert personal_usage.pending_audio_cleanup_bytes == 0
    assert personal_usage.available_gift_bytes == 0
    assert personal_usage.over_gift_bytes == 1

    async with storage_sessions.begin() as session:
        await storage_gifts.update(
            session, storage_gifts.StorageGifts(revision=0, sedasanj_gib=12, jalase_negar_gib=2)
        )
    updated = await storage_inventory.storage_observation(personal)
    assert updated.policy_revision == 1
    assert updated.available_gift_bytes == storage_gifts.GIB - 1
    assert updated.over_gift_bytes == 0

    with pytest.raises(ApiError) as missing:
        await storage_inventory.storage_observation(deleted)
    assert missing.value.code == "not_found"
    with pytest.raises(ApiError) as denied:
        await jalase_negar_app.get_storage_observation(
            Principal("api_key", uuid4(), organization, "org_admin", user_id=uuid4())
        )
    assert denied.value.code == "forbidden"


async def test_concurrent_admin_writes_have_one_winner_and_one_audit(
    storage_sessions, monkeypatch
) -> None:
    verify = AsyncMock()
    monkeypatch.setattr(admin, "_verify_sensitive_staff_action", verify)
    monkeypatch.setattr(admin.ratelimit, "enforce", AsyncMock())
    staff = Principal("staff", uuid4(), None, "super_admin")
    request = Request({"type": "http", "client": ("127.0.0.1", 12345)})

    async def save(amount: int):
        form = admin.StorageGiftsUpdate(
            settings=storage_gifts.StorageGifts(
                revision=0, sedasanj_gib=amount, jalase_negar_gib=4
            ),
            reason="Adjusted gift defaults",
            current_password="verify-only",
        )
        async with storage_sessions.begin() as session:
            return await admin.update_storage_gifts(form, request, staff, session)

    results = await asyncio.gather(save(20), save(30), return_exceptions=True)
    assert verify.await_count == 2
    conflicts = [result for result in results if isinstance(result, ApiError)]
    assert [error.code for error in conflicts] == ["conflict"]
    async with storage_sessions.begin() as session:
        saved = await storage_gifts.load(session)
        audit = (await session.scalars(select(AuditEvent))).one()
        assert saved.revision == 1
        assert saved.sedasanj_gib in {20, 30}
        assert saved.jalase_negar_gib == 4
        assert audit.payload == {
            "before": storage_gifts.DEFAULT_GIFTS.model_dump(),
            "after": saved.model_dump(),
            "reason": "Adjusted gift defaults",
        }
