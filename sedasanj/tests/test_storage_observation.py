from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from plan_helpers import requires_postgres, scratch  # noqa: F401
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema
from starlette.requests import Request

from app import db
from app.config import get_settings
from app.db import TenantDatabaseUnavailable
from app.deps import Principal
from app.errors import ApiError
from app.logging import JsonFormatter
from app.main import app
from app.models import (
    AudioDeletion,
    AudioObject,
    AuditEvent,
    Base,
    Call,
    Invoice,
    Meeting,
    MeetingChunk,
    Order,
    OrderItem,
    PlatformSetting,
    SmsDelivery,
    StorageManagedAudio,
    StoragePlanVersion,
    StorageReservation,
    StorageRollout,
    StorageTerm,
    StorePurchase,
    StoreSku,
    Tenant,
    TokenPackage,
    User,
)
from app.routers import admin, jalase_negar_app
from app.services import (
    audio_lifecycle,
    storage_admission,
    storage_gifts,
    storage_inventory,
    storage_notices,
    storage_plans,
    storage_reconciliation,
    storage_retention,
    storage_store,
    store_billing,
)
from app.services.storage import MemoryStorage, S3Storage


def test_marketplace_verification_token_is_redacted_from_http_logs() -> None:
    message = "GET https://example.test/devapi/v2/api/validate/app/inapp/sku/purchases/token-123/"
    record = logging.LogRecord("httpx", logging.INFO, "", 0, message, (), None)
    output = JsonFormatter("api").format(record)
    assert "/purchases/[redacted]/" in output
    assert "token-123" not in output


def test_observation_endpoints_are_mounted() -> None:
    paths = app.other_asgi_app.openapi()["paths"]
    assert "/v1/account/storage/observation" in paths
    assert "/v1/jalase-negar/storage" in paths
    assert "/v1/admin/tenants/{tenant_id}/storage/observation" in paths
    assert set(paths["/v1/admin/settings/storage-gifts"]) == {"get", "put"}
    assert set(paths["/v1/admin/storage/plans"]) == {"get", "post"}
    assert "/v1/billing/storage/orders" in paths
    assert set(paths["/v1/admin/storage/accounts/{tenant_id}/reconciliation"]) == {"post"}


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


async def test_reconciliation_failure_returns_retryable_error(monkeypatch, caplog) -> None:
    monkeypatch.setattr(
        storage_reconciliation, "_references", AsyncMock(side_effect=OSError("sensitive-detail"))
    )
    with pytest.raises(ApiError) as failed:
        await storage_reconciliation.reconcile(uuid4())
    assert (failed.value.code, failed.value.status_code, failed.value.retry_after) == (
        "storage_accounting_unavailable",
        503,
        30,
    )
    assert failed.value.retryable
    assert "sensitive-detail" not in caplog.text


@requires_postgres
async def test_retention_preview_detects_replacement_at_same_count_and_size(scratch) -> None:  # noqa: F811
    tenant_id = uuid4()
    now = datetime.now(UTC)
    async with db.get_sessionmaker()() as session:
        await db.apply_rls_context(session, tenant_id, staff=True)
        session.add(Tenant(id=tenant_id, name="Storage preview", price_per_minute_toman=0))
        await session.flush()
        a = AudioObject(
            tenant_id=tenant_id,
            bucket="audio",
            object_key=f"{tenant_id}/a.wav",
            bytes=12,
            sha256="0" * 64,
            sample_rate=16000,
            channels=1,
            duration_ms=1000,
        )
        b = AudioObject(
            tenant_id=tenant_id,
            bucket="audio",
            object_key=f"{tenant_id}/b.wav",
            bytes=12,
            sha256="0" * 64,
            sample_rate=16000,
            channels=1,
            duration_ms=1000,
        )
        session.add_all((a, b))
        await session.flush()
        due = now - timedelta(minutes=5)
        scheduled = StorageManagedAudio(
            audio_id=a.id, tenant_id=tenant_id, gift_revision=0, due_at=due
        )
        session.add(scheduled)
        await session.flush()
        before = await storage_retention.preview(session, tenant_id)
        assert before == await storage_retention.preview(session, tenant_id)
        await session.delete(scheduled)
        session.add(
            StorageManagedAudio(audio_id=b.id, tenant_id=tenant_id, gift_revision=0, due_at=due)
        )
        await session.flush()
        after = await storage_retention.preview(session, tenant_id)
        assert (before["files"], before["bytes"]) == (after["files"], after["bytes"]) == (1, 12)
        assert before["fingerprint"] != after["fingerprint"]


@requires_postgres
async def test_cancel_pending_retention_restores_only_live_referenced_objects(
    scratch,  # noqa: F811
    monkeypatch,
) -> None:
    tenant_id = uuid4()
    now = datetime.now(UTC)
    store = MemoryStorage()
    key = f"{tenant_id}/audio.wav"
    monkeypatch.setattr(storage_retention, "get_storage", lambda: store)
    async with db.get_sessionmaker()() as session:
        await db.apply_rls_context(session, tenant_id, staff=True)
        session.add(Tenant(id=tenant_id, name="Storage preview", price_per_minute_toman=0))
        await session.flush()
        user = User(
            tenant_id=tenant_id,
            role="org_admin",
            email="fixture@example.test",
            password_hash="unused",
        )
        audio = AudioObject(
            tenant_id=tenant_id,
            bucket=store.bucket,
            object_key=key,
            bytes=12,
            sha256="0" * 64,
            sample_rate=16000,
            channels=1,
            duration_ms=1000,
            deleted_at=now,
        )
        session.add_all((user, audio))
        await session.flush()
        session.add(
            Meeting(
                tenant_id=tenant_id,
                owner_user_id=user.id,
                client_meeting_id=uuid4(),
                started_at=now,
                status="complete",
                audio_id=audio.id,
            )
        )
        queued = StorageManagedAudio(
            audio_id=audio.id,
            tenant_id=tenant_id,
            gift_revision=0,
            due_at=now,
            queued_at=now,
            next_attempt_at=now,
        )
        session.add(queued)
        await session.flush()
        assert [
            row.audio_id for row in await storage_retention.pending_deletions(session, tenant_id)
        ] == [audio.id]
        with pytest.raises(ApiError, match="نسخهٔ پشتیبان"):
            await storage_retention.cancel_pending(session, tenant_id, audio.id)
        assert audio.deleted_at == now
        await store.put(key, b"sample audio")
        await storage_retention.cancel_pending(session, tenant_id, audio.id)
        await session.flush()
        assert audio.deleted_at is None and queued.due_at is None and queued.rotation_exempt
        assert await storage_retention.pending_deletions(session, tenant_id) == []
        assert await store.exists(key)


async def test_reconciliation_marks_an_unstable_or_incomplete_inventory(monkeypatch) -> None:
    tenant_id = uuid4()
    store = MemoryStorage()
    await store.put(f"{tenant_id}/one.wav", b"audio")
    monkeypatch.setattr(storage_reconciliation, "get_storage", lambda: store)
    changes = AsyncMock(side_effect=[{}, {(store.bucket, f"{tenant_id}/one.wav"): (5, 5)}])
    monkeypatch.setattr(storage_reconciliation, "_references", changes)
    unstable = await storage_reconciliation.reconcile(tenant_id)
    assert unstable.complete and not unstable.stable and unstable.unexpected == 0
    monkeypatch.setattr(storage_reconciliation, "_references", AsyncMock(return_value=None))
    incomplete = await storage_reconciliation.reconcile(tenant_id)
    assert not incomplete.complete and not incomplete.stable and incomplete.expected == 0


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
                Invoice.__table__,
                StorePurchase.__table__,
                StoreSku.__table__,
                TokenPackage.__table__,
                User.__table__,
                SmsDelivery.__table__,
            ]
            await connection.run_sync(lambda conn: Base.metadata.create_all(conn, tables=tables))
        monkeypatch.setattr(storage_inventory, "control_session_scope", sessions.begin)
        monkeypatch.setattr(storage_inventory, "session_scope", lambda _: sessions.begin())
        monkeypatch.setattr(jalase_negar_app, "control_session_scope", sessions.begin)
        monkeypatch.setattr(storage_admission, "control_session_scope", sessions.begin)
        monkeypatch.setattr(storage_notices, "control_session_scope", sessions.begin)
        monkeypatch.setattr(storage_notices, "session_scope", lambda _: sessions.begin())
        monkeypatch.setattr(storage_plans, "control_session_scope", sessions.begin)
        monkeypatch.setattr(
            storage_reconciliation, "session_scope", lambda *_, **kw: sessions.begin()
        )
        monkeypatch.setattr(storage_store, "session_scope", lambda _: sessions.begin())
        monkeypatch.setattr(store_billing, "control_session_scope", sessions.begin)
        monkeypatch.setattr(store_billing, "session_scope", lambda _: sessions.begin())
        yield sessions
    finally:
        async with engine.begin() as connection:
            await connection.execute(DropSchema(schema, cascade=True, if_exists=True))
        await engine.dispose()


async def test_reconciliation_compares_bytes_and_isolates_accounts(
    storage_sessions, monkeypatch
) -> None:
    tenant_id, other_tenant = uuid4(), uuid4()
    store = MemoryStorage()
    prefix = f"{tenant_id}/"
    for path in ("sized.wav", "orphan.wav", "retired.wav", "recent.wav", "upload.wav"):
        await store.put(prefix + path, b"sample")
    store.modified[prefix + "orphan.wav"] = datetime.now(UTC) - timedelta(days=1)
    await store.put(f"{other_tenant}/unrelated.wav", b"sample")
    monkeypatch.setattr(storage_reconciliation, "get_storage", lambda: store)
    async with storage_sessions.begin() as session:
        session.add(Tenant(id=tenant_id, name="Storage account", price_per_minute_toman=0))
        await session.flush()
        for path, size in (("missing.wav", 6), ("sized.wav", 8), ("retired.wav", 6)):
            session.add(
                AudioObject(
                    tenant_id=tenant_id,
                    bucket=store.bucket,
                    object_key=prefix + path,
                    bytes=size,
                    sha256="0" * 64,
                    sample_rate=16000,
                    channels=1,
                    duration_ms=1000,
                    deleted_at=datetime.now(UTC) if path == "retired.wav" else None,
                )
            )
        session.add(
            StorageReservation(
                tenant_id=tenant_id,
                object_key=prefix + "upload.wav",
                bucket=store.bucket,
                bytes=6,
                expires_at=datetime.now(UTC) + timedelta(hours=4),
            )
        )
    report = await storage_reconciliation.reconcile(tenant_id)
    assert report.complete and report.stable
    assert (report.expected, report.missing, report.wrong_size, report.unexpected) == (2, 1, 1, 1)
    assert report.recent_untracked == 1
    assert await store.exists(prefix + "orphan.wav")


async def test_reconciliation_checks_restored_object_on_s3(storage_sessions, monkeypatch) -> None:
    endpoint = os.environ.get("STORAGE_TEST_S3_ENDPOINT")
    if not endpoint:
        pytest.skip("isolated S3 endpoint not supplied")
    assert endpoint.startswith("http://127.0.0.1:"), "use a disposable local object store"
    tenant_id = uuid4()
    key = f"{tenant_id}/audio.wav"
    payload = b"sample audio"
    settings = get_settings().model_copy(
        update={
            "minio_endpoint": endpoint,
            "minio_access_key": "storage_fixture",
            "minio_secret_key": "fixture-only-password",
            "minio_bucket_audio": "storage-reconciliation-scratch",
        }
    )
    store = S3Storage(settings)
    await store.ensure_bucket()
    monkeypatch.setattr(storage_reconciliation, "get_storage", lambda: store)
    async with storage_sessions.begin() as session:
        session.add(Tenant(id=tenant_id, name="Storage drill", price_per_minute_toman=0))
        await session.flush()
        session.add(
            AudioObject(
                tenant_id=tenant_id,
                bucket=store.bucket,
                object_key=key,
                bytes=len(payload),
                sha256="0" * 64,
                sample_rate=16000,
                channels=1,
                duration_ms=1000,
            )
        )
    try:
        await store.put(key, payload)
        backup = await store.get(key)
        assert (await storage_reconciliation.reconcile(tenant_id)).missing == 0
        await store.delete(key)
        assert (await storage_reconciliation.reconcile(tenant_id)).missing == 1
        await store.put(key, backup)
        report = await storage_reconciliation.reconcile(tenant_id)
        assert report.complete and report.stable and report.missing == report.wrong_size == 0
        assert await store.get(key) == payload
    finally:
        await store.delete(key)


@pytest.mark.parametrize("store", ["bazaar", "myket"])
async def test_retired_marketplace_version_can_be_recovered_once(
    storage_sessions, monkeypatch, store
) -> None:
    tenant_id, user_id = uuid4(), uuid4()
    sku = "jn_cloud_5_v1"
    verified = AsyncMock(return_value=store_billing.StorePurchaseFacts(True, str(tenant_id)))
    monkeypatch.setattr(store_billing, "fetch_purchase", verified)
    async with storage_sessions.begin() as session:
        session.add(
            Tenant(
                id=tenant_id,
                name="Storage account",
                product="jalase_negar",
                price_per_minute_toman=0,
            )
        )
        await session.flush()
        session.add(
            User(
                id=user_id,
                tenant_id=tenant_id,
                role="org_admin",
                email="storage@example.test",
                password_hash="unused",
            )
        )
        version = await storage_plans.draft(
            session,
            storage_plans.PlanDraft(
                product="jalase_negar",
                code="cloud",
                name="Cloud",
                capacity_gib=5,
                price_toman=10_000,
                term_days=30,
                web_enabled=False,
            ),
        )
        await storage_plans.transition(session, version.id, "publish")
        binding = storage_store.Binding(store=store, sku=sku, version_id=version.id)
        await storage_store.set_binding(session, binding)
        await session.flush()
        await storage_plans.transition(session, version.id, "retire")
        await storage_store.set_binding(session, binding.model_copy(update={"active": False}))

    async with storage_sessions.begin() as session:
        offers, recoverable = await storage_store.catalogue(session, store, tenant_id)
    assert offers == []
    assert recoverable == [sku]

    args = {
        "tenant_id": tenant_id,
        "user_id": user_id,
        "store": store,
        "sku": sku,
        "purchase_token": "fixture-purchase",
    }
    assert await store_billing.verify_and_grant(**args) == {
        "status": "granted",
        "kind": "storage",
        "replayed": False,
    }
    assert (await store_billing.verify_and_grant(**args))["replayed"] is True
    verified.assert_awaited_once()
    async with storage_sessions.begin() as session:
        term = (await session.scalars(select(StorageTerm))).one()
        order = (await session.scalars(select(Order))).one()
        invoice = (await session.scalars(select(Invoice))).one()
        assert term.plan_version_id == version.id
        assert term.capacity_bytes == 5 * storage_gifts.GIB
        assert term.ends_at - term.starts_at == timedelta(days=30)
        assert order.status == "paid" and invoice.order_id == order.id


async def test_gift_reduction_timestamp_and_notices_are_durable(
    storage_sessions, monkeypatch
) -> None:
    monkeypatch.setenv("STORAGE_PILOT_ENABLED", "true")
    get_settings.cache_clear()
    now = datetime.now(UTC)
    tenant_id = uuid4()
    gib = storage_gifts.GIB
    gift = storage_gifts.StorageGifts(revision=1, sedasanj_gib=8, jalase_negar_gib=1)
    try:
        async with storage_sessions.begin() as session:
            session.add(Tenant(id=tenant_id, name="Cloud", price_per_minute_toman=0))
            await session.flush()
            session.add_all(
                [
                    User(
                        tenant_id=tenant_id,
                        role="org_admin",
                        email="storage@example.test",
                        mobile_number="09120000000",
                        password_hash="unused",
                    ),
                    StorageRollout(
                        tenant_id=tenant_id, enforce=True, gift_bytes=10 * gib, gift_revision=0
                    ),
                    AudioObject(
                        tenant_id=tenant_id,
                        bucket="audio",
                        object_key=f"{tenant_id}/one.wav",
                        sha256="0" * 64,
                        bytes=9 * gib,
                        sample_rate=16000,
                        channels=1,
                        duration_ms=1000,
                    ),
                ]
            )
        enabled = {storage_notices.GIFT, storage_notices.CAPACITY}
        assert await storage_notices.queue_account(tenant_id, now, enabled, gift) == 2
        assert await storage_notices.queue_account(tenant_id, now, enabled, gift) == 0
        next_revision = gift.model_copy(update={"revision": 2, "jalase_negar_gib": 2})
        assert (
            await storage_notices.queue_account(
                tenant_id,
                now + timedelta(hours=1),
                enabled,
                next_revision,
            )
            == 0
        )
        async with storage_sessions.begin() as session:
            policy = await session.get(StorageRollout, tenant_id)
            assert policy is not None
            assert policy.gift_effective_at == now + storage_plans.GRACE
            assert storage_admission.effective_gift(policy, now) == 10 * gib
            assert storage_admission.effective_gift(policy, policy.gift_effective_at) == 8 * gib
            assert len(list(await session.scalars(select(SmsDelivery)))) == 2
    finally:
        get_settings.cache_clear()


async def test_closed_account_audio_queue_is_durable_and_isolated(
    storage_sessions, monkeypatch
) -> None:
    tenant_id, other_tenant = uuid4(), uuid4()
    now = datetime.now(UTC)
    audio_key = f"{tenant_id}/audio.wav"
    lease_key = f"{tenant_id}/upload.wav"
    other_key = f"{other_tenant}/audio.wav"
    store = MemoryStorage()
    for key in (audio_key, lease_key, other_key):
        await store.put(key, b"sample")
    monkeypatch.setattr(audio_lifecycle, "get_storage", lambda: store)
    async with storage_sessions.begin() as session:
        for owner in (tenant_id, other_tenant):
            session.add(
                Tenant(
                    id=owner,
                    name="Storage account",
                    product="jalase_negar",
                    price_per_minute_toman=0,
                )
            )
        await session.flush()
        for owner, key in ((tenant_id, audio_key), (other_tenant, other_key)):
            session.add(
                AudioObject(
                    tenant_id=owner,
                    bucket=store.bucket,
                    object_key=key,
                    sha256="0" * 64,
                    bytes=6,
                    sample_rate=16000,
                    channels=1,
                    duration_ms=1000,
                )
            )
        expires_at = now + timedelta(hours=4)
        session.add(
            StorageReservation(
                tenant_id=tenant_id,
                object_key=lease_key,
                bucket=store.bucket,
                bytes=6,
                expires_at=expires_at,
            )
        )
        await session.flush()
        await audio_lifecycle.stage_account_audio(session, tenant_id, now)
    async with storage_sessions.begin() as session:
        queued = {row.object_key: row for row in await session.scalars(select(AudioDeletion))}
        assert set(queued) == {audio_key, lease_key}
        assert queued[lease_key].due_at >= expires_at
        assert await audio_lifecycle._purge_batch(session, tenant_id) == 0
        for row in queued.values():
            row.due_at = now - timedelta(seconds=1)
    async with storage_sessions.begin() as session:
        assert await audio_lifecycle._purge_batch(session, tenant_id) == 2
    assert not await store.exists(audio_key)
    assert not await store.exists(lease_key)
    assert await store.exists(other_key)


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
                    tenant_id=tenant_id,
                    rotation=True,
                    retention=True,
                    gift_bytes=0,
                    gift_revision=0,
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
        assert all(isinstance(outcome, storage_admission.Admission) for outcome in outcomes)
        report = await storage_inventory.storage_observation(tenant_id)
        assert (report.mode, report.paid_bytes, report.reserved_bytes) == ("observe", gib, 2 * gib)
        assert report.over_capacity_bytes == gib
        assert report.remaining_bytes == 0
        async with storage_sessions.begin() as session:
            assert len(list(await session.scalars(select(StorageTerm)))) == 1
    finally:
        get_settings.cache_clear()


@requires_postgres
async def test_rotation_keeps_active_media_and_retires_oldest_finished_audio(
    scratch,  # noqa: F811
    monkeypatch,
) -> None:
    monkeypatch.setenv("STORAGE_PILOT_ENABLED", "true")
    monkeypatch.setenv("STORAGE_AUTOMATIC_DELETE_ENABLED", "true")
    get_settings.cache_clear()
    tenant_id = uuid4()
    now = datetime.now(UTC)
    store = MemoryStorage()

    @asynccontextmanager
    async def lock(_):
        yield True

    try:
        async with db.get_sessionmaker()() as session:

            @asynccontextmanager
            async def scope(_):
                yield session

            monkeypatch.setattr(storage_retention, "session_scope", scope)
            monkeypatch.setattr(storage_retention.audio_lifecycle, "try_media_cleanup", lock)
            monkeypatch.setattr(storage_retention, "get_storage", lambda: store)
            await db.apply_rls_context(session, tenant_id, staff=True)
            session.add(Tenant(id=tenant_id, name="Rotation", price_per_minute_toman=0))
            await session.flush()
            user = User(
                tenant_id=tenant_id,
                role="org_admin",
                email="fixture@example.test",
                password_hash="unused",
            )
            session.add(user)
            policy = StorageRollout(
                tenant_id=tenant_id,
                rotation=True,
                delete_enabled=True,
                gift_bytes=40,
                gift_revision=0,
            )
            session.add(policy)
            rows = []
            for index in range(5):
                key = f"{tenant_id}/{index}.wav"
                await store.put(key, b"1" * 10)
                row = AudioObject(
                    tenant_id=tenant_id,
                    bucket=store.bucket,
                    object_key=key,
                    bytes=10,
                    sha256="0" * 64,
                    sample_rate=16000,
                    channels=1,
                    duration_ms=1000,
                    created_at=now - timedelta(days=5 - index),
                )
                session.add(row)
                rows.append(row)
            await session.flush()
            call = Call(
                tenant_id=tenant_id,
                audio_id=rows[0].id,
                asterisk_uniqueid="active",
                started_at=now,
                ended_at=now,
                duration_ms=1000,
                status="received",
            )
            meeting = Meeting(
                tenant_id=tenant_id,
                owner_user_id=user.id,
                client_meeting_id=uuid4(),
                started_at=now,
                status="complete",
                input_kind="text",
                total_chunks=1,
            )
            session.add_all((call, meeting))
            await session.flush()
            session.add(
                MeetingChunk(
                    tenant_id=tenant_id,
                    meeting_id=meeting.id,
                    seq=0,
                    t_start_ms=0,
                    t_end_ms=1000,
                    audio_id=rows[1].id,
                    sha256="0" * 64,
                    bytes=10,
                )
            )
            await session.flush()
            preview = await storage_retention.preview_rotation(session, tenant_id, 40)
            assert (preview["files"], preview["bytes"]) == (2, 20)
            same_candidates = await storage_retention.preview_rotation(session, tenant_id, 39)
            assert same_candidates["files"] == preview["files"]
            assert same_candidates["fingerprint"] != preview["fingerprint"]
            assert await storage_retention.sweep_account(tenant_id) == (2, 0)
            assert [row.deleted_at is None for row in rows] == [True, True, False, False, True]
            assert await storage_retention.sweep_account(tenant_id) == (0, 0)
            assert all([await store.exists(row.object_key) for row in rows])
            assert call.status == "received" and meeting.status == "complete"
            for record in await session.scalars(
                select(StorageManagedAudio).where(
                    StorageManagedAudio.tenant_id == tenant_id,
                )
            ):
                record.next_attempt_at = now - timedelta(seconds=1)
                assert record.queued_by_rotation is True
            policy.rotation, policy.retention = False, True
            await session.flush()
            assert await storage_retention.sweep_account(tenant_id) == (0, 0)
            paused = await storage_retention.pending_deletions(session, tenant_id)
            assert len(paused) == 2 and all(row.paused for row in paused)
            assert all([await store.exists(row.object_key) for row in rows])
            policy.rotation, policy.retention = True, False
            await session.flush()
            assert await storage_retention.sweep_account(tenant_id) == (0, 2)
            assert [await store.exists(row.object_key) for row in rows] == [
                True,
                True,
                False,
                False,
                True,
            ]
    finally:
        get_settings.cache_clear()


async def test_rotation_preview_uses_the_same_gift_as_rollout() -> None:
    now = datetime.now(UTC)
    gib = storage_gifts.GIB
    tenant_id = uuid4()
    gifts = storage_gifts.StorageGifts(revision=1, sedasanj_gib=12, jalase_negar_gib=1)
    session = AsyncMock(scalar=AsyncMock(return_value=4 * gib))
    old = StorageRollout(tenant_id=tenant_id, gift_bytes=10 * gib, gift_revision=0)
    prospective = await storage_admission.capacity_after_gift_change(
        session, old, gifts, "sedasanj", now
    )
    assert prospective == 16 * gib
    assert old.gift_bytes == 10 * gib
    storage_admission.reconcile_gift(old, gifts, "sedasanj", now)
    assert await storage_admission.effective_capacity(session, old, now) == prospective
    decrease = gifts.model_copy(update={"revision": 2, "sedasanj_gib": 8})
    assert (
        await storage_admission.capacity_after_gift_change(session, old, decrease, "sedasanj", now)
        == prospective
    )
    storage_admission.reconcile_gift(old, decrease, "sedasanj", now)
    assert await storage_admission.effective_capacity(session, old, now) == prospective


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
