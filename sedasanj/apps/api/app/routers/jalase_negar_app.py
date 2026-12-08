"""Routes of the stand-alone Jalase-Negar app: phone sign-in and the signed-in user's data."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, File, Form, Header, Query, Request, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import control_session_scope, session_scope
from app.deps import MeetingsKeyDep, PublicSession, client_ip
from app.errors import ApiError
from app.models import (
    ApiKey,
    AudioObject,
    Invoice,
    JalaseOutputType,
    Meeting,
    MeetingChunk,
    MeetingDocument,
    MeetingDocumentVersion,
    MeetingSegment,
    MeetingSendCancellation,
    Order,
    OrderItem,
    PaymentAttempt,
    Plan,
    PlanVersion,
    Subscription,
    Tenant,
    TokenGrant,
    TokenPackage,
    User,
)
from app.routers import phone_auth, token_packages
from app.routers.meetings import _minutes_markdown, _minutes_out, _selected_minutes
from app.schemas import MeetingPairIn
from app.security import hash_refresh_token
from app.services import (
    audit,
    commerce,
    diarization_proxy,
    document_docx,
    document_pdf,
    entitlements,
    invoice_pdf,
    jalase_accounts,
    jalase_billing,
    jalase_ledger,
    jalase_links,
    jalase_output_types,
    jalase_rewards,
    meeting_documents,
    meeting_ingest,
    meeting_output,
    payments,
    platform,
    ratelimit,
    sms_notify,
    storage_store,
    store_billing,
    token_quota,
)
from app.services.audio_lifecycle import has_audio_reference, retire_audio
from app.services.meeting_audio import assembled_meeting_audio_file, diarization_upload_name
from app.services.phone_identity import mobile_accounts, normalize_mobile
from app.services.storage_inventory import StorageObservation, storage_observation

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/jalase-negar", tags=["jalase-negar-app"])

Platform = Literal["android", "ios", "windows", "macos", "linux", "web"]


class AuthRequest(BaseModel):
    mobile: str = Field(min_length=10, max_length=32)


class AuthVerify(BaseModel):
    otp_id: UUID
    code: str = Field(pattern=r"^[0-9]{6}$")


class AuthComplete(BaseModel):
    verified_token: str = Field(min_length=40, max_length=256)
    display_name: str | None = Field(default=None, min_length=2, max_length=80)
    device_name: str = Field(min_length=1, max_length=80)
    platform: Platform
    app_version: str | None = Field(default=None, max_length=40)


class ProfileUpdate(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)


class SubscriptionChange(BaseModel):
    plan_code: str = Field(min_length=2, max_length=32)


async def _require_open(session: PublicSession) -> None:
    if not await platform.jalase_standalone_enabled(session):
        raise ApiError(
            "jalase_signup_disabled",
            "ثبت‌نام مستقل جلسه‌نگار هنوز فعال نشده است؛ با کد جفت‌سازی سازمان وارد شوید.",
        )


@router.post("/auth/request", status_code=status.HTTP_201_CREATED)
async def auth_request(
    payload: AuthRequest, request: Request, session: PublicSession
) -> dict[str, object]:
    await _require_open(session)
    return await phone_auth.request_otp(session, normalize_mobile(payload.mobile), request)


@router.post("/auth/verify")
async def auth_verify(payload: AuthVerify, request: Request) -> dict[str, object]:
    result = await phone_auth.verify_otp_grant(
        phone_auth.PhoneVerify(otp_id=payload.otp_id, code=payload.code),
        request,
        product=jalase_accounts.PRODUCT,
    )
    accounts = result.get("accounts")
    return {
        "verified_token": result["verified_token"],
        "has_account": bool(accounts),
    }


def _renewable_end(value: datetime | None) -> datetime | None:
    """The term end a client can show, or None for the perpetual free plan.

    A Jalase-Negar personal account always has a plan, and the free one never lapses: its
    subscription row is written with a year-9999 sentinel.  That is not a renewal date, and the
    app cannot render it at all (its Jalali formatter only computes Gregorian years 560-3798),
    so every date this API hands out goes through this helper.
    """
    if value is None or value.year >= commerce.PERMANENT_YEAR:
        return None
    return value


def _plan_view(plan: Plan, version: PlanVersion, subscription: Subscription) -> dict[str, object]:
    return {
        "code": plan.code,
        "name": plan.name,
        "status": subscription.status,
        "monthly_minutes": version.intro_minutes,
        "period_end": _renewable_end(subscription.period_end),
    }


@router.post("/auth/complete", status_code=status.HTTP_201_CREATED)
async def auth_complete(payload: AuthComplete, request: Request) -> dict[str, object]:
    await ratelimit.enforce(f"jn-complete:{hash_refresh_token(payload.verified_token)}", 10, 600)
    ip = client_ip(request)
    async with control_session_scope() as session:
        if not await platform.jalase_standalone_enabled(session):
            raise ApiError(
                "jalase_signup_disabled",
                "ثبت‌نام مستقل جلسه‌نگار هنوز فعال نشده است؛ با کد جفت‌سازی سازمان وارد شوید.",
            )
        row = await phone_auth.lock_verified_phone(
            session, payload.verified_token, error_code="unauthorized"
        )
        accounts = await mobile_accounts(session, row.mobile, product=jalase_accounts.PRODUCT)
        created = not accounts
        if accounts:
            user, tenant = accounts[0]
            if tenant.status != "active":
                raise ApiError(
                    "tenant_suspended", "حساب فعال نیست؛ با پشتیبانی جلسه‌نگار تماس بگیرید."
                )
        else:
            tenant, user = await jalase_accounts.create_personal_account(
                session, mobile=row.mobile, display_name=payload.display_name, ip=ip
            )
        row.consumed_at = datetime.now(UTC)
        secret, prefix, _key = await jalase_accounts.issue_device_key(
            session,
            user=user,
            device_name=payload.device_name,
            platform=payload.platform,
            app_version=payload.app_version,
            ip=ip,
        )
        await audit.record(
            session,
            actor_type="user",
            actor_id=user.id,
            tenant_id=tenant.id,
            action="jalase.signup" if created else "jalase.login",
            ip=ip,
        )
        welcome = (row.mobile, user.display_name or "", tenant.id) if created else None
        result = {
            "token": secret,
            "token_prefix": prefix,
            "created": created,
            # Stable ids: the app keys local meetings and people by these, never by the
            # display name (two accounts can share a name).
            "tenant_id": str(tenant.id),
            "user_id": str(user.id),
            "user": {
                "display_name": user.display_name,
                "mobile": jalase_accounts.mask_mobile(row.mobile),
            },
        }
    if welcome is not None:
        # After the commit, so the tenant row exists; a missing or disabled template skips it.
        await sms_notify.enqueue(
            "jalase_welcome",
            welcome[0],
            {"NAME": welcome[1]},
            f"jalase-welcome:{welcome[2]}",
            tenant_id=welcome[2],
        )
    return result


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def auth_logout(principal: MeetingsKeyDep) -> None:
    """Revoke the token the app is using; it stops working immediately."""
    async with control_session_scope() as session:
        await session.execute(
            update(ApiKey)
            .where(ApiKey.id == principal.id, ApiKey.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )


@router.get("/me/sessions")
async def list_sessions(principal: MeetingsKeyDep) -> dict[str, object]:
    """Phones signed in to this personal account, newest activity first."""
    assert principal.tenant_id is not None and principal.user_id is not None
    async with control_session_scope() as session:
        rows = (
            await session.execute(
                select(ApiKey)
                .where(
                    ApiKey.tenant_id == principal.tenant_id,
                    ApiKey.user_id == principal.user_id,
                    ApiKey.kind == "mobile",
                    ApiKey.revoked_at.is_(None),
                )
                .order_by(ApiKey.last_used_at.desc().nulls_last(), ApiKey.created_at.desc())
            )
        ).scalars()
        items = [
            {
                "id": str(row.id),
                "label": row.label,
                "prefix": row.key_prefix,
                "created_at": row.created_at,
                "last_used_at": row.last_used_at,
                "current": row.id == principal.id,
            }
            for row in rows
        ]
    return {"items": items}


@router.delete("/me/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_session(session_id: UUID, principal: MeetingsKeyDep) -> None:
    """Sign one phone out. Revoking the current one ends this session too."""
    assert principal.tenant_id is not None and principal.user_id is not None
    async with control_session_scope() as session:
        key = (
            await session.execute(
                select(ApiKey).where(
                    ApiKey.id == session_id,
                    ApiKey.tenant_id == principal.tenant_id,
                    ApiKey.user_id == principal.user_id,
                    ApiKey.kind == "mobile",
                    ApiKey.revoked_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if key is None:
            raise ApiError("not_found", "این دستگاه پیدا نشد یا قبلاً خارج شده است.")
        key.revoked_at = datetime.now(UTC)


@router.get("/me")
async def me(principal: MeetingsKeyDep) -> dict[str, object]:
    assert principal.tenant_id is not None and principal.user_id is not None
    # The subscription, balance and usage live with the tenant's own data, so read them from the
    # tenant database when it is enabled instead of the control copy.
    async with session_scope(principal.tenant_id) as session:
        user = await session.get(User, principal.user_id)
        tenant = await session.get(Tenant, principal.tenant_id)
        if user is None or tenant is None:
            raise ApiError("unauthorized", "user no longer exists")
        row = (
            await session.execute(
                select(Subscription, PlanVersion, Plan)
                .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
                .join(Plan, Plan.id == PlanVersion.plan_id)
                .where(Subscription.tenant_id == tenant.id, Subscription.status == "active")
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).first()
        # The 9999 sentinel on the free plan is not a renewal date; report no reset instead.
        usage = await jalase_billing.usage(session, tenant.id)
        remaining_seconds = (
            0 if usage.get("unlimited") else int(float(usage.get("remaining_hours") or 0) * 3600)
        )
    return {
        "product": tenant.product,
        "tenant_id": str(tenant.id),
        "user_id": str(user.id),
        "user": {
            "display_name": user.display_name,
            "mobile": jalase_accounts.mask_mobile(user.mobile_number or ""),
        },
        "plan": _plan_view(row[2], row[1], row[0]) if row else None,
        "remaining_seconds": remaining_seconds,
        "usage": usage,
    }


@router.patch("/me")
async def update_me(payload: ProfileUpdate, principal: MeetingsKeyDep) -> dict[str, object]:
    assert principal.user_id is not None and principal.tenant_id is not None
    # The name is shown by GET /me, which reads the tenant's own copy of the user.
    async with session_scope(principal.tenant_id) as session:
        user = await session.get(User, principal.user_id, with_for_update=True)
        if user is None:
            raise ApiError("unauthorized", "user no longer exists")
        user.display_name = payload.display_name.strip()
        return {"display_name": user.display_name}


class AccountDelete(BaseModel):
    model_config = {"extra": "forbid"}
    verified_token: str = Field(min_length=40, max_length=256)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    payload: AccountDelete, request: Request, principal: MeetingsKeyDep
) -> Response:
    """Delete the account for good; needs a fresh SMS verification of the account's own number."""
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-delete:{user_id}", 5, 3600)
    async with control_session_scope() as session:
        row = await phone_auth.lock_verified_phone(
            session, payload.verified_token, error_code="unauthorized"
        )
        user = await session.get(User, user_id)
        if user is None or _digits(user.mobile_number or "") != _digits(row.mobile):
            raise ApiError(
                "account_delete_mismatch",
                "شمارهٔ تأییدشده با شمارهٔ این حساب یکی نیست؛ با همان شماره کد بگیرید.",
            )
        row.consumed_at = datetime.now(UTC)
    await jalase_accounts.delete_account(tenant_id=tenant_id, user_id=user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _digits(mobile: str) -> str:
    """Last ten digits of a number, in Latin digits, so 0912…, 98912… and Persian digits match."""
    latin = mobile.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    return "".join(c for c in latin if c.isdigit())[-10:]


@router.get("/meetings")
async def list_my_meetings(
    principal: MeetingsKeyDep,
    page: Annotated[int, Query(ge=1, le=100000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict[str, object]:
    tenant_id, user_id = _meeting_owner(principal)
    stmt = select(Meeting).where(Meeting.tenant_id == tenant_id, Meeting.owner_user_id == user_id)
    async with session_scope(tenant_id) as session:
        total = int(
            (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
        )
        rows = (
            (
                await session.execute(
                    stmt.order_by(Meeting.started_at.desc(), Meeting.id.desc())
                    .limit(page_size)
                    .offset((page - 1) * page_size)
                )
            )
            .scalars()
            .all()
        )
        return {
            "total": total,
            "page": page,
            "items": [
                {
                    "id": str(m.id),
                    "client_meeting_id": str(m.client_meeting_id),
                    "output_type_code": m.output_type_code,
                    "title": m.title,
                    "status": m.status,
                    "started_at": m.started_at,
                    "duration_ms": m.duration_ms,
                    "progress_pct": m.progress_pct,
                    "error_code": m.error_code,
                }
                for m in rows
            ],
        }


@router.get("/meetings/{meeting_id}/transcript")
async def read_meeting_transcript(meeting_id: UUID, principal: MeetingsKeyDep) -> dict[str, str]:
    tenant_id, user_id = _meeting_owner(principal)
    async with session_scope(tenant_id) as session:
        await _owned_meeting(session, tenant_id, user_id, meeting_id)
        lines = (
            await session.scalars(
                select(MeetingSegment.text)
                .where(MeetingSegment.meeting_id == meeting_id)
                .order_by(MeetingSegment.t_start_ms, MeetingSegment.id)
            )
        ).all()
    return {"text": "\n".join(lines)}


@router.delete("/meetings/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_meeting(
    meeting_id: UUID, request: Request, principal: MeetingsKeyDep
) -> Response:
    """Delete a personal meeting for good: text, segments, documents and its audio.

    The app has no panel, so this is the only way a personal user can remove what was uploaded.
    Any held credit block is released first, so a discarded meeting cannot keep the month locked.
    """
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        meeting = (
            await session.execute(
                select(Meeting)
                .where(
                    Meeting.id == meeting_id,
                    Meeting.tenant_id == tenant_id,
                    Meeting.owner_user_id == user_id,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if meeting is None:
            raise ApiError("meeting_not_found", "جلسه پیدا نشد؛ فهرست را تازه کنید.")
        await _delete_personal_meeting(session, meeting, request, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/meetings/by-client/{client_meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_client_meeting(
    client_meeting_id: UUID, request: Request, principal: MeetingsKeyDep
) -> Response:
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        await meeting_ingest.lock_client_meeting(session, tenant_id, client_meeting_id)
        canceled = await session.get(MeetingSendCancellation, (tenant_id, client_meeting_id))
        if canceled is not None and canceled.owner_user_id != user_id:
            raise ApiError("meeting_not_found", "جلسه پیدا نشد؛ فهرست را تازه کنید.")
        meeting = await session.scalar(
            select(Meeting)
            .where(Meeting.tenant_id == tenant_id, Meeting.client_meeting_id == client_meeting_id)
            .with_for_update()
        )
        if meeting is not None and meeting.owner_user_id != user_id:
            raise ApiError("meeting_not_found", "جلسه پیدا نشد؛ فهرست را تازه کنید.")
        if canceled is None:
            session.add(
                MeetingSendCancellation(
                    tenant_id=tenant_id, client_meeting_id=client_meeting_id, owner_user_id=user_id
                )
            )
        if meeting is not None:
            await _delete_personal_meeting(session, meeting, request, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _delete_personal_meeting(
    session: AsyncSession, meeting: Meeting, request: Request, principal: MeetingsKeyDep
) -> None:
    tenant_id, user_id = meeting.tenant_id, meeting.owner_user_id
    await meeting_ingest.release_meeting(session, meeting)
    audio_ids = set(
        (
            await session.execute(
                select(MeetingChunk.audio_id).where(
                    MeetingChunk.meeting_id == meeting.id,
                    MeetingChunk.audio_id.is_not(None),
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
                        AudioObject.tenant_id == tenant_id,
                        AudioObject.id.in_(audio_ids),
                        ~has_audio_reference(tenant_id, other_than_meeting=meeting.id),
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
        actor_id=user_id,
        tenant_id=tenant_id,
        action="meeting.delete",
        payload={"meeting_id": str(meeting.id), "source": "jalase_app"},
        ip=client_ip(request),
    )
    await session.execute(delete(Meeting).where(Meeting.id == meeting.id))


def _diarization_status_prefix(meeting_id: UUID) -> str:
    return f"/v1/jalase-negar/meetings/{meeting_id}/diarize"


@router.post("/meetings/{meeting_id}/diarize", status_code=status.HTTP_202_ACCEPTED)
async def diarize_my_meeting(
    meeting_id: UUID,
    principal: MeetingsKeyDep,
    num_speakers: Annotated[int | None, Query(ge=1, le=10)] = None,
) -> dict[str, object]:
    """Send a personal meeting's audio to the configured server-side diarizer."""
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        await _owned_meeting(session, tenant_id, user_id, meeting_id)
    runtime = await diarization_proxy.resolve_runtime()

    async with assembled_meeting_audio_file(tenant_id, meeting_id) as (path, filename):
        return await diarization_proxy.post_audio(
            meeting_id=meeting_id,
            path=path,
            filename=filename,
            num_speakers=num_speakers,
            status_prefix=_diarization_status_prefix(meeting_id),
            runtime=runtime,
        )


@router.post("/meetings/{meeting_id}/diarize/audio", status_code=status.HTTP_202_ACCEPTED)
async def diarize_my_meeting_audio(
    meeting_id: UUID,
    principal: MeetingsKeyDep,
    file: Annotated[UploadFile, File(description="Whole-meeting WAV recorded on the device.")],
    num_speakers: Annotated[int | None, Form(ge=1, le=10)] = None,
) -> dict[str, object]:
    """Diarize a WAV the app already has, before its chunks finish uploading."""
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        await _owned_meeting(session, tenant_id, user_id, meeting_id)
    runtime = await diarization_proxy.resolve_runtime()

    async with diarization_proxy.spooled_upload(file, prefix=f"diarize-{meeting_id}-") as path:
        return await diarization_proxy.post_audio(
            meeting_id=meeting_id,
            path=path,
            filename=diarization_upload_name(meeting_id),
            num_speakers=num_speakers,
            status_prefix=_diarization_status_prefix(meeting_id),
            runtime=runtime,
        )


@router.get("/meetings/{meeting_id}/diarize/{task_id}")
async def diarize_my_meeting_task(
    meeting_id: UUID,
    task_id: str,
    principal: MeetingsKeyDep,
) -> dict[str, object]:
    """Poll a diarization task and attach its segments once aiservice finishes."""
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        await _owned_meeting(session, tenant_id, user_id, meeting_id)
    runtime = await diarization_proxy.resolve_runtime()
    return await diarization_proxy.task_payload(
        meeting_id=meeting_id,
        task_id=task_id,
        status_prefix=_diarization_status_prefix(meeting_id),
        runtime=runtime,
    )


def _minutes_state(meeting: Meeting) -> dict[str, object]:
    """What the app needs to tell "still being made" from "done" and "stopped".

    The app polls this route while the minutes tab is open, so `processing`,
    `progress_pct`, `progress_detail` and `error_code` are sent with the
    Markdown: without them a meeting whose minutes are still being built is
    indistinguishable from one that will never have any.
    """
    return {
        "status": meeting.status,
        # The two states the pipeline is still working through; a failed or
        # cancelled meeting is neither of them.
        "processing": meeting.status in ("receiving", "processing"),
        "progress_pct": meeting.progress_pct,
        "progress_detail": meeting.progress_detail,
        "error_code": meeting.error_code,
    }


@router.post("/meetings/{meeting_id}/retry", status_code=status.HTTP_202_ACCEPTED)
async def retry_my_meeting(
    meeting_id: UUID, request: Request, principal: MeetingsKeyDep
) -> dict[str, str]:
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        meeting = await _owned_meeting(session, tenant_id, user_id, meeting_id, lock=True)
        output = await meeting_output.retry(session, meeting)
        await audit.record(
            session,
            actor_type="api_key",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="meeting.retry",
            payload={"meeting_id": str(meeting_id), "source": "jalase_app"},
            ip=client_ip(request),
        )
    await meeting_output.dispatch(tenant_id, meeting_id, output)
    return {"status": "processing"}


@router.get("/meetings/{meeting_id}/minutes")
async def my_meeting_minutes(meeting_id: UUID, principal: MeetingsKeyDep) -> dict[str, object]:
    """The selected minutes as Markdown, so the app can show and store them."""
    assert principal.tenant_id is not None and principal.user_id is not None
    async with session_scope(principal.tenant_id) as session:
        meeting = (
            await session.execute(
                select(Meeting).where(
                    Meeting.id == meeting_id,
                    Meeting.tenant_id == principal.tenant_id,
                    Meeting.owner_user_id == principal.user_id,
                )
            )
        ).scalar_one_or_none()
        if meeting is None:
            raise ApiError("meeting_not_found", "جلسه پیدا نشد.")
        minutes = await _selected_minutes(session, meeting.id)
        state = _minutes_state(meeting)
        if minutes is None:
            return {**state, "version": None, "markdown": None}
        out = _minutes_out(minutes)
        return {
            **state,
            "version": out.version,
            "markdown": _minutes_markdown(out),
            "structured": out.structured,
        }


@router.get("/output-types")
async def output_types(principal: MeetingsKeyDep) -> dict[str, object]:
    """Conversion categories the admin published, with thumbnails and the input fields to ask."""
    assert principal.tenant_id is not None
    async with control_session_scope() as session:
        return {"items": await jalase_output_types.published_catalog(session)}


class DocumentItem(BaseModel):
    output_type: str = Field(min_length=2, max_length=40)
    input_values: dict[str, str] = Field(default_factory=dict)
    note: str = Field(default="", max_length=500)


class DocumentsCreate(BaseModel):
    items: list[DocumentItem] = Field(min_length=1, max_length=5)


class DocumentRegenerate(BaseModel):
    input_values: dict[str, str] | None = None
    note: str | None = Field(default=None, max_length=500)


class DocumentEdit(BaseModel):
    markdown: str = Field(min_length=1, max_length=200_000)


MAX_DOCUMENT_VERSIONS = 50


def _meeting_owner(principal: MeetingsKeyDep) -> tuple[UUID, UUID]:
    if principal.tenant_id is None or principal.user_id is None:
        raise ApiError("forbidden", "برای مشاهدهٔ خروجی جلسه با حساب مربوط به جلسه وارد شوید.")
    return principal.tenant_id, principal.user_id


async def _personal(principal: MeetingsKeyDep) -> tuple[UUID, UUID]:
    """The tenant and user of a personal Jalase-Negar account.

    An organization's pairing key also carries a `user_id`, so checking only that is not enough:
    progress, invites, plans and the like belong to the personal account, not the organization.
    """
    if principal.tenant_id is None or principal.user_id is None:
        raise ApiError(
            "forbidden",
            "این بخش فقط برای حساب شخصی جلسه‌نگار است؛ با شمارهٔ موبایل وارد شوید.",
        )
    async with control_session_scope() as session:
        tenant = await session.get(Tenant, principal.tenant_id)
    if tenant is None or tenant.product != jalase_accounts.PRODUCT:
        raise ApiError(
            "forbidden",
            "این بخش فقط برای حساب شخصی جلسه‌نگار است؛ با شمارهٔ موبایل وارد شوید.",
        )
    return principal.tenant_id, principal.user_id


async def _require_plan_hours(session: AsyncSession, tenant_id: UUID) -> None:
    """Refuse new AI work once the plan's hours and any bought hours are used up.

    The app also hides the output of such an account, but the server must not rely on that:
    without this check anyone could keep making documents past their plan.
    """
    try:
        await token_quota.require_budget(session, tenant_id)
    except ApiError as exc:
        if exc.code != "token_quota_exceeded":
            raise
        raise ApiError(
            "token_quota_exceeded",
            "ساعت پلن این حساب تمام شده است؛ از بخش «پلن و مصرف» پلن بگیرید یا ساعت شارژ کنید.",
        ) from exc


def _document_out(document: MeetingDocument, selected: int | None = None) -> dict[str, object]:
    return {
        "id": str(document.id),
        "meeting_id": str(document.meeting_id),
        "output_type": document.output_type_code,
        "output_type_version": document.output_type_version,
        "status": document.status,
        "progress_pct": document.progress_pct,
        "error_code": document.error_code,
        "input_values": document.input_values,
        "note": document.user_note,
        "selected_version": selected,
        "updated_at": document.updated_at,
    }


async def _owned_meeting(
    session: AsyncSession, tenant_id: UUID, user_id: UUID, meeting_id: UUID, *, lock: bool = False
) -> Meeting:
    stmt = select(Meeting).where(
        Meeting.id == meeting_id,
        Meeting.tenant_id == tenant_id,
        Meeting.owner_user_id == user_id,
    )
    if lock:
        stmt = stmt.with_for_update()
    meeting = (await session.execute(stmt)).scalar_one_or_none()
    if meeting is None:
        raise ApiError("meeting_not_found", "جلسه پیدا نشد.")
    return meeting


async def _owned_document(
    session: AsyncSession, tenant_id: UUID, user_id: UUID, document_id: UUID, *, lock: bool = False
) -> MeetingDocument:
    statement = (
        select(MeetingDocument)
        .join(Meeting, Meeting.id == MeetingDocument.meeting_id)
        .where(
            MeetingDocument.id == document_id,
            MeetingDocument.tenant_id == tenant_id,
            Meeting.owner_user_id == user_id,
        )
    )
    if lock:
        statement = statement.with_for_update(of=MeetingDocument)
    document = (await session.execute(statement)).scalar_one_or_none()
    if document is None:
        raise ApiError("document_not_found", "سند پیدا نشد.")
    return document


async def _selected_version(
    session: AsyncSession, document_id: UUID
) -> MeetingDocumentVersion | None:
    return (
        await session.execute(
            select(MeetingDocumentVersion).where(
                MeetingDocumentVersion.document_id == document_id,
                MeetingDocumentVersion.is_selected.is_(True),
            )
        )
    ).scalar_one_or_none()


@router.post("/meetings/{meeting_id}/documents", status_code=status.HTTP_201_CREATED)
async def create_documents(
    meeting_id: UUID, payload: DocumentsCreate, principal: MeetingsKeyDep
) -> dict[str, object]:
    """Start one document per chosen output type; asking again for a type returns its document."""
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-doc:{user_id}", 30, 3600)
    codes = [item.output_type for item in payload.items]
    if len(set(codes)) != len(codes):
        raise ApiError("document_input_invalid", "یک دسته را فقط یک بار انتخاب کنید.")
    prepared: list[tuple[DocumentItem, int, dict[str, str]]] = []
    async with control_session_scope() as control:
        for item in payload.items:
            output_type, version = await jalase_output_types.published_version(
                control, item.output_type
            )
            if output_type.builtin:
                raise ApiError(
                    "document_input_invalid",
                    "صورت‌جلسه به‌صورت خودکار ساخته می‌شود؛ آن را در فهرست انتخاب نکنید.",
                )
            values = jalase_output_types.validate_input_values(
                version.input_fields, item.input_values
            )
            prepared.append((item, version.version, values))
    queued: list[UUID] = []
    async with session_scope(tenant_id) as session:
        await _owned_meeting(session, tenant_id, user_id, meeting_id)
        await _require_plan_hours(session, tenant_id)
        has_text = (
            await session.execute(
                select(MeetingSegment.id).where(MeetingSegment.meeting_id == meeting_id).limit(1)
            )
        ).first()
        if has_text is None:
            raise ApiError(
                "meeting_transcript_missing",
                "متنی برای این جلسه به سرور نرسیده است؛ در اپ «ارسال متن این جلسه» را بزنید.",
            )
        out: list[dict[str, object]] = []
        for item, version_number, values in prepared:
            document, should_enqueue = await meeting_documents.create_and_enqueue(
                session,
                tenant_id=tenant_id,
                meeting_id=meeting_id,
                code=item.output_type,
                version_number=version_number,
                input_values=values,
                note=item.note.strip(),
            )
            if should_enqueue:
                queued.append(document.id)
            selected = await _selected_version(session, document.id)
            out.append(_document_out(document, selected.version if selected else None))
    for document_id in queued:
        await meeting_documents.enqueue_document(tenant_id, document_id)
    return {"items": out}


@router.get("/meetings/{meeting_id}/documents")
async def list_documents(meeting_id: UUID, principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, user_id = _meeting_owner(principal)
    async with session_scope(tenant_id) as session:
        await _owned_meeting(session, tenant_id, user_id, meeting_id)
        rows = (
            (
                await session.execute(
                    select(MeetingDocument)
                    .where(MeetingDocument.meeting_id == meeting_id)
                    .order_by(MeetingDocument.created_at)
                )
            )
            .scalars()
            .all()
        )
        items = []
        for document in rows:
            selected = await _selected_version(session, document.id)
            items.append(_document_out(document, selected.version if selected else None))
        return {"items": items}


@router.get("/documents")
async def list_all_documents(
    principal: MeetingsKeyDep,
    q: str | None = None,
    offset: int = 0,
    limit: int = 30,
) -> dict[str, object]:
    """Every document of the personal account, newest first, for the library."""
    tenant_id, user_id = await _personal(principal)
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    async with session_scope(tenant_id) as session:
        where = [MeetingDocument.tenant_id == tenant_id, Meeting.owner_user_id == user_id]
        term = (q or "").strip()
        if term:
            where.append(Meeting.title.ilike(f"%{term}%"))
        total = int(
            (
                await session.execute(
                    select(func.count())
                    .select_from(MeetingDocument)
                    .join(Meeting, Meeting.id == MeetingDocument.meeting_id)
                    .where(*where)
                )
            ).scalar_one()
        )
        rows = (
            await session.execute(
                select(MeetingDocument, Meeting.title)
                .join(Meeting, Meeting.id == MeetingDocument.meeting_id)
                .where(*where)
                .order_by(MeetingDocument.updated_at.desc())
                .offset(offset)
                .limit(limit)
            )
        ).all()
        items = []
        for document, meeting_title in rows:
            items.append({**_document_out(document), "meeting_title": meeting_title})
        return {"total": total, "items": items}


@router.get("/documents/{document_id}")
async def get_document(document_id: UUID, principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, user_id = _meeting_owner(principal)
    async with session_scope(tenant_id) as session:
        document = await _owned_document(session, tenant_id, user_id, document_id)
        versions = (
            (
                await session.execute(
                    select(MeetingDocumentVersion)
                    .where(MeetingDocumentVersion.document_id == document_id)
                    .order_by(MeetingDocumentVersion.version.desc())
                )
            )
            .scalars()
            .all()
        )
        chosen = next((v for v in versions if v.is_selected), None)
        return {
            **_document_out(document, chosen.version if chosen else None),
            "markdown": chosen.markdown if chosen else None,
            "versions": [
                {
                    "version": v.version,
                    "source": v.source,
                    "selected": v.is_selected,
                    "created_at": v.created_at,
                }
                for v in versions
            ],
        }


async def _new_version_count(session: AsyncSession, document_id: UUID) -> int:
    return int(
        (
            await session.execute(
                select(func.coalesce(func.max(MeetingDocumentVersion.version), 0)).where(
                    MeetingDocumentVersion.document_id == document_id
                )
            )
        ).scalar_one()
    )


@router.patch("/documents/{document_id}")
async def edit_document(
    document_id: UUID, payload: DocumentEdit, principal: MeetingsKeyDep
) -> dict[str, object]:
    """Save the user's edit as a new selected version; earlier versions stay."""
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        document = await _owned_document(session, tenant_id, user_id, document_id, lock=True)
        if document.status != "done":
            raise ApiError(
                "document_input_invalid", "سند هنوز آماده نیست؛ پس از ساخت آن را ویرایش کنید."
            )
        latest = await _new_version_count(session, document_id)
        if latest >= MAX_DOCUMENT_VERSIONS:
            raise ApiError(
                "document_input_invalid",
                "تعداد نسخه‌های این سند به سقف رسیده است؛ سند را دوباره بسازید.",
            )
        await session.execute(
            update(MeetingDocumentVersion)
            .where(MeetingDocumentVersion.document_id == document_id)
            .values(is_selected=False)
        )
        session.add(
            MeetingDocumentVersion(
                tenant_id=tenant_id,
                document_id=document_id,
                version=latest + 1,
                markdown=payload.markdown.strip() + "\n",
                source="user_edit",
                is_selected=True,
            )
        )
        document.updated_at = datetime.now(UTC)
        return {"version": latest + 1}


@router.post("/documents/{document_id}/versions/{version}/select")
async def select_document_version(
    document_id: UUID, version: int, principal: MeetingsKeyDep
) -> dict[str, object]:
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        await _owned_document(session, tenant_id, user_id, document_id, lock=True)
        target = await session.get(MeetingDocumentVersion, (document_id, version))
        if target is None:
            raise ApiError("document_not_found", "این نسخه پیدا نشد.")
        await session.execute(
            update(MeetingDocumentVersion)
            .where(MeetingDocumentVersion.document_id == document_id)
            .values(is_selected=False)
        )
        target.is_selected = True
        return {"version": version}


@router.post("/documents/{document_id}/regenerate")
async def regenerate_document(
    document_id: UUID, payload: DocumentRegenerate, principal: MeetingsKeyDep
) -> dict[str, object]:
    """Make a new model version with the type's current published prompt."""
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-doc:{user_id}", 30, 3600)
    async with session_scope(tenant_id) as session:
        document = await _owned_document(session, tenant_id, user_id, document_id, lock=True)
        await _require_plan_hours(session, tenant_id)
        if document.status in ("queued", "running"):
            raise ApiError("document_input_invalid", "این سند در حال ساخت است؛ کمی صبر کنید.")
        code = document.output_type_code
    async with control_session_scope() as control:
        _type, version = await jalase_output_types.published_version(control, code)
        values = (
            jalase_output_types.validate_input_values(version.input_fields, payload.input_values)
            if payload.input_values is not None
            else None
        )
        version_number = version.version
    async with session_scope(tenant_id) as session:
        document = await _owned_document(session, tenant_id, user_id, document_id, lock=True)
        document.output_type_version = version_number
        if values is not None:
            document.input_values = values
        if payload.note is not None:
            document.user_note = payload.note.strip()
        await meeting_documents.reopen(session, document)
        out = _document_out(document)
    await meeting_documents.enqueue_document(tenant_id, document_id)
    return out


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: UUID, principal: MeetingsKeyDep) -> None:
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        document = await _owned_document(session, tenant_id, user_id, document_id, lock=True)
        await session.delete(document)


DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get("/documents/{document_id}/export")
async def export_document(
    document_id: UUID,
    principal: MeetingsKeyDep,
    export_format: Annotated[Literal["pdf", "docx"], Query(alias="format")] = "pdf",
) -> Response:
    """The selected version as a PDF or Word file (private, never cached)."""
    tenant_id, user_id = _meeting_owner(principal)
    await ratelimit.enforce(f"jn-export:{user_id}", 60, 3600)
    async with session_scope(tenant_id) as session:
        document = await _owned_document(session, tenant_id, user_id, document_id)
        chosen = await _selected_version(session, document_id)
        if document.status != "done" or chosen is None:
            raise ApiError(
                "document_not_found", "سند هنوز آماده نیست؛ پس از ساخت آن را دریافت کنید."
            )
        markdown, code, meeting_id = chosen.markdown, document.output_type_code, document.meeting_id
        meeting = await session.get(Meeting, meeting_id)
        meeting_title = (meeting.title if meeting else None) or "جلسه"
    async with control_session_scope() as control:
        row = (
            await control.execute(
                select(JalaseOutputType.title_fa).where(JalaseOutputType.code == code)
            )
        ).scalar_one_or_none()
    kind = row or code
    first = markdown.strip().splitlines()[0] if markdown.strip() else ""
    title = first.lstrip("# ").strip() if first.startswith("#") else kind
    if export_format == "docx":
        content = document_docx.render(markdown)
        headers = {
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'attachment; filename="jalase-document-{document_id}.docx"',
        }
        return Response(content, media_type=DOCX_TYPE, headers=headers)
    return await document_pdf.download(
        document_pdf.Document(
            title=title,
            kind=kind,
            metadata=[("جلسه", meeting_title), ("دسته", kind)],
            markdown=markdown,
        ),
        "jalase-document",
        document_id,
    )


# ---- plans, usage and purchases (personal accounts) ---------------------------------------


class OrderCreate(BaseModel):
    model_config = {"extra": "forbid"}
    plan_code: str = Field(pattern=r"^[a-z0-9_]{2,32}$")


class TokenOrderCreate(BaseModel):
    model_config = {"extra": "forbid"}
    package_id: UUID


class StoreVerifyIn(BaseModel):
    model_config = {"extra": "forbid"}
    store: Literal["bazaar", "myket"]
    sku: str = Field(min_length=1, max_length=64)
    purchase_token: str = Field(min_length=8, max_length=2048)


class PayCreate(BaseModel):
    model_config = {"extra": "forbid"}
    gateway: Literal["zarinpal", "zibal", "saman", "behpardakht"] | None = None


@router.get("/plans")
async def list_plans(principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        paid = await jalase_billing.plans(session)
        free = await jalase_billing.free_plan(session)
    return {"free": free, "plans": paid}


@router.get("/usage")
async def get_usage(principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        return await jalase_billing.usage(session, tenant_id)


@router.get("/usage/history")
async def get_usage_history(
    principal: MeetingsKeyDep, days: int = Query(default=30, ge=1, le=90)
) -> dict[str, object]:
    """Daily token usage in Tehran days, for the «تاریخچهٔ مصرف» list."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        return await jalase_billing.history(session, tenant_id, days)


@router.get("/storage")
async def get_storage_observation(principal: MeetingsKeyDep) -> StorageObservation:
    tenant_id, _ = await _personal(principal)
    await ratelimit.enforce(f"storage-observation:{tenant_id}", 10)
    return await storage_observation(tenant_id)


@router.get("/token-packages")
async def list_token_packages(principal: MeetingsKeyDep) -> list[dict[str, object]]:
    await _personal(principal)
    async with control_session_scope() as session:
        rows = (
            (
                await session.execute(
                    select(TokenPackage)
                    .where(TokenPackage.active.is_(True), TokenPackage.product == "jalase_negar")
                    .order_by(TokenPackage.tokens)
                )
            )
            .scalars()
            .all()
        )
        per_hour = await platform.jalase_tokens_per_hour(session)
    return [
        {
            "id": str(row.id),
            "name": row.name,
            "hours": jalase_billing.to_hours(row.tokens, per_hour),
            "price_toman": row.price_toman,
        }
        for row in rows
    ]


@router.get("/payment-methods")
async def payment_methods(
    principal: MeetingsKeyDep, amount_toman: int | None = Query(default=None, ge=0)
) -> list[dict[str, object]]:
    """Gateways the buyer may choose for this amount. Personal accounts have no panel."""
    await _personal(principal)
    return await payments.available_methods(amount_toman)


@router.get("/subscription")
async def get_subscription(principal: MeetingsKeyDep) -> dict[str, object]:
    """The current term, its end date and the price of the next manual renewal."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        value = await entitlements.effective(session, tenant_id)
        per_hour = await platform.jalase_tokens_per_hour(session)
        row = (
            await session.execute(
                select(Subscription, Plan, PlanVersion)
                .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
                .join(Plan, Plan.id == PlanVersion.plan_id)
                .where(Subscription.tenant_id == tenant_id)
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).first()
        next_row = None
        if row is not None and row[0].next_plan_version_id is not None:
            next_row = (
                await session.execute(
                    select(Plan, PlanVersion)
                    .join(PlanVersion, PlanVersion.plan_id == Plan.id)
                    .where(PlanVersion.id == row[0].next_plan_version_id)
                )
            ).first()
    if row is None:
        return {"status": "missing", "plan": None}
    subscription, plan, version = row
    now = datetime.now(UTC)
    end = _renewable_end(subscription.period_end)
    days_left = max(0, (end - now).days) if end else 0
    return {
        "status": value.status,
        "plan": {"code": plan.code, "name": plan.name},
        "next_plan": (
            {
                "code": next_row[0].code,
                "name": next_row[0].name,
                "effective_at": end,
            }
            if next_row is not None
            else None
        ),
        "billing_period": subscription.billing_period,
        "period_start": subscription.period_start,
        # None for the perpetual free plan: there is no date at which its hours stop.
        "period_end": end,
        # True when the plan never ends, so the app does not read a null end date as "no plan".
        "perpetual": end is None,
        "days_left": days_left,
        "cancel_at_period_end": subscription.cancel_at_period_end,
        "renew_price_toman": version.monthly_price_toman,
        "can_renew": bool(plan.sellable and plan.active),
        "monthly_hours": jalase_billing.to_hours(
            version.llm_monthly_tokens or 0,
            per_hour,
        )
        if version.llm_monthly_tokens
        else None,
    }


@router.post("/subscription/cancel")
async def cancel_subscription(principal: MeetingsKeyDep) -> dict[str, object]:
    """Stop the next manual renewal; the paid term stays usable until its end."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        subscription = (
            await session.execute(
                select(Subscription)
                .where(
                    Subscription.tenant_id == tenant_id,
                    Subscription.status.in_(("active", "trialing")),
                )
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if subscription is None:
            raise ApiError("subscription_inactive", "پلن فعالی برای لغو پیدا نشد.")
        subscription.cancel_at_period_end = True
        return {
            "status": "ok",
            "cancel_at_period_end": True,
            "period_end": _renewable_end(subscription.period_end),
        }


@router.post("/subscription/resume")
async def resume_subscription(principal: MeetingsKeyDep) -> dict[str, object]:
    """Undo a cancellation requested for the end of the current term."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        subscription = (
            await session.execute(
                select(Subscription)
                .where(
                    Subscription.tenant_id == tenant_id,
                    Subscription.status.in_(("active", "trialing")),
                )
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if subscription is None:
            raise ApiError("subscription_inactive", "پلن فعالی برای ادامه پیدا نشد.")
        subscription.cancel_at_period_end = False
        return {
            "status": "ok",
            "cancel_at_period_end": False,
            "period_end": _renewable_end(subscription.period_end),
        }


@router.post("/subscription/change")
async def schedule_plan_change(
    payload: SubscriptionChange, principal: MeetingsKeyDep
) -> dict[str, object]:
    """Choose the plan for the next term. The paid term is never cut short."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        subscription = (
            await session.execute(
                select(Subscription)
                .where(
                    Subscription.tenant_id == tenant_id,
                    Subscription.status.in_(("active", "trialing")),
                )
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if subscription is None or subscription.period_end <= datetime.now(UTC):
            raise ApiError(
                "subscription_inactive",
                "پلن فعالی برای تغییر پیدا نشد؛ اول پلن را تمدید کنید.",
            )
        target = (
            await session.execute(
                select(Plan).where(
                    Plan.code == payload.plan_code,
                    Plan.product == jalase_accounts.PRODUCT,
                )
            )
        ).scalar_one_or_none()
        if target is None or not target.active or not target.sellable:
            raise ApiError("plan_not_sellable", "این پلن در حال حاضر قابل خرید نیست.")
        version = (
            await session.execute(
                select(PlanVersion)
                .where(
                    PlanVersion.plan_id == target.id,
                    PlanVersion.status == "published",
                )
                .order_by(PlanVersion.version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if version is None:
            raise ApiError("plan_not_sellable", "نسخهٔ منتشرشده‌ای برای این پلن نیست.")
        if version.id == subscription.plan_version_id:
            raise ApiError("change_conflict", "همین حالا روی این پلن هستید.")
        subscription.next_plan_version_id = version.id
        subscription.cancel_at_period_end = False
        return {
            "status": "scheduled",
            "effective_at": _renewable_end(subscription.period_end),
            "plan": {"code": target.code, "name": target.name},
        }


@router.post("/subscription/change/cancel")
async def cancel_plan_change(principal: MeetingsKeyDep) -> dict[str, object]:
    """Forget a plan chosen for the next term; the current term is unchanged."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        subscription = (
            await session.execute(
                select(Subscription)
                .where(
                    Subscription.tenant_id == tenant_id,
                    Subscription.status.in_(("active", "trialing")),
                )
                .order_by(Subscription.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if subscription is None or subscription.next_plan_version_id is None:
            raise ApiError("not_found", "تغییری برای لغو ثبت نشده است.")
        subscription.next_plan_version_id = None
        return {"status": "ok"}


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_plan_order(
    payload: OrderCreate,
    request: Request,
    principal: MeetingsKeyDep,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=128),
) -> dict[str, object]:
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-order:{user_id}", 20, 3600)
    async with session_scope(tenant_id) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        if tenant is None or user is None or tenant.product != jalase_accounts.PRODUCT:
            raise ApiError("forbidden", "این بخش فقط برای حساب شخصی جلسه‌نگار است.")
        order = await commerce.create_subscription_order(
            session,
            tenant=tenant,
            plan_code=payload.plan_code,
            period="monthly",
            extra_operators=0,
            customer_name=user.display_name or jalase_accounts.DEFAULT_NAME,
            customer_email=user.email,
            customer_mobile=user.mobile_number or "",
            invoice_profile={},
            idempotency_key=idempotency_key,
            product=jalase_accounts.PRODUCT,
        )
        await audit.record(
            session,
            actor_type="user",
            actor_id=user_id,
            tenant_id=tenant_id,
            action="order.created",
            payload={"order_id": str(order.id), "kind": order.kind},
            ip=client_ip(request),
        )
        return {"id": str(order.id), "amount_toman": order.amount_toman, "status": order.status}


@router.post("/token-orders", status_code=status.HTTP_201_CREATED)
async def create_token_order(
    payload: TokenOrderCreate,
    request: Request,
    principal: MeetingsKeyDep,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=128),
) -> dict[str, object]:
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-order:{user_id}", 20, 3600)
    async with session_scope(tenant_id) as session:
        return await token_packages.create_pack_order(
            session,
            tenant_id=tenant_id,
            user_id=user_id,
            package_id=payload.package_id,
            idempotency_key=idempotency_key,
            product=jalase_accounts.PRODUCT,
            ip=client_ip(request),
        )


@router.get("/store/skus")
async def store_skus(
    principal: MeetingsKeyDep, store: Literal["bazaar", "myket"]
) -> dict[str, object]:
    """Products to sell in the store build; the app sends the account id as developer payload."""
    tenant_id, _ = await _personal(principal)
    async with control_session_scope() as control:
        storage, recoverable = await storage_store.catalogue(control, store, tenant_id)
    return {
        "skus": await store_billing.skus(store),
        "developer_payload": str(tenant_id),
        "storage_skus": storage,
        "recoverable_storage_skus": recoverable,
    }


@router.post("/store/verify")
async def store_verify(
    payload: StoreVerifyIn, request: Request, principal: MeetingsKeyDep
) -> dict[str, object]:
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-store:{user_id}", 30, 3600)
    result = await store_billing.verify_and_grant(
        tenant_id=tenant_id,
        user_id=user_id,
        store=payload.store,
        sku=payload.sku,
        purchase_token=payload.purchase_token,
    )
    async with session_scope(tenant_id) as session:
        await audit.record(
            session,
            actor_type="user",
            actor_id=user_id,
            tenant_id=tenant_id,
            action="store_purchase.granted",
            payload={"store": payload.store, "sku": payload.sku, "kind": result["kind"]},
            ip=client_ip(request),
        )
    return result


@router.post("/orders/{order_id}/pay")
async def pay_order(
    order_id: UUID, request: Request, principal: MeetingsKeyDep, payload: PayCreate | None = None
) -> dict[str, object]:
    # Bazaar and Myket forbid an alternative payment channel inside their builds, so an order
    # opened by one of those builds may only be paid through the store's own sheet
    # (`/store/verify`). No header means an older or non-store build and keeps working.
    if request.headers.get("x-client-channel", "").strip().lower() in store_billing.STORES:
        raise ApiError(
            "payment_store_only",
            "در این نسخه پرداخت فقط از طریق کافه‌بازار یا مایکت انجام می‌شود؛ "
            "از صفحهٔ «پلن و مصرف» دوباره خرید کنید.",
        )
    tenant_id, user_id = await _personal(principal)
    async with session_scope(tenant_id) as session:
        order = (
            await session.execute(
                select(Order)
                .where(Order.id == order_id, Order.tenant_id == tenant_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if order is None:
            raise ApiError("not_found", "سفارش پیدا نشد؛ صفحه را تازه کنید.")
        gateway = payload.gateway if payload else None
        if gateway is None:
            # Older app builds send no gateway. Keep them working by picking
            # the first enabled gateway instead of failing when more than one
            # is configured.
            methods = await payments.available_methods(order.amount_toman)
            if not methods:
                raise ApiError(
                    "payment_gateway_unavailable",
                    "درگاه پرداخت فعالی برای این مبلغ نیست؛ بعداً دوباره تلاش کنید.",
                )
            gateway = cast(
                "Literal['zarinpal', 'zibal', 'saman', 'behpardakht']",
                methods[0]["code"],
            )
        attempt, redirect = await payments.initiate(session, order, gateway)
        await audit.record(
            session,
            actor_type="user",
            actor_id=user_id,
            tenant_id=tenant_id,
            action="payment.initiated",
            payload={"order_id": str(order.id), "gateway": attempt.gateway},
            ip=client_ip(request),
        )
        return {
            "payment_id": str(attempt.id),
            "redirect_url": redirect["url"],
            "redirect": redirect,
        }


@router.get("/orders")
async def list_orders(
    principal: MeetingsKeyDep,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, object]:
    """The buyer's own orders, newest first, with the invoice id when one exists."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        total = int(
            (
                await session.execute(
                    select(func.count(Order.id)).where(Order.tenant_id == tenant_id)
                )
            ).scalar_one()
        )
        rows = (
            await session.execute(
                select(Order, Invoice.id)
                .outerjoin(Invoice, Invoice.order_id == Order.id)
                .where(Order.tenant_id == tenant_id)
                .order_by(Order.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        ).all()
    return {
        "total": total,
        "items": [
            {
                "id": str(order.id),
                "number": order.number,
                "kind": order.kind,
                "status": order.status,
                "amount_toman": order.amount_toman,
                "created_at": order.created_at,
                "paid_at": order.paid_at,
                "invoice_id": str(invoice_id) if invoice_id else None,
            }
            for order, invoice_id in rows
        ],
    }


@router.get("/orders/{order_id}")
async def order_status(order_id: UUID, principal: MeetingsKeyDep) -> dict[str, object]:
    """Full receipt: line items, tax, invoice and the payment that settled the order."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        order = (
            await session.execute(
                select(Order).where(Order.id == order_id, Order.tenant_id == tenant_id)
            )
        ).scalar_one_or_none()
        if order is None:
            raise ApiError("not_found", "سفارش پیدا نشد؛ صفحه را تازه کنید.")
        items = (
            (await session.execute(select(OrderItem).where(OrderItem.order_id == order.id)))
            .scalars()
            .all()
        )
        invoice = (
            await session.execute(select(Invoice).where(Invoice.order_id == order.id))
        ).scalar_one_or_none()
        attempt = (
            await session.execute(
                select(PaymentAttempt)
                .where(PaymentAttempt.order_id == order.id)
                .order_by(
                    (PaymentAttempt.status == "verified").desc(),
                    PaymentAttempt.created_at.desc(),
                )
                .limit(1)
            )
        ).scalar_one_or_none()
    tax_toman = invoice.tax_toman if invoice is not None else 0
    return {
        "id": str(order.id),
        "number": order.number,
        "kind": order.kind,
        "status": order.status,
        "amount_toman": order.amount_toman,
        "tax_toman": tax_toman,
        "paid_at": order.paid_at,
        "needs_attention": any(
            (item.metadata_json or {}).get("fulfilment") == "needs_attention" for item in items
        ),
        "items": [
            {
                "kind": item.kind,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price_toman": item.unit_price_toman,
                "total_toman": item.total_toman,
            }
            for item in items
        ],
        "invoice": None
        if invoice is None
        else {
            "id": str(invoice.id),
            "number": invoice.number,
            "amount_toman": invoice.amount_toman,
            "net_toman": invoice.net_toman,
            "tax_toman": invoice.tax_toman,
            "tax_percent": invoice.tax_percent,
            "issued_at": invoice.issued_at,
        },
        "payment": None
        if attempt is None
        else {
            "gateway": attempt.gateway,
            "gateway_label": payments.gateway_label(attempt.gateway),
            "status": attempt.status,
            "ref_id": attempt.ref_id,
            "card_pan": attempt.card_pan,
            "failure_code": attempt.failure_code,
        },
    }


@router.get("/invoices/{invoice_id}/pdf")
async def invoice_document(invoice_id: UUID, principal: MeetingsKeyDep) -> Response:
    """The buyer's own invoice as a private PDF; never cached by the app or a proxy."""
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-invoice:{user_id}", 30, 3600)
    async with session_scope(tenant_id) as session:
        invoice = (
            await session.execute(
                select(Invoice).where(Invoice.id == invoice_id, Invoice.tenant_id == tenant_id)
            )
        ).scalar_one_or_none()
        if invoice is None:
            raise ApiError("not_found", "فاکتور پیدا نشد؛ سفارش‌های خود را بررسی کنید.")
        order = await session.get(Order, invoice.order_id)
        if order is None or order.tenant_id != tenant_id:
            raise ApiError("not_found", "فاکتور پیدا نشد؛ سفارش‌های خود را بررسی کنید.")
        if order.status not in {"paid", "partially_refunded", "refunded"}:
            raise ApiError(
                "invalid_request", "این سفارش هنوز پرداخت نشده است؛ فاکتور آن آماده نیست."
            )
        return await invoice_pdf.download(invoice, order)


# ---- progress, badges and friend invites --------------------------------------------------


class InviteRedeem(BaseModel):
    model_config = {"extra": "forbid"}
    code: str = Field(min_length=6, max_length=12, pattern=r"^[A-Za-z0-9]+$")


@router.get("/credit/grants")
async def credit_grants(principal: MeetingsKeyDep) -> dict[str, object]:
    """Bought, gifted and invited tokens that are still open, newest first."""
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        rows = (
            (
                await session.execute(
                    select(TokenGrant)
                    .where(
                        TokenGrant.tenant_id == tenant_id,
                        TokenGrant.remaining_tokens > 0,
                    )
                    .order_by(TokenGrant.created_at.desc())
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )
    return {
        "total_remaining_tokens": sum(row.remaining_tokens for row in rows),
        "items": [
            {
                "id": str(row.id),
                "source": row.source,
                "total_tokens": row.total_tokens,
                "remaining_tokens": row.remaining_tokens,
                "expires_at": row.expires_at,
                "created_at": row.created_at,
            }
            for row in rows
        ],
    }


@router.get("/credit/ledger")
async def credit_ledger(
    principal: MeetingsKeyDep,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=5000),
) -> dict[str, object]:
    """Every movement of the extra credit, newest first.

    Append-only: a retry returns the stored row thanks to the write-side
    idempotency keys, never a second movement.
    """
    tenant_id, _ = await _personal(principal)
    async with session_scope(tenant_id) as session:
        return await jalase_ledger.entries(session, tenant_id, limit=limit, offset=offset)


@router.get("/progress")
async def get_progress(principal: MeetingsKeyDep) -> dict[str, object]:
    """Level, badges and the month's gift allowance.

    Read-only: badges are awarded when the meeting or document finishes, so opening this screen
    no longer pays a gift or moves `earned_at`.
    """
    tenant_id, _ = await _personal(principal)
    return await jalase_rewards.progress(tenant_id)


@router.post("/progress/seen", status_code=status.HTTP_204_NO_CONTENT)
async def mark_progress_seen(principal: MeetingsKeyDep) -> Response:
    """The app showed the new-badge notice; do not repeat it on the next visit."""
    tenant_id, _ = await _personal(principal)
    await jalase_rewards.mark_seen(tenant_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/invite")
async def get_invite(principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, _ = await _personal(principal)
    return await jalase_rewards.invite_info(tenant_id)


@router.post("/invite/redeem")
async def redeem_invite(payload: InviteRedeem, principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-invite:{user_id}", 10, 3600)
    result = await jalase_rewards.redeem(tenant_id, payload.code)
    return {"ok": True, "tokens": result["tokens"], "reward_hours": result["reward_hours"]}


# ---- link to a SedaSanj organization ------------------------------------------------------


class LinkCreate(BaseModel):
    model_config = {"extra": "forbid"}
    pairing_code: str = Field(min_length=6, max_length=32)
    device_label: str = Field(min_length=1, max_length=80)
    app_version: str = Field(min_length=1, max_length=40)
    platform: Literal["android", "ios"]


@router.get("/link")
async def get_links(principal: MeetingsKeyDep) -> dict[str, object]:
    tenant_id, _ = await _personal(principal)
    async with control_session_scope() as session:
        return {"items": await jalase_links.list_links(session, tenant_id)}


@router.post("/link", status_code=status.HTTP_201_CREATED)
async def create_link(
    payload: LinkCreate, request: Request, principal: MeetingsKeyDep
) -> dict[str, object]:
    """Swap an organization's pairing code for an organization device key (returned once)."""
    tenant_id, user_id = await _personal(principal)
    await ratelimit.enforce(f"jn-link:{user_id}", 10, 3600)
    async with control_session_scope() as session:
        return await jalase_links.link(
            session,
            personal_tenant_id=tenant_id,
            personal_user_id=user_id,
            payload=MeetingPairIn(**payload.model_dump()),
            ip=client_ip(request),
        )


class LinkImport(BaseModel):
    model_config = {"extra": "forbid"}
    meeting_ids: list[UUID] = Field(min_length=1, max_length=jalase_links.IMPORT_MAX)


@router.post("/link/{link_id}/import")
async def import_into_link(
    link_id: UUID, payload: LinkImport, principal: MeetingsKeyDep
) -> dict[str, object]:
    """Copy chosen finished personal meetings into the linked organization (originals stay)."""
    tenant_id, user_id = await _personal(principal)
    return await jalase_links.import_meetings(
        personal_tenant_id=tenant_id,
        personal_user_id=user_id,
        link_id=link_id,
        meeting_ids=payload.meeting_ids,
    )


@router.delete("/link/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(link_id: UUID, principal: MeetingsKeyDep) -> Response:
    tenant_id, user_id = await _personal(principal)
    async with control_session_scope() as session:
        await jalase_links.revoke(session, tenant_id, user_id, link_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
