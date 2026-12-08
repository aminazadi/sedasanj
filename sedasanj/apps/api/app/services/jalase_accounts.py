"""Personal Jalase-Negar accounts: one single-user tenant per mobile number."""

from __future__ import annotations

import logging
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope, session_scope, tenant_operation
from app.errors import ApiError
from app.models import (
    AiUsageEvent,
    ApiKey,
    JalaseAccountLink,
    JalaseCreditLedger,
    JalaseEarnedAchievement,
    JalaseInviteCode,
    JalasePushInstallation,
    JalaseXpEvent,
    Meeting,
    MeetingSendCancellation,
    Plan,
    PlanVersion,
    PlatformSetting,
    SocialAuthLink,
    SpeakerProfile,
    SpeakerVoiceprint,
    Subscription,
    Tenant,
    TokenGrant,
    User,
)
from app.security import generate_api_key
from app.services import audio_lifecycle, audit
from app.services.api_scopes import MOBILE_KEY_SCOPES
from app.services.signup import create_account

PRODUCT = "jalase_negar"
CHANNEL = "jalase_app"
FREE_PLAN_CODE = "jn_free"
DEFAULT_NAME = "کاربر جلسه‌نگار"
_CLEANUP_PREFIX = "jalase-account-cleanup:"
logger = logging.getLogger(__name__)


def mask_mobile(mobile: str) -> str:
    """`09123456789` -> `0912***6789`; the full number never goes into names or logs."""
    return f"{mobile[:4]}***{mobile[-4:]}" if len(mobile) >= 8 else "***"


async def create_personal_account(
    session: AsyncSession, *, mobile: str, display_name: str | None, ip: str | None
) -> tuple[Tenant, User]:
    """Create the personal tenant, its only user and the free-plan subscription."""
    name = (display_name or "").strip() or DEFAULT_NAME
    return await create_account(
        session,
        mobile=mobile,
        email=f"jn-{uuid4().hex}@accounts.sedasanj.ir",
        organization_name=f"{name} ({mask_mobile(mobile)})",
        manager_name=name,
        password=secrets.token_urlsafe(48),
        plan_code=FREE_PLAN_CODE,
        ip=ip,
        product=PRODUCT,
        signup_channel=CHANNEL,
    )


async def issue_device_key(
    session: AsyncSession,
    *,
    user: User,
    device_name: str,
    platform: str,
    app_version: str | None,
    ip: str | None,
) -> tuple[str, str, ApiKey]:
    """Create a personal mobile token; the secret is returned exactly once."""
    limit = get_settings().meeting_token_limit
    active_keys = list(
        (
            await session.execute(
                select(ApiKey)
                .where(
                    ApiKey.user_id == user.id,
                    ApiKey.kind == "mobile",
                    ApiKey.revoked_at.is_(None),
                )
                .order_by(func.coalesce(ApiKey.last_used_at, ApiKey.created_at))
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    # A personal account has no panel to revoke devices from, so the least recently used
    # device is signed out instead of refusing the new login.
    for stale in active_keys[: max(0, len(active_keys) - limit + 1)]:
        stale.revoked_at = datetime.now(UTC)
    secret, prefix, key_hash = generate_api_key()
    api_key = ApiKey(
        tenant_id=user.tenant_id,
        user_id=user.id,
        kind="mobile",
        key_hash=key_hash,
        key_prefix=prefix,
        label=device_name.strip()[:120],
        archive_format="gzip",
        scopes=list(MOBILE_KEY_SCOPES),
    )
    session.add(api_key)
    await session.flush()
    await audit.record(
        session,
        actor_type="user",
        actor_id=user.id,
        tenant_id=user.tenant_id,
        action="jalase.device.login",
        payload={"api_key_id": str(api_key.id), "platform": platform, "app_version": app_version},
        ip=ip,
    )
    return secret, prefix, api_key


async def restore_free_plan(session: AsyncSession, tenant_id: UUID, now: datetime) -> bool:
    """Put a personal account whose paid month lapsed back on the permanent free plan.

    A Jalase-Negar account never ends up without a plan: it keeps its documents and gets the
    free monthly allowance again, with an upgrade prompt in the app.  Returns True when the
    subscription was reset.
    """
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None or tenant.product != PRODUCT:
        return False
    live = (
        await session.execute(
            select(Subscription.id)
            .where(Subscription.tenant_id == tenant_id, Subscription.status == "active")
            .limit(1)
        )
    ).first()
    if live is not None:
        return False
    row = (
        await session.execute(
            select(Subscription)
            .where(Subscription.tenant_id == tenant_id)
            .order_by(Subscription.created_at.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    free = (
        await session.execute(
            select(PlanVersion)
            .join(Plan, Plan.id == PlanVersion.plan_id)
            .where(Plan.code == FREE_PLAN_CODE, PlanVersion.status == "published")
            .order_by(PlanVersion.version.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is None or free is None:
        return False
    row.plan_version_id = free.id
    row.status = "active"
    row.billing_period = "monthly"
    row.period_start = now
    row.period_end = datetime(9999, 12, 31, tzinfo=UTC)
    row.cancel_at_period_end = False
    row.next_plan_version_id = None
    row.llm_monthly_tokens = free.llm_monthly_tokens
    row.updated_at = now
    await audit.record(
        session,
        actor_type="system",
        tenant_id=tenant_id,
        action="jalase.plan_lapsed_to_free",
        payload={"subscription_id": str(row.id)},
    )
    return True


async def delete_account(*, tenant_id: UUID, user_id: UUID) -> None:
    """Close a personal account for good.

    Every key and organization link stops working, the active subscription is cancelled (a paid
    month is not refunded), and everything the account stored is removed: meetings with their
    text, segments and documents, audio, speaker profiles and voiceprints (biometric data), badge
    records, gift grants, the invite code and push installations.  The tenant row stays as
    `deleted` so payments and audit history keep their references; the mobile number and name are
    cleared so the number can sign up again.

    Tenant tables are deleted through `session_scope(tenant_id)` so the tenant's own database is
    cleaned when it is enabled; control-only tables (links, invite codes, push) are cleaned in the
    control database.
    """
    now = datetime.now(UTC)
    key = f"{_CLEANUP_PREFIX}{tenant_id}"
    async with control_session_scope() as control:
        tenant = await control.get(Tenant, tenant_id, with_for_update=True)
        user = await control.get(User, user_id, with_for_update=True)
        if (
            tenant is None
            or user is None
            or tenant.product != PRODUCT
            or user.tenant_id != tenant_id
        ):
            raise ApiError("unauthorized", "حساب پیدا نشد.")
        if tenant.status == "deleted" and await control.get(PlatformSetting, key) is None:
            return
        await control.execute(
            insert(PlatformSetting)
            .values(key=key, value=str(user_id), updated_at=now)
            .on_conflict_do_nothing()
        )
    async with tenant_operation(tenant_id) as acquired:
        if not acquired:
            raise ApiError(
                "database_unavailable",
                "درخواست حذف ثبت شد. پس از پایان عملیات جاری، وضعیت حساب را دوباره بررسی کنید.",
                retryable=True,
            )
        await _close_account(tenant_id, user_id, now)


async def _close_account(tenant_id: UUID, user_id: UUID, now: datetime) -> None:
    async with control_session_scope() as control:
        state = await control.scalar(select(Tenant.status).where(Tenant.id == tenant_id))
    if state != "deleted":
        async with session_scope(tenant_id) as session:
            await _purge_tenant_data(session, tenant_id, user_id, now)
    async with control_session_scope() as control:
        await _purge_tenant_data(control, tenant_id, user_id, now)
        await control.execute(delete(SocialAuthLink).where(SocialAuthLink.user_id == user_id))
        link_key_ids = (
            (
                await control.execute(
                    select(JalaseAccountLink.org_api_key_id).where(
                        JalaseAccountLink.personal_tenant_id == tenant_id,
                        JalaseAccountLink.status == "active",
                    )
                )
            )
            .scalars()
            .all()
        )
        if link_key_ids:
            await control.execute(
                update(ApiKey)
                .where(ApiKey.id.in_(link_key_ids), ApiKey.revoked_at.is_(None))
                .values(revoked_at=now)
            )
        await control.execute(
            update(JalaseAccountLink)
            .where(
                JalaseAccountLink.personal_tenant_id == tenant_id,
                JalaseAccountLink.status == "active",
            )
            .values(status="revoked", revoked_at=now)
        )
        await control.execute(
            delete(JalaseInviteCode).where(JalaseInviteCode.tenant_id == tenant_id)
        )
        await control.execute(
            update(JalasePushInstallation)
            .where(
                JalasePushInstallation.mobile_key_id.in_(
                    select(ApiKey.id).where(ApiKey.tenant_id == tenant_id)
                )
            )
            .values(enabled=False)
        )


async def _purge_tenant_data(
    session: AsyncSession, tenant_id: UUID, user_id: UUID, now: datetime
) -> None:
    """Delete the account's rows and clear its identity; safe to run on both copies."""
    tenant = await session.get(Tenant, tenant_id, with_for_update=True)
    user = await session.get(User, user_id, with_for_update=True)
    if tenant is None or user is None or tenant.status == "deleted":
        return
    await session.execute(
        update(ApiKey)
        .where(ApiKey.tenant_id == tenant_id, ApiKey.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await session.execute(
        update(Subscription)
        .where(
            Subscription.tenant_id == tenant_id,
            Subscription.status.in_(("active", "trialing", "pending_payment")),
        )
        .values(status="canceled")
    )
    await audio_lifecycle.stage_account_audio(session, tenant_id, now)
    await session.execute(delete(Meeting).where(Meeting.tenant_id == tenant_id))
    await session.execute(
        delete(MeetingSendCancellation).where(MeetingSendCancellation.tenant_id == tenant_id)
    )
    await session.execute(delete(SpeakerVoiceprint).where(SpeakerVoiceprint.tenant_id == tenant_id))
    await session.execute(delete(SpeakerProfile).where(SpeakerProfile.tenant_id == tenant_id))
    await session.execute(
        delete(JalaseEarnedAchievement).where(JalaseEarnedAchievement.tenant_id == tenant_id)
    )
    await session.execute(delete(JalaseXpEvent).where(JalaseXpEvent.tenant_id == tenant_id))
    await session.execute(delete(TokenGrant).where(TokenGrant.tenant_id == tenant_id))
    await session.execute(delete(AiUsageEvent).where(AiUsageEvent.tenant_id == tenant_id))
    await session.execute(
        delete(JalaseCreditLedger).where(JalaseCreditLedger.tenant_id == tenant_id)
    )
    user.mobile_number = None
    user.display_name = "حساب حذف‌شده"
    user.email = f"deleted-{user.id}@accounts.sedasanj.ir"
    tenant.status = "deleted"
    await audit.record(
        session,
        actor_type="user",
        actor_id=user_id,
        tenant_id=tenant_id,
        action="jalase.account.deleted",
    )


async def retry_account_cleanups() -> int:
    now = datetime.now(UTC)
    async with control_session_scope() as control:
        pending = (
            await control.scalars(
                select(PlatformSetting)
                .where(
                    PlatformSetting.key.startswith(_CLEANUP_PREFIX),
                    PlatformSetting.updated_at <= now,
                )
                .order_by(PlatformSetting.updated_at, PlatformSetting.key)
                .limit(25)
                .with_for_update(skip_locked=True)
            )
        ).all()
        for marker in pending:
            marker.updated_at = now + timedelta(minutes=15)
    removed = 0
    for marker in pending:
        try:
            tenant_id = UUID(marker.key.removeprefix(_CLEANUP_PREFIX))
            user_id = UUID(marker.value)
            async with tenant_operation(tenant_id) as acquired:
                if not acquired:
                    continue
                await _close_account(tenant_id, user_id, now)
                if not get_settings().storage_automatic_delete_enabled:
                    continue
                count, done = await audio_lifecycle.purge_closed_account_audio(tenant_id)
                removed += count
                if done:
                    async with control_session_scope() as control:
                        await control.execute(
                            delete(PlatformSetting).where(PlatformSetting.key == marker.key)
                        )
        except Exception as exc:  # noqa: BLE001 - unrelated accounts can still be cleaned
            logger.warning(
                "Personal account media cleanup failed",
                extra={
                    "extra_fields": {
                        "event": "storage.account_cleanup_failed",
                        "cleanup_key": marker.key,
                        "error_type": type(exc).__name__,
                    }
                },
            )
    return removed


async def admin_set_plan(
    session: AsyncSession, *, tenant_id: UUID, plan_code: str, period_days: int, now: datetime
) -> bool:
    """Move a personal account to another Jalase-Negar plan (staff action).

    A paid plan runs for `period_days` from now; the free plan has no end.  Returns False when the
    account was already on that plan version.  Only plans of this product are accepted.
    """
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None or tenant.product != PRODUCT:
        return False
    version = (
        await session.execute(
            select(PlanVersion)
            .join(Plan, Plan.id == PlanVersion.plan_id)
            .where(
                Plan.code == plan_code,
                Plan.product == PRODUCT,
                PlanVersion.status == "published",
            )
            .order_by(PlanVersion.version.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if version is None:
        raise ApiError("plan_not_found", "این پلن برای جلسه‌نگار پیدا نشد؛ کد پلن را بررسی کنید.")
    row = (
        await session.execute(
            select(Subscription)
            .where(Subscription.tenant_id == tenant_id)
            .order_by(Subscription.created_at.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if row is None:
        return False
    if row.plan_version_id == version.id and row.status == "active":
        return False
    row.plan_version_id = version.id
    row.status = "active"
    row.billing_period = "monthly"
    row.period_start = now
    row.period_end = (
        datetime(9999, 12, 31, tzinfo=UTC)
        if plan_code == FREE_PLAN_CODE
        else now + timedelta(days=period_days)
    )
    row.cancel_at_period_end = False
    row.next_plan_version_id = None
    row.llm_monthly_tokens = version.llm_monthly_tokens
    row.updated_at = now
    await audit.record(
        session,
        actor_type="system",
        tenant_id=tenant_id,
        action="jalase.plan_set_by_staff",
        payload={"subscription_id": str(row.id), "plan_code": plan_code},
    )
    return True
