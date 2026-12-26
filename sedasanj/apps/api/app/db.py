import asyncio
import logging
import time
from collections import OrderedDict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import QueuePool

from app.config import get_settings
from app.metrics import db_stage_seconds
from app.services.apache_age import assert_age_ready
from app.services.tenant_secrets import decrypt_dsn

logger = logging.getLogger(__name__)

DATABASE_UNAVAILABLE_CODE = "database_unavailable"
DATABASE_MAINTENANCE_CODE = "tenant_database_maintenance"


class TenantDatabaseUnavailable(RuntimeError):
    """The tenant's own database cannot serve this request right now.

    Raised instead of a bare `RuntimeError` so a fleet-wide loop can tell "this
    tenant is between migrations or its database is down" from a bug in the
    sweep itself: the first is skipped and named in one log line, the second
    must still fail loudly.
    """

    def __init__(self, tenant_id: Any, reason: str) -> None:
        super().__init__(f"tenant database unavailable ({reason})")
        self.tenant_id = tenant_id
        self.reason = reason

    @property
    def code(self) -> str:
        return (
            DATABASE_MAINTENANCE_CODE if self.reason == "maintenance" else DATABASE_UNAVAILABLE_CODE
        )


_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None
_tenant_engines: OrderedDict[
    UUID, tuple[AsyncEngine, tuple[str, str, datetime | None, datetime]]
] = OrderedDict()
_tenant_connection_slots: asyncio.Semaphore | None = None
# Per-tenant semaphores and single-flight locks: one small object per tenant,
# kept for the process lifetime and cleared by dispose_engine().
_tenant_slots_by_tenant: dict[UUID, asyncio.Semaphore] = {}
_tenant_engine_locks: dict[UUID, asyncio.Lock] = {}


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            pool_size=settings.control_database_pool_size,
            max_overflow=settings.control_database_pool_overflow,
            pool_timeout=10,
            pool_pre_ping=True,
            hide_parameters=True,
        )
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


async def dispose_engine() -> None:
    global _engine, _sessionmaker, _tenant_connection_slots
    if _engine is not None:
        await _engine.dispose()
    for tenant_engine, _ in _tenant_engines.values():
        await tenant_engine.dispose()
    _tenant_engines.clear()
    _tenant_slots_by_tenant.clear()
    _tenant_engine_locks.clear()
    _engine = None
    _sessionmaker = None
    _tenant_connection_slots = None


async def try_tenant_lock(
    session: AsyncSession, tenant_id: UUID, *, operation: bool = False, shared: bool = False
) -> bool:
    function = "pg_try_advisory_xact_lock_shared" if shared else "pg_try_advisory_xact_lock"
    scope = "tenant-operation" if operation else "tenant-routing"
    return bool(
        await session.scalar(
            text(f"SELECT {function}(hashtextextended(:key, 0))"),
            {"key": f"{scope}:{tenant_id}"},
        )
    )


async def wait_for_tenant_transactions(tenant_id: UUID) -> None:
    deadline = asyncio.get_running_loop().time() + get_settings().tenant_migration_drain_seconds
    while True:
        async with get_sessionmaker()() as session, session.begin():
            if await try_tenant_lock(session, tenant_id):
                return
        if asyncio.get_running_loop().time() >= deadline:
            raise RuntimeError("tenant transaction drain timed out")
        await asyncio.sleep(0.25)


@asynccontextmanager
async def tenant_operation(tenant_id: UUID) -> AsyncIterator[bool]:
    # The control transaction owns the lock even while a worker changes another database.
    async with get_sessionmaker()() as session, session.begin():
        yield await try_tenant_lock(session, tenant_id, operation=True)


def _tenant_engine_lock(tenant_id: UUID) -> asyncio.Lock:
    lock = _tenant_engine_locks.get(tenant_id)
    if lock is None:
        lock = asyncio.Lock()
        _tenant_engine_locks[tenant_id] = lock
    return lock


def _tenant_slots(tenant_id: UUID) -> asyncio.Semaphore:
    slots = _tenant_slots_by_tenant.get(tenant_id)
    if slots is None:
        slots = asyncio.Semaphore(get_settings().tenant_database_engine_pool_size)
        _tenant_slots_by_tenant[tenant_id] = slots
    return slots


async def _tenant_engine(
    control: AsyncSession, tenant_id: UUID, *, closed_personal_media: bool = False
) -> AsyncEngine | None:
    row = (
        await control.execute(
            text(
                "SELECT r.encrypted_dsn, r.schema_revision, r.activated_at, r.updated_at, "
                "r.status, t.status, t.product FROM tenants t LEFT JOIN tenant_database_registry r "
                "ON r.tenant_id = t.id WHERE t.id = :tenant_id"
            ),
            {"tenant_id": tenant_id},
        )
    ).one_or_none()
    if row is None:
        raise TenantDatabaseUnavailable(tenant_id, "not_ready")
    encrypted_dsn, revision, activated, updated, registry, tenant_status, product = row
    if closed_personal_media and (tenant_status != "deleted" or product != "jalase_negar"):
        raise TenantDatabaseUnavailable(tenant_id, "not_ready")
    if tenant_status == "maintenance_readonly":
        raise TenantDatabaseUnavailable(tenant_id, "maintenance")
    if tenant_status in {"pending", "provisioning", "migration_failed"} or (
        tenant_status == "deleted" and not closed_personal_media
    ):
        raise TenantDatabaseUnavailable(tenant_id, "not_ready")
    legacy = registry in {None, "quarantined"} or (
        registry == "provisioning"
        and activated is None
        and (tenant_status in {"active", "suspended"} or closed_personal_media)
    )
    if legacy:
        await invalidate_tenant_engine(tenant_id)
        return None
    if registry == "maintenance":
        raise TenantDatabaseUnavailable(tenant_id, "maintenance")
    if registry != "ready":
        raise TenantDatabaseUnavailable(tenant_id, "not_ready")

    route = (encrypted_dsn, revision, activated, updated)
    cached = _tenant_engines.get(tenant_id)
    if cached is not None and cached[1] == route:
        _tenant_engines.move_to_end(tenant_id)
        return cached[0]
    # Single flight per tenant: without the lock two concurrent requests both
    # miss the cache, open two engines and one is thrown away immediately.
    async with _tenant_engine_lock(tenant_id):
        cached = _tenant_engines.get(tenant_id)
        if cached is not None and cached[1] == route:
            _tenant_engines.move_to_end(tenant_id)
            return cached[0]
        await invalidate_tenant_engine(tenant_id)
        try:
            dsn = decrypt_dsn(encrypted_dsn)
        except (RuntimeError, ValueError):
            raise TenantDatabaseUnavailable(tenant_id, "credentials") from None
        settings = get_settings()
        # A real per-tenant pool instead of NullPool: a fresh Postgres
        # connection (TCP + auth) per request was the dominant cost. The pool
        # size doubles as the per-tenant concurrency cap (see session_scope).
        engine = create_async_engine(
            dsn,
            pool_size=settings.tenant_database_engine_pool_size,
            max_overflow=0,
            pool_timeout=settings.tenant_database_pool_timeout_seconds,
            pool_recycle=settings.tenant_database_pool_idle_seconds,
            hide_parameters=True,
            connect_args={"timeout": settings.tenant_database_pool_timeout_seconds},
        )
        try:
            async with engine.connect() as connection:
                identities = (
                    await connection.scalars(text("SELECT tenant_id FROM tenant_identity"))
                ).all()
                if identities != [tenant_id]:
                    raise TenantDatabaseUnavailable(tenant_id, "identity_mismatch")
                actual = await connection.scalar(text("SELECT version_num FROM alembic_version"))
                if not revision or actual != revision:
                    raise TenantDatabaseUnavailable(tenant_id, "schema_revision_mismatch")
                await assert_age_ready(connection)
        except BaseException:
            await engine.dispose()
            raise
        _tenant_engines[tenant_id] = (engine, route)
        await _evict_tenant_engines()
        return engine


async def invalidate_tenant_engine(tenant_id: UUID) -> None:
    cached = _tenant_engines.pop(tenant_id, None)
    if cached is not None:
        await cached[0].dispose()


async def _evict_tenant_engines() -> None:
    limit = get_settings().tenant_database_max_pools
    while len(_tenant_engines) > limit:
        for cached_tenant_id, (cached_engine, _) in list(_tenant_engines.items()):
            # Never dispose a pool that still has checked-out connections: an
            # in-flight request may be using them. Retry on the next creation.
            if isinstance(cached_engine.pool, QueuePool) and cached_engine.pool.checkedout():
                continue
            del _tenant_engines[cached_tenant_id]
            await cached_engine.dispose()
            break
        else:
            return


async def operational_tenant_ids() -> list[UUID]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT id FROM tenants WHERE status = 'active' ORDER BY created_at")
        )
        return [UUID(str(value)) for value in rows.scalars()]


async def routable_tenant_ids() -> list[UUID]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT id FROM tenants WHERE status IN ('active', 'suspended') ORDER BY created_at"
            )
        )
        return [UUID(str(value)) for value in rows.scalars()]


async def _resolve_tenant_for_record(
    table: str, record_id: UUID, hinted_tenant_id: UUID | None = None
) -> UUID | None:
    unavailable: TenantDatabaseUnavailable | None = None
    candidates = [hinted_tenant_id] if hinted_tenant_id is not None else await routable_tenant_ids()
    for tenant_id in candidates:
        try:
            async with session_scope(tenant_id) as session:
                found = await session.scalar(
                    text(f"SELECT 1 FROM {table} WHERE id = :id AND tenant_id = :tenant_id"),
                    {"id": record_id, "tenant_id": tenant_id},
                )
                if found is not None:
                    return tenant_id
        except TenantDatabaseUnavailable as exc:
            unavailable = exc
    if unavailable is not None:
        raise unavailable
    return None


async def resolve_tenant_for_call(
    call_id: UUID, hinted_tenant_id: UUID | None = None
) -> UUID | None:
    return await _resolve_tenant_for_record("calls", call_id, hinted_tenant_id)


async def resolve_tenant_for_job(job_id: UUID) -> UUID | None:
    return await _resolve_tenant_for_record("jobs", job_id)


@asynccontextmanager
async def control_session_scope() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        await session.begin()
        try:
            await apply_rls_context(session, None, staff=True)
            yield session
            await session.commit()
        except BaseException:
            await session.rollback()
            raise


async def apply_rls_context(
    session: AsyncSession, tenant_id: UUID | None, *, staff: bool = False
) -> None:
    """Bind the RLS guards for the current transaction (§7.2)."""
    # One round trip instead of two: both settings are transaction-local.
    await session.execute(
        text(
            "SELECT set_config('app.tenant_id', :tenant, true), "
            "set_config('app.staff', :staff, true)"
        ),
        {"tenant": str(tenant_id) if tenant_id else "", "staff": "on" if staff else "off"},
    )


@asynccontextmanager
async def _transaction(
    maker: async_sessionmaker[AsyncSession],
    tenant_id: UUID | None,
    staff: bool,
    repeatable_read: bool,
    *,
    verify_identity: bool = False,
) -> AsyncIterator[AsyncSession]:
    async with maker() as session:
        await session.begin()
        stage = "tenant_tx_setup" if tenant_id is not None and not staff else "control_tx_setup"
        setup_started = time.perf_counter()
        try:
            if repeatable_read:
                await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            await apply_rls_context(session, tenant_id, staff=staff)
            if verify_identity:
                actual = (
                    await session.scalars(text("SELECT tenant_id FROM tenant_identity LIMIT 2"))
                ).all()
                if actual != [tenant_id]:
                    raise TenantDatabaseUnavailable(tenant_id, "identity_mismatch")
            db_stage_seconds.labels(stage=stage).observe(time.perf_counter() - setup_started)
            yield session
            await session.commit()
        except BaseException:
            await session.rollback()
            raise


async def _acquire_slot(tenant_id: UUID, slots: asyncio.Semaphore, seconds: float) -> None:
    started = time.perf_counter()
    try:
        async with asyncio.timeout(seconds):
            await slots.acquire()
    except TimeoutError:
        raise TenantDatabaseUnavailable(tenant_id, "capacity") from None
    finally:
        db_stage_seconds.labels(stage="tenant_slot_wait").observe(time.perf_counter() - started)


@asynccontextmanager
async def session_scope(
    tenant_id: UUID | None = None,
    *,
    staff: bool = False,
    repeatable_read: bool = False,
    closed_personal_media: bool = False,
    slot_timeout: float | None = None,
) -> AsyncIterator[AsyncSession]:
    """Route and fence tenant transactions through the control database."""
    global _tenant_connection_slots
    settings = get_settings()
    maker = get_sessionmaker()
    if tenant_id is None or staff or not settings.tenant_databases_enabled:
        async with _transaction(maker, tenant_id, staff, repeatable_read) as session:
            if closed_personal_media:
                closed = await session.scalar(
                    text(
                        "SELECT 1 FROM tenants WHERE id = :id AND status = 'deleted' "
                        "AND product = 'jalase_negar'"
                    ),
                    {"id": tenant_id},
                )
                if not closed:
                    raise TenantDatabaseUnavailable(tenant_id, "not_ready")
            yield session
        return

    # Per-tenant slot first: one tenant can never hold more than its own pool of
    # the global slots, so a busy tenant cannot starve the rest of the fleet.
    admission_timeout = (
        settings.tenant_database_pool_timeout_seconds if slot_timeout is None else slot_timeout
    )
    local_slots = _tenant_slots(tenant_id)
    await _acquire_slot(tenant_id, local_slots, admission_timeout)
    if _tenant_connection_slots is None:
        _tenant_connection_slots = asyncio.Semaphore(settings.tenant_database_pool_size)
    slots = _tenant_connection_slots
    try:
        await _acquire_slot(tenant_id, slots, admission_timeout)
    except BaseException:
        local_slots.release()
        raise
    try:
        control_started = time.perf_counter()
        async with maker() as control, control.begin():
            db_stage_seconds.labels(stage="control_tx_setup").observe(
                time.perf_counter() - control_started
            )
            if repeatable_read:
                await control.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            if not await try_tenant_lock(control, tenant_id, shared=True):
                raise TenantDatabaseUnavailable(tenant_id, "maintenance")
            resolve_started = time.perf_counter()
            engine = await _tenant_engine(
                control, tenant_id, closed_personal_media=closed_personal_media
            )
            db_stage_seconds.labels(stage="engine_resolve").observe(
                time.perf_counter() - resolve_started
            )
            if engine is None:
                await apply_rls_context(control, tenant_id)
                yield control
                return
            routed = async_sessionmaker(engine, expire_on_commit=False)
            async with _transaction(
                routed, tenant_id, staff, repeatable_read, verify_identity=True
            ) as session:
                yield session
    except DBAPIError as exc:
        sqlstate = str(getattr(exc.orig, "sqlstate", "") or "")
        if (
            exc.connection_invalidated
            or sqlstate.startswith("08")
            or sqlstate
            in {
                "53300",
                "57P01",
                "57P02",
                "57P03",
                "28P01",
                "3D000",
            }
        ):
            await invalidate_tenant_engine(tenant_id)
            raise TenantDatabaseUnavailable(tenant_id, "connection") from None
        raise
    except (TimeoutError, ConnectionError, PoolTimeoutError):
        await invalidate_tenant_engine(tenant_id)
        raise TenantDatabaseUnavailable(tenant_id, "connection") from None
    finally:
        slots.release()
        local_slots.release()


async def assert_rls_enforced() -> None:
    """A superuser or BYPASSRLS role silently disables every tenant policy (§7.2, §12)."""
    async with get_sessionmaker()() as session:
        row = (
            await session.execute(
                text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
            )
        ).one_or_none()
    if row is None:
        return
    superuser, bypass = bool(row[0]), bool(row[1])
    if not (superuser or bypass):
        return
    message = "the application database role bypasses row level security"
    if get_settings().environment == "production":
        raise RuntimeError(message)
    logger.warning(message)


async def assert_database_runtime_ready() -> None:
    async with get_engine().connect() as connection:
        await assert_age_ready(connection)


async def ping() -> dict[str, Any]:
    async with get_sessionmaker()() as session:
        await session.execute(text("SELECT 1"))
    return {"postgres": "ok"}
