import asyncio
import logging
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
from sqlalchemy.pool import NullPool

from app.config import get_settings
from app.services.apache_age import assert_age_ready
from app.services.tenant_secrets import decrypt_dsn

logger = logging.getLogger(__name__)


class TenantDatabaseUnavailable(RuntimeError):
    """The tenant's own database cannot serve this request right now.

    Raised instead of a bare `RuntimeError` so a fleet-wide loop can tell "this
    tenant is between migrations or its database is down" from a bug in the
    sweep itself: the first is skipped and named in one log line, the second
    must still fail loudly. `reason` is one of `not_ready`, `identity_mismatch`,
    `schema_revision_mismatch`.
    """

    def __init__(self, tenant_id: Any, reason: str) -> None:
        super().__init__(f"tenant database unavailable ({reason})")
        self.tenant_id = tenant_id
        self.reason = reason


_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None
_tenant_engines: OrderedDict[
    UUID, tuple[AsyncEngine, tuple[str, str, datetime | None, datetime]]
] = OrderedDict()
_tenant_connection_slots: asyncio.Semaphore | None = None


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
    await invalidate_tenant_engine(tenant_id)
    try:
        dsn = decrypt_dsn(encrypted_dsn)
    except (RuntimeError, ValueError):
        raise TenantDatabaseUnavailable(tenant_id, "credentials") from None
    engine = create_async_engine(
        dsn,
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={"timeout": get_settings().tenant_database_pool_timeout_seconds},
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
    await invalidate_tenant_engine(tenant_id)
    _tenant_engines[tenant_id] = (engine, route)
    while len(_tenant_engines) > get_settings().tenant_database_max_pools:
        _, (old_engine, _) = _tenant_engines.popitem(last=False)
        await old_engine.dispose()
    return engine


async def invalidate_tenant_engine(tenant_id: UUID) -> None:
    cached = _tenant_engines.pop(tenant_id, None)
    if cached is not None:
        await cached[0].dispose()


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
    await session.execute(
        text("SELECT set_config('app.tenant_id', :tenant, true)"),
        {"tenant": str(tenant_id) if tenant_id else ""},
    )
    await session.execute(
        text("SELECT set_config('app.staff', :staff, true)"),
        {"staff": "on" if staff else "off"},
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
            yield session
            await session.commit()
        except BaseException:
            await session.rollback()
            raise


@asynccontextmanager
async def session_scope(
    tenant_id: UUID | None = None,
    *,
    staff: bool = False,
    repeatable_read: bool = False,
    closed_personal_media: bool = False,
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

    if _tenant_connection_slots is None:
        _tenant_connection_slots = asyncio.Semaphore(settings.tenant_database_pool_size)
    slots = _tenant_connection_slots
    try:
        await asyncio.wait_for(slots.acquire(), settings.tenant_database_pool_timeout_seconds)
    except TimeoutError:
        raise TenantDatabaseUnavailable(tenant_id, "capacity") from None
    try:
        async with maker() as control, control.begin():
            if repeatable_read:
                await control.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            if not await try_tenant_lock(control, tenant_id, shared=True):
                raise TenantDatabaseUnavailable(tenant_id, "maintenance")
            engine = await _tenant_engine(
                control, tenant_id, closed_personal_media=closed_personal_media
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
