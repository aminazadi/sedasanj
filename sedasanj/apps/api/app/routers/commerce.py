from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Header, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope, routable_tenant_ids, session_scope
from app.deps import (
    OrgAdminDep,
    PublicSession,
    StaffDep,
    StaffSession,
    SuperAdminDep,
    TenantSession,
    client_ip,
)
from app.errors import ApiError
from app.models import (
    AuditEvent,
    ContactLead,
    CreditGrant,
    CreditReservation,
    InstallationRequest,
    Invoice,
    LedgerEntry,
    Order,
    OrderItem,
    Package,
    PaymentAttempt,
    Plan,
    PlanVersion,
    PlatformSetting,
    Refund,
    SignupOtp,
    Subscription,
    SubscriptionChange,
    Tenant,
    User,
)
from app.security import hash_password_async
from app.services import (
    assistant_quota,
    audit,
    billing,
    commerce,
    demo_settings,
    entitlements,
    gateway_settings,
    payments,
    plan_credit,
    ratelimit,
    smsir,
    subscription_state,
    token_quota,
)
from app.services.commerce_settings import (
    credit_preset_minutes,
    get_commerce_settings,
    update_commerce_settings,
)
from app.services.commerce_settings import (
    public_view as commerce_settings_public_view,
)
from app.services.gateways import GatewayError, PaymentContext
from app.services.gateways.bazaarpay import BazaarPayClient
from app.services.gateways.registry import GATEWAYS, build_gateway
from app.services.gateways.torobpay import TorobPayGateway
from app.services.phone_identity import normalize_mobile as _mobile
from app.services.phone_numbers import latin_digits
from app.services.signup import create_account
from app.services.site_footer import FooterSettings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["commerce"])
SITE_CONTACT_PHONE_KEY = "site_contact_phone"
DEFAULT_SITE_CONTACT_PHONE = "09399093062"


class SiteContactSettingsUpdate(BaseModel):
    phone: str = Field(min_length=10, max_length=15)
    trust_html: str = Field(default="", max_length=20_000)
    footer: FooterSettings | None = None

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        digits = value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        digits = "".join(character for character in digits if character.isdigit())
        if not 10 <= len(digits) <= 15:
            raise ValueError("phone must contain 10 to 15 digits")
        return digits


class ContactLeadCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    organization: str = Field(min_length=2, max_length=200)
    mobile: str = Field(min_length=10, max_length=15)
    email: EmailStr
    message: str = Field(min_length=10, max_length=3000)
    source: str = Field(default="contact_page", max_length=64)
    website: str = Field(default="", max_length=200)


class OtpRequest(BaseModel):
    mobile: str
    email: EmailStr


class OtpVerify(BaseModel):
    otp_id: UUID
    code: str = Field(pattern=r"^[0-9]{6}$")


class SignupComplete(BaseModel):
    otp_id: UUID
    organization_name: str = Field(min_length=2, max_length=200)
    manager_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    mobile: str
    password: str = Field(min_length=8, max_length=128)
    plan_code: str = Field(pattern=r"^[a-z0-9_]{2,32}$")


class CheckoutCreate(BaseModel):
    plan_code: str = Field(pattern=r"^[a-z0-9_]{2,32}$")
    billing_period: Literal["annual"]
    extra_operators: int = Field(default=0, ge=0, le=500)
    customer_name: str = Field(min_length=2, max_length=120)
    customer_email: EmailStr
    customer_mobile: str
    invoice_profile: dict[str, Any] = Field(default_factory=dict)
    terms_accepted: bool


class CreditOrderCreate(BaseModel):
    minutes: int | None = Field(default=None, ge=10, le=1_000_000)
    package_id: UUID | None = None


class SubscriptionChangeCreate(BaseModel):
    plan_code: str = Field(pattern=r"^[a-z0-9_]{2,32}$")
    extra_operators: int = Field(default=0, ge=0, le=500)


class InstallationCreate(BaseModel):
    kind: Literal["initial", "reinstall", "dedicated"]
    pbx_type: str = Field(min_length=2, max_length=120)
    pbx_version: str | None = Field(default=None, max_length=120)
    extension_count: int = Field(ge=1, le=100_000)
    connection_method: str = Field(min_length=2, max_length=200)
    technical_contact: str = Field(min_length=2, max_length=200)
    preferred_time: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=3000)


class LeadUpdate(BaseModel):
    status: Literal["new", "contacted", "qualified", "closed"] | None = None
    internal_notes: str | None = Field(default=None, max_length=3000)
    follow_up_at: datetime | None = None


class InstallationUpdate(BaseModel):
    status: (
        Literal[
            "requested", "paid", "reviewing", "scheduled", "in_progress", "completed", "canceled"
        ]
        | None
    ) = None
    internal_notes: str | None = Field(default=None, max_length=3000)
    scheduled_at: datetime | None = None


class PlanVersionCreate(BaseModel):
    model_config = {"extra": "forbid"}
    annual_price_toman: int = Field(ge=0)
    base_operators: int = Field(ge=0)
    intro_minutes: int = Field(ge=0)
    overage_price_per_minute_toman: int = Field(ge=0)
    assistant_tier: str = Field(min_length=2, max_length=32)
    assistant_monthly_messages: int = Field(ge=0)
    assistant_source_limit: int = Field(ge=1, le=200)
    assistant_model: str | None = None
    # Monthly LLM token budget; null means unlimited.
    llm_monthly_tokens: int | None = Field(default=None, ge=0)
    allows_extra_operators: bool = False
    extra_operator_annual_toman: int | None = Field(default=None, ge=0)
    trial_days: int | None = Field(default=None, ge=1, le=90)

    @model_validator(mode="after")
    def validate_pricing(self) -> PlanVersionCreate:
        if self.allows_extra_operators:
            if self.extra_operator_annual_toman is None:
                raise ValueError("annual extra-operator price is required")
        elif self.extra_operator_annual_toman is not None:
            raise ValueError("extra-operator prices require allows_extra_operators")
        return self


class JalasePlanVersionCreate(PlanVersionCreate):
    """A Jalase-Negar plan version: sold monthly, so it has a monthly price and no annual one."""

    annual_price_toman: int | None = Field(default=None, ge=0)  # type: ignore[assignment]
    monthly_price_toman: int = Field(ge=1, le=2_000_000_000)


class PlanCreate(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]{2,32}$")
    name: str = Field(min_length=2, max_length=120)
    public: bool = True
    is_trial: bool = False
    sellable: bool = True
    sort_order: int = Field(default=0, ge=0, le=10000)
    product: Literal["sedasanj", "jalase_negar"] = "sedasanj"


class PlanUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    reason: str = Field(min_length=3, max_length=500)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    active: bool | None = None
    public: bool | None = None
    sellable: bool | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10000)


class PlanPublish(BaseModel):
    effective_at: datetime | None = None
    reason: str = Field(min_length=3, max_length=500)


class PlanRetire(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)
    force: bool = False


class ReasonAction(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class SubscriptionAdminAction(ReasonAction):
    action: Literal["cancel_at_period_end", "resume", "stop_now", "extend", "extend_trial"]
    days: int | None = Field(default=None, ge=1, le=3660)


class RefundCreate(ReasonAction):
    amount_toman: int = Field(gt=0)
    method: Literal["reverse", "manual"]
    payment_attempt_id: UUID | None = None
    external_reference: str | None = Field(default=None, max_length=128)


class CommerceSettingsUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    installation_initial_toman: int | None = Field(default=None, ge=0)
    installation_reinstall_toman: int | None = Field(default=None, ge=0)
    installation_dedicated_toman: int | None = Field(default=None, ge=0)
    renewal_lead_days: int | None = Field(default=None, ge=1, le=60)
    terms_version: str | None = Field(default=None, min_length=1, max_length=32)
    terms_url: str | None = Field(default=None, max_length=500)
    tax_percent: int | None = Field(default=None, ge=0, le=100)
    automatic_discounts_enabled: bool | None = None
    grace_days: int | None = Field(default=None, ge=0, le=30)
    payment_window_days: int | None = Field(default=None, ge=1, le=60)
    order_ttl_days: int | None = Field(default=None, ge=1, le=365)
    renewal_price_policy: Literal["keep", "latest"] | None = None
    max_order_toman: int | None = Field(default=None, ge=1_000_000, le=1_000_000_000_000)
    credit_min_minutes: int | None = Field(default=None, ge=1, le=1_000_000)
    credit_max_minutes: int | None = Field(default=None, ge=1, le=100_000_000)
    credit_presets: str | None = Field(default=None, pattern=r"^[0-9]+(,[0-9]+){0,7}$")
    featured_plan_code: str | None = Field(default=None, pattern=r"^[a-z0-9_]{0,32}$")
    default_price_per_minute_toman: int | None = Field(default=None, ge=1, le=1_000_000)


def _plan_out(plan: Plan, version: PlanVersion) -> dict[str, Any]:
    return {
        "id": str(version.id),
        "plan_id": str(plan.id),
        "code": plan.code,
        "name": plan.name,
        "version": version.version,
        "status": version.status,
        "effective_at": version.effective_at,
        "published_at": version.published_at,
        "retired_at": version.retired_at,
        "annual_price_toman": version.annual_price_toman,
        "base_operators": version.base_operators,
        "intro_minutes": version.intro_minutes,
        "overage_price_per_minute_toman": version.overage_price_per_minute_toman,
        "assistant_tier": version.assistant_tier,
        "assistant_monthly_messages": version.assistant_monthly_messages,
        "assistant_source_limit": version.assistant_source_limit,
        "assistant_model": version.assistant_model,
        "llm_monthly_tokens": version.llm_monthly_tokens,
        "allows_extra_operators": version.allows_extra_operators,
        "extra_operator_annual_toman": version.extra_operator_annual_toman,
        "trial_days": version.trial_days,
        "monthly_included_minutes": version.intro_minutes,
        "is_trial": plan.is_trial,
        "sellable": plan.sellable,
    }


def _plan_summary(plan: Plan) -> dict[str, Any]:
    return {
        "id": str(plan.id),
        "code": plan.code,
        "name": plan.name,
        "active": plan.active,
        "public": plan.public,
        "is_trial": plan.is_trial,
        "sellable": plan.sellable,
        "sort_order": plan.sort_order,
        "product": plan.product,
    }


@router.get("/plans")
async def list_plans(session: PublicSession) -> list[dict[str, Any]]:
    featured = (await get_commerce_settings(session)).featured_plan_code
    return [
        {**_plan_out(plan, version), "featured": plan.code == featured}
        for plan, version in await commerce.public_plans(session)
    ]


async def _site_contact_settings(session: AsyncSession) -> dict[str, Any]:
    phone_row = await session.get(PlatformSetting, SITE_CONTACT_PHONE_KEY)
    trust_row = await session.get(PlatformSetting, "site_trust_html")
    footer_row = await session.get(PlatformSetting, "site_footer")
    footer = (
        FooterSettings.model_validate_json(footer_row.value) if footer_row else FooterSettings()
    )
    return {
        "phone": phone_row.value if phone_row else DEFAULT_SITE_CONTACT_PHONE,
        "trust_html": trust_row.value if trust_row else "",
        "footer": footer.model_dump(),
    }


@router.get("/site/contact-settings")
async def public_site_contact_settings(session: PublicSession) -> dict[str, Any]:
    return await _site_contact_settings(session)


@router.get("/admin/site-contact-settings")
async def admin_site_contact_settings(staff: StaffDep, session: StaffSession) -> dict[str, Any]:
    return await _site_contact_settings(session)


@router.patch("/admin/site-contact-settings")
async def update_site_contact_settings(
    payload: SiteContactSettingsUpdate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    values = {SITE_CONTACT_PHONE_KEY: payload.phone, "site_trust_html": payload.trust_html}
    if payload.footer is not None:
        values["site_footer"] = payload.footer.model_dump_json()
    for key, value in values.items():
        row = await session.get(PlatformSetting, key)
        if row is None:
            session.add(PlatformSetting(key=key, value=value))
        else:
            row.value = value
            row.updated_at = datetime.now(UTC)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="site_contact.settings_update",
        payload={
            "phone": payload.phone,
            "trust_html_updated": bool(payload.trust_html),
            "footer_updated": payload.footer is not None,
        },
        ip=client_ip(request),
    )
    await session.flush()
    return await _site_contact_settings(session)


@router.post("/contact-leads", status_code=status.HTTP_201_CREATED)
async def create_contact_lead(
    payload: ContactLeadCreate, request: Request, session: PublicSession
) -> dict[str, str]:
    if payload.website:
        return {"status": "accepted"}
    ip = client_ip(request) or "unknown"
    await ratelimit.enforce(f"contact:{ip}", 5, 3600)
    lead = ContactLead(
        name=payload.name.strip(),
        organization=payload.organization.strip(),
        mobile=_mobile(payload.mobile),
        email=str(payload.email).lower(),
        message=payload.message.strip(),
        source=payload.source,
    )
    session.add(lead)
    await session.flush()
    await audit.record(
        session,
        actor_type="public",
        action="contact_lead.created",
        payload={"lead_id": str(lead.id), "source": lead.source},
        ip=ip,
    )
    return {"status": "accepted"}


async def _send_otp(mobile: str, code: str) -> None:
    await smsir.send_verification(mobile, code)


@router.post("/signup/otp/request", status_code=status.HTTP_201_CREATED)
async def request_signup_otp(
    payload: OtpRequest, request: Request, session: PublicSession
) -> dict[str, Any]:
    mobile = _mobile(payload.mobile)
    email = str(payload.email).strip().lower()
    ip = client_ip(request) or "unknown"
    await ratelimit.enforce(f"signup-otp-ip:{ip}", 10, 3600)
    await ratelimit.enforce(f"signup-otp-mobile:{mobile}", 5, 3600)
    recent = (
        await session.execute(
            select(SignupOtp)
            .where(SignupOtp.mobile == mobile)
            .order_by(SignupOtp.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    now = datetime.now(UTC)
    if recent and recent.created_at > now - timedelta(seconds=60):
        raise ApiError("rate_limited", "wait before requesting another code")
    code = f"{secrets.randbelow(1_000_000):06d}"
    row = SignupOtp(
        mobile=mobile,
        email=email,
        code_hash=await hash_password_async(code),
        expires_at=now + timedelta(minutes=2),
    )
    session.add(row)
    await session.flush()
    sms_settings = await demo_settings.load(session)
    development_code = (
        get_settings().dev_otp_visible
        and sms_settings.otp_sms_mode == "smsir"
        and not sms_settings.smsir_api_key
    )
    if not development_code:
        await smsir.send_verification(mobile, code, sms_settings)
    await audit.record(
        session,
        actor_type="public",
        action="signup.otp_requested",
        payload={"otp_id": str(row.id)},
        ip=ip,
    )
    result: dict[str, Any] = {"otp_id": str(row.id), "expires_in": 120}
    if development_code:
        result["development_code"] = code
    return result


SIGNUP_OTP_MAX_ATTEMPTS = 5


@router.post("/signup/otp/verify")
async def verify_signup_otp(payload: OtpVerify, request: Request) -> dict[str, bool]:
    from app.security import verify_password_async

    ip = client_ip(request)
    await ratelimit.enforce(f"signup-verify-ip:{ip}", 30, 600)
    await ratelimit.enforce(f"signup-verify-otp:{payload.otp_id}", 10, 600)
    failure: ApiError | None = None
    # Failed attempts must be committed before the error is raised: raising inside the
    # session scope would roll the counter back and make the attempt cap meaningless.
    async with control_session_scope() as session:
        row = await session.get(SignupOtp, payload.otp_id, with_for_update=True)
        if (
            row is None
            or row.expires_at <= datetime.now(UTC)
            or row.verified_at is not None
            or row.attempts >= SIGNUP_OTP_MAX_ATTEMPTS
        ):
            failure = ApiError("unauthorized", "verification code is not usable")
        else:
            row.attempts += 1
            if not await verify_password_async(row.code_hash, payload.code):
                await audit.record(
                    session,
                    actor_type="public",
                    action="signup.otp_failed",
                    payload={"otp_id": str(row.id), "attempt": row.attempts},
                    ip=ip,
                )
                failure = ApiError("unauthorized", "verification code is invalid")
            else:
                row.verified_at = datetime.now(UTC)
                await audit.record(
                    session,
                    actor_type="public",
                    action="signup.otp_verified",
                    payload={"otp_id": str(row.id)},
                    ip=ip,
                )
    if failure is not None:
        raise failure
    return {"verified": True}


@router.post("/signup/complete", status_code=status.HTTP_201_CREATED)
async def complete_signup(
    payload: SignupComplete, request: Request, session: PublicSession
) -> dict[str, Any]:
    mobile = _mobile(payload.mobile)
    email = str(payload.email).strip().lower()
    otp = await session.get(SignupOtp, payload.otp_id, with_for_update=True)
    if (
        otp is None
        or otp.verified_at is None
        or otp.expires_at <= datetime.now(UTC)
        or otp.mobile != mobile
        or str(otp.email).lower() != email
    ):
        raise ApiError("unauthorized", "verified signup session is required")
    plan, _version = await commerce.plan_version_by_code(session, payload.plan_code)
    tenant, _ = await create_account(
        session,
        mobile=mobile,
        email=email,
        organization_name=payload.organization_name,
        manager_name=payload.manager_name,
        password=payload.password,
        plan_code=payload.plan_code,
        ip=client_ip(request),
    )
    # A verified signup code is single use.
    await session.delete(otp)
    return {
        "tenant_id": str(tenant.id),
        "requires_payment": not plan.is_trial,
        "plan_code": payload.plan_code,
    }


@router.post("/checkout/quote")
async def checkout_quote(
    payload: CheckoutCreate, principal: OrgAdminDep, session: TenantSession
) -> dict[str, int]:
    _, version = await commerce.plan_version_by_code(session, payload.plan_code)
    net, extra_unit = commerce.subscription_amount(
        version, payload.billing_period, payload.extra_operators
    )
    percent = (await get_commerce_settings(session)).tax_percent
    tax = commerce.tax_for(net, percent)
    return {
        "base_toman": net - extra_unit * payload.extra_operators,
        "extra_operators_toman": extra_unit * payload.extra_operators,
        "net_toman": net,
        "tax_percent": percent,
        "tax_toman": tax,
        "total_toman": net + tax,
    }


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: CheckoutCreate,
    request: Request,
    principal: OrgAdminDep,
    session: TenantSession,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> dict[str, Any]:
    if not payload.terms_accepted:
        raise ApiError("invalid_request", "terms must be accepted")
    assert principal.tenant_id is not None
    tenant = await session.get(Tenant, principal.tenant_id)
    assert tenant is not None
    order = await commerce.create_subscription_order(
        session,
        tenant=tenant,
        plan_code=payload.plan_code,
        period=payload.billing_period,
        extra_operators=payload.extra_operators,
        customer_name=payload.customer_name,
        customer_email=str(payload.customer_email),
        customer_mobile=_mobile(payload.customer_mobile),
        invoice_profile=payload.invoice_profile,
        idempotency_key=idempotency_key,
    )
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="order.created",
        payload={"order_id": str(order.id), "kind": order.kind, "amount_toman": order.amount_toman},
        ip=client_ip(request),
    )
    return {
        "id": str(order.id),
        "number": order.number,
        "amount_toman": order.amount_toman,
        "status": order.status,
    }


class PayRequest(BaseModel):
    model_config = {"extra": "forbid"}
    gateway: (
        Literal["zarinpal", "zibal", "saman", "behpardakht", "bazaarpay", "torobpay"] | None
    ) = None


@router.get("/billing/payment-methods")
async def payment_methods(
    principal: OrgAdminDep, amount_toman: int | None = Query(default=None, ge=0)
) -> list[dict[str, Any]]:
    """Gateways the customer may choose: enabled and fully configured only."""
    return await payments.available_methods(amount_toman)


@router.get("/billing/credit-settings")
async def credit_settings(principal: OrgAdminDep, session: TenantSession) -> dict[str, Any]:
    config = await get_commerce_settings(session)
    return {
        "min_minutes": config.credit_min_minutes,
        "max_minutes": config.credit_max_minutes,
        "presets": credit_preset_minutes(config),
        "tax_percent": config.tax_percent,
    }


async def _credit_amount(
    session: AsyncSession, tenant_id: UUID, minutes: int
) -> tuple[int, int, int, int]:
    """Net amount, tax, total and per-minute price for custom credit, within admin limits."""
    config = await get_commerce_settings(session)
    if not config.credit_min_minutes <= minutes <= config.credit_max_minutes:
        raise ApiError(
            "invalid_request",
            f"minutes must be between {config.credit_min_minutes} and {config.credit_max_minutes}",
        )
    price = await billing.effective_price_per_minute(session, tenant_id, include_pending=True)
    net = minutes * price
    tax = commerce.tax_for(net, config.tax_percent)
    if net + tax > config.max_order_toman:
        raise ApiError(
            "order_amount_too_large",
            "this credit order exceeds the maximum order amount; buy fewer minutes",
        )
    return net, tax, net + tax, price


@router.get("/billing/credit-quote")
async def credit_quote(
    principal: OrgAdminDep,
    session: TenantSession,
    minutes: int = Query(ge=1),
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    net, tax, total, price = await _credit_amount(session, principal.tenant_id, minutes)
    return {
        "minutes": minutes,
        "price_per_minute_toman": price,
        "net_toman": net,
        "tax_toman": tax,
        "total_toman": total,
        "methods": await payments.available_methods(total),
    }


@router.post("/orders/{order_id}/pay")
async def pay_order(
    order_id: UUID,
    request: Request,
    principal: OrgAdminDep,
    session: TenantSession,
    payload: PayRequest | None = None,
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    order = (
        await session.execute(
            select(Order)
            .where(Order.id == order_id, Order.tenant_id == principal.tenant_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if order is None:
        raise ApiError("not_found", "order not found")
    attempt, redirect = await payments.initiate(
        session, order, payload.gateway if payload else None
    )
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="payment.initiated",
        payload={
            "order_id": str(order.id),
            "payment_id": str(attempt.id),
            "gateway": attempt.gateway,
        },
        ip=client_ip(request),
    )
    return {
        "payment_id": str(attempt.id),
        "gateway": attempt.gateway,
        "redirect": redirect,
        "redirect_url": redirect["url"],
    }


@router.get("/orders/{order_id}/payment-status")
async def order_payment_status(
    order_id: UUID, principal: OrgAdminDep, session: TenantSession
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    order = (
        await session.execute(
            select(Order).where(Order.id == order_id, Order.tenant_id == principal.tenant_id)
        )
    ).scalar_one_or_none()
    if order is None:
        raise ApiError("not_found", "order not found")
    # The receipt shows the attempt that paid the order; otherwise the most recent one.
    attempt = (
        await session.execute(
            select(PaymentAttempt)
            .where(PaymentAttempt.order_id == order.id)
            .order_by(
                (PaymentAttempt.status == "verified").desc(), PaymentAttempt.created_at.desc()
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    items = (
        (await session.execute(select(OrderItem).where(OrderItem.order_id == order.id)))
        .scalars()
        .all()
    )
    credit_minutes = sum(item.quantity for item in items if item.kind == "credit")
    labels = {code: cls.label for code, cls in GATEWAYS.items()}
    return {
        "order_id": str(order.id),
        "number": order.number,
        "kind": order.kind,
        "status": order.status,
        "amount_toman": order.amount_toman,
        "credit_minutes": credit_minutes,
        "needs_attention": any(
            item.metadata_json.get("fulfilment") == "needs_attention" for item in items
        ),
        "paid_at": order.paid_at,
        "payment": None
        if attempt is None
        else {
            "gateway": attempt.gateway,
            "gateway_label": labels.get(attempt.gateway, attempt.gateway),
            "status": attempt.status,
            "ref_id": attempt.ref_id,
            "card_pan": attempt.card_pan,
            "failure_code": attempt.failure_code,
        },
    }


def _result_redirect(
    order_id: UUID | None, result: str, gateway: str, *, jalase: bool = False
) -> RedirectResponse:
    query = f"status={result}&gateway={gateway}"
    if order_id is not None:
        query = f"order={order_id}&{query}"
    # Buyers from the Jalase-Negar app land on a small page that sends them back to the app.
    page = "v1/payments/jalase-return" if jalase else "payment-result"
    return RedirectResponse(
        f"{get_settings().public_app_url.rstrip('/')}/{page}?{query}", status_code=303
    )


async def _is_jalase_tenant(tenant_id: UUID | None) -> bool:
    if tenant_id is None:
        return False
    try:
        async with control_session_scope() as session:
            product = await session.scalar(select(Tenant.product).where(Tenant.id == tenant_id))
    except Exception:  # noqa: BLE001 - the redirect must still happen
        return False
    return product == "jalase_negar"


@router.get("/payments/jalase-return", include_in_schema=False)
async def jalase_return(
    order: UUID | None = None,
    outcome: Annotated[str, Query(alias="status", max_length=16)] = "pending",
) -> HTMLResponse:
    """Landing page after the bank for Jalase-Negar buyers: a button that reopens the app."""
    result = (
        outcome if outcome in {"paid", "failed", "pending", "canceled", "superseded"} else "pending"
    )
    link = (
        "jalasenegar://payment/result?" + (f"order={order}&" if order else "") + f"status={result}"
    )
    text = {
        "paid": "پرداخت انجام شد. به اپ جلسه‌نگار برگردید؛ ساعت‌های شما اضافه می‌شود.",
        "failed": "پرداخت انجام نشد. به اپ برگردید و دوباره تلاش کنید.",
    }.get(result, "نتیجهٔ پرداخت در حال بررسی است. به اپ برگردید و «بررسی پرداخت» را بزنید.")
    html = (
        '<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>نتیجهٔ پرداخت</title></head>"
        '<body style="font-family:sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem">'
        f"<h1>نتیجهٔ پرداخت</h1><p>{text}</p>"
        f'<p><a href="{link}" style="display:inline-block;padding:.75rem 1.5rem;'
        'background:#1a5e63;color:#fff;border-radius:.5rem;text-decoration:none">'
        "بازگشت به جلسه‌نگار</a></p>"
        "<p>اگر دکمه کار نکرد، خودتان اپ جلسه‌نگار را باز کنید.</p></body></html>"
    )
    return HTMLResponse(html)


@router.api_route("/payments/{gateway}/callback", methods=["GET", "POST"], include_in_schema=False)
async def gateway_callback(gateway: str, request: Request) -> RedirectResponse:
    """Bank return URL.  Banks reach it with GET (ZarinPal, Zibal) or a form POST (SEP, Mellat)."""
    query = dict(request.query_params)
    token = query.pop("return_state" if gateway == gateway_settings.BAZAARPAY else "token", "")
    raw_attempt = query.pop("attempt", "")
    raw_tenant = query.pop("t", "")
    params = dict(query)
    if request.method == "POST":
        form = await request.form()
        params.update({k: v for k, v in form.items() if isinstance(v, str)})
    params = {key[:64]: value[:512] for key, value in params.items()}
    try:
        attempt_id = UUID(raw_attempt) if raw_attempt else None
        tenant_hint = UUID(raw_tenant) if raw_tenant else None
    except ValueError:
        return _result_redirect(None, "failed", gateway)
    jalase = await _is_jalase_tenant(tenant_hint)
    if gateway not in GATEWAYS or not token:
        return _result_redirect(None, "failed", gateway, jalase=jalase)
    try:
        outcome = await payments.handle_callback(
            gateway, params, token=token, attempt_id=attempt_id, tenant_hint=tenant_hint
        )
    except ApiError:
        return _result_redirect(None, "failed", gateway, jalase=jalase)
    except Exception:  # noqa: BLE001 - never show an error page to a buyer who may have paid
        logger.exception("payment callback failed", extra={"extra_fields": {"gateway": gateway}})
        return _result_redirect(None, "pending", gateway, jalase=jalase)
    jalase = jalase or await _is_jalase_tenant(outcome.tenant_id)
    return _result_redirect(outcome.order_id, outcome.result, gateway, jalase=jalase)


@router.get("/subscription")
async def get_subscription(principal: OrgAdminDep, session: TenantSession) -> dict[str, Any]:
    assert principal.tenant_id is not None
    value = await entitlements.effective(session, principal.tenant_id)
    row = None
    plan = None
    version = None
    if value.subscription_id:
        result = (
            await session.execute(
                select(Subscription, Plan, PlanVersion)
                .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
                .join(Plan, Plan.id == PlanVersion.plan_id)
                .where(Subscription.id == value.subscription_id)
            )
        ).one_or_none()
        if result:
            row, plan, version = result
    quota_start = None
    used = 0
    if value.period_start:
        quota_start = assistant_quota.period_start(value.period_start, datetime.now(UTC))
        used = await assistant_quota.used_messages(session, principal.tenant_id, quota_start)
    scheduled_change: dict[str, Any] | None = None
    if value.subscription_id:
        open_change = (
            await session.execute(
                select(SubscriptionChange, Plan.code, Plan.name)
                .join(PlanVersion, PlanVersion.id == SubscriptionChange.target_plan_version_id)
                .join(Plan, Plan.id == PlanVersion.plan_id)
                .where(
                    SubscriptionChange.subscription_id == value.subscription_id,
                    SubscriptionChange.status.in_(subscription_state.OPEN_CHANGE_STATUSES),
                )
                .order_by(SubscriptionChange.created_at.desc())
                .limit(1)
            )
        ).one_or_none()
        if open_change is not None:
            change, target_code, target_name = open_change
            scheduled_change = {
                "id": str(change.id),
                "kind": change.kind,
                "status": change.status,
                "target_plan_code": target_code,
                "target_plan_name": target_name,
                "extra_operators": change.requested_extra_operators,
                "effective_at": change.effective_at,
                "order_id": str(change.order_id) if change.order_id else None,
            }
    tokens = await token_quota.budget(session, principal.tenant_id, value=value)
    return {
        "llm_tokens_unlimited": tokens.unlimited,
        "llm_tokens_limit": None if tokens.unlimited else tokens.limit,
        "llm_tokens_used": tokens.used,
        "llm_tokens_plan_remaining": None if tokens.unlimited else tokens.plan_remaining,
        "llm_tokens_topup_remaining": tokens.topup_remaining,
        "llm_tokens_remaining": tokens.remaining,
        "llm_tokens_unavailable_events": tokens.unavailable_events,
        "scheduled_change": scheduled_change,
        "grace_ends_at": (
            subscription_state.grace_end(row, await subscription_state.grace_days(session))
            if row is not None and value.status == "grace"
            else None
        ),
        "id": str(value.subscription_id) if value.subscription_id else None,
        "status": value.status,
        "plan_code": plan.code if plan else None,
        "plan_name": plan.name if plan else None,
        "plan_version": version.version if version else None,
        "billing_period": row.billing_period if row else None,
        "cancel_at_period_end": row.cancel_at_period_end if row else False,
        "next_plan_version_id": str(row.next_plan_version_id)
        if row and row.next_plan_version_id
        else None,
        "base_operators": row.base_operators if row else 0,
        "extra_operators": row.extra_operators if row else 0,
        "max_operators": value.max_operators,
        "price_per_minute_toman": value.price_per_minute_toman,
        "assistant_tier": value.assistant_tier,
        "assistant_monthly_messages": value.assistant_monthly_messages,
        "assistant_messages_used": used,
        "assistant_messages_remaining": max(0, value.assistant_monthly_messages - used),
        "assistant_quota_period_start": quota_start if value.period_start else None,
        "assistant_source_limit": value.assistant_source_limit,
        "assistant_model": value.assistant_model,
        "period_start": value.period_start,
        "period_end": value.period_end,
        "plan_monthly_minutes": version.intro_minutes if version else 0,
    }


@router.post("/subscription/cancel-at-period-end")
async def cancel_subscription(
    request: Request, principal: OrgAdminDep, session: TenantSession
) -> dict[str, bool]:
    assert principal.tenant_id is not None
    row = (
        await session.execute(
            select(Subscription)
            .where(
                Subscription.tenant_id == principal.tenant_id,
                Subscription.status.in_(("active", "trialing")),
            )
            .order_by(Subscription.created_at.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if row is None:
        raise ApiError("not_found", "active subscription not found")
    if not row.cancel_at_period_end:
        row.cancel_at_period_end = True
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="subscription.cancel_scheduled",
            payload={"subscription_id": str(row.id)},
            ip=client_ip(request),
        )
    return {"cancel_at_period_end": True}


@router.post("/subscription/resume")
async def resume_subscription(
    request: Request, principal: OrgAdminDep, session: TenantSession
) -> dict[str, bool]:
    assert principal.tenant_id is not None
    row = (
        await session.execute(
            select(Subscription)
            .where(
                Subscription.tenant_id == principal.tenant_id,
                Subscription.status.in_(("active", "trialing")),
            )
            .order_by(Subscription.created_at.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if row is None:
        raise ApiError("not_found", "active subscription not found")
    if row.cancel_at_period_end:
        row.cancel_at_period_end = False
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=principal.tenant_id,
            action="subscription.resumed",
            payload={"subscription_id": str(row.id)},
            ip=client_ip(request),
        )
    return {"cancel_at_period_end": False}


def _change_request_hash(payload: SubscriptionChangeCreate) -> str:
    return hashlib.sha256(f"{payload.plan_code}:{payload.extra_operators}".encode()).hexdigest()


async def _change_replay(session: AsyncSession, change: SubscriptionChange) -> dict[str, Any]:
    if change.kind == "downgrade":
        return {
            "status": change.status,
            "change_id": str(change.id),
            "effective_at": change.effective_at,
        }
    order = await session.get(Order, change.order_id) if change.order_id else None
    return {
        "status": "payment_required" if change.status == "pending_payment" else change.status,
        "change_id": str(change.id),
        "order_id": str(order.id) if order else None,
        "amount_toman": order.amount_toman if order else None,
    }


@router.post("/subscription/change")
async def change_subscription(
    payload: SubscriptionChangeCreate,
    request: Request,
    principal: OrgAdminDep,
    session: TenantSession,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=128),
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    tenant_id = principal.tenant_id
    request_hash = _change_request_hash(payload)
    replay = (
        await session.execute(
            select(SubscriptionChange).where(
                SubscriptionChange.tenant_id == tenant_id,
                SubscriptionChange.idempotency_key == idempotency_key,
            )
        )
    ).scalar_one_or_none()
    if replay is not None:
        if replay.request_hash != request_hash:
            raise ApiError(
                "conflict_idempotency",
                "this idempotency key was already used for a different change",
            )
        return await _change_replay(session, replay)
    current = (
        await session.execute(
            select(Subscription)
            .where(Subscription.tenant_id == tenant_id, Subscription.status == "active")
            .order_by(Subscription.created_at.desc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if current is None:
        raise ApiError(
            "not_found",
            "active subscription not found; a trial or unpaid plan is bought at checkout",
        )
    now = datetime.now(UTC)
    if current.period_end <= now:
        raise ApiError("change_conflict", "the paid period has ended; renew the subscription first")
    plan, target = await commerce.plan_version_by_code(session, payload.plan_code)
    if plan.is_trial or not plan.sellable:
        raise ApiError("plan_not_sellable", "this plan cannot be selected")
    operator_count = int(
        (
            await session.execute(
                select(func.count(User.id)).where(
                    User.tenant_id == tenant_id, User.role == "operator"
                )
            )
        ).scalar_one()
    )
    if operator_count > target.base_operators + payload.extra_operators:
        raise ApiError(
            "quota_exceeded",
            "active operators exceed the target plan capacity; remove operators first",
        )
    current_version = await session.get(PlanVersion, current.plan_version_id)
    if current_version is None:
        raise ApiError("internal", "current plan version is missing")
    if current_version.id == target.id and current.extra_operators == payload.extra_operators:
        raise ApiError(
            "change_conflict", "the subscription already has this plan and operator count"
        )
    period = "annual"
    current_total, _ = commerce.subscription_amount(
        current_version, period, current.extra_operators
    )
    target_total, _ = commerce.subscription_amount(target, period, payload.extra_operators)
    open_changes = (
        (
            await session.execute(
                select(SubscriptionChange)
                .where(
                    SubscriptionChange.subscription_id == current.id,
                    SubscriptionChange.status.in_(subscription_state.OPEN_CHANGE_STATUSES),
                )
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    for old in open_changes:
        old.status = "canceled"
        old_order = (
            await session.get(Order, old.order_id, with_for_update=True) if old.order_id else None
        )
        if old_order is not None and old_order.status == "draft":
            old_order.status = "canceled"
    current.next_plan_version_id = None
    if target_total <= current_total:
        current.next_plan_version_id = target.id
        change = SubscriptionChange(
            tenant_id=tenant_id,
            subscription_id=current.id,
            kind="downgrade",
            status="scheduled",
            target_plan_version_id=target.id,
            requested_extra_operators=payload.extra_operators,
            effective_at=current.period_end,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            previous_plan_version_id=current.plan_version_id,
            previous_extra_operators=current.extra_operators,
        )
        session.add(change)
        await session.flush()
        await audit.record(
            session,
            actor_type="user",
            actor_id=principal.id,
            tenant_id=tenant_id,
            action="subscription.change_scheduled",
            payload={
                "subscription_id": str(current.id),
                "target_plan_version_id": str(target.id),
                "extra_operators": payload.extra_operators,
            },
            ip=client_ip(request),
        )
        return {
            "status": "scheduled",
            "change_id": str(change.id),
            "effective_at": current.period_end,
        }
    amount = commerce.prorated_amount(
        target_total - current_total, current.period_start, current.period_end, now
    )
    if amount <= 0:
        raise ApiError(
            "change_conflict",
            "the remaining period is too short for an upgrade; renew the subscription",
        )
    if (
        await session.execute(
            select(Order.id).where(
                Order.tenant_id == tenant_id, Order.idempotency_key == idempotency_key
            )
        )
    ).scalar_one_or_none() is not None:
        raise ApiError("conflict_idempotency", "this idempotency key was already used")
    admin = await session.get(User, principal.id)
    assert admin is not None
    order = Order(
        tenant_id=tenant_id,
        number=f"UP-{now:%Y%m%d}-{secrets.token_hex(4).upper()}",
        kind="subscription_upgrade",
        status="draft",
        amount_toman=amount,
        callback_token=secrets.token_urlsafe(32),
        idempotency_key=idempotency_key,
        customer_name=admin.display_name or admin.email,
        customer_email=admin.email,
        customer_mobile=admin.mobile_number or "",
        invoice_profile={},
    )
    session.add(order)
    await session.flush()
    session.add(
        OrderItem(
            order_id=order.id,
            tenant_id=tenant_id,
            kind="subscription_upgrade",
            description="ارتقای اشتراک",
            quantity=1,
            unit_price_toman=amount,
            total_toman=amount,
            metadata_json={
                "subscription_id": str(current.id),
                "target_plan_version_id": str(target.id),
                "extra_operators": payload.extra_operators,
            },
        )
    )
    await commerce.apply_tax(
        session, order, amount, (await get_commerce_settings(session)).tax_percent
    )
    change = SubscriptionChange(
        tenant_id=tenant_id,
        subscription_id=current.id,
        kind="upgrade",
        status="pending_payment",
        target_plan_version_id=target.id,
        requested_extra_operators=payload.extra_operators,
        effective_at=now,
        order_id=order.id,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        previous_plan_version_id=current.plan_version_id,
        previous_extra_operators=current.extra_operators,
    )
    session.add(change)
    await session.flush()
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=tenant_id,
        action="subscription.upgrade_requested",
        payload={
            "subscription_id": str(current.id),
            "order_id": str(order.id),
            "target_plan_version_id": str(target.id),
        },
        ip=client_ip(request),
    )
    return {
        "status": "payment_required",
        "change_id": str(change.id),
        "order_id": str(order.id),
        "amount_toman": order.amount_toman,
    }


@router.post("/subscription/changes/{change_id}/cancel")
async def cancel_subscription_change(
    change_id: UUID, request: Request, principal: OrgAdminDep, session: TenantSession
) -> dict[str, str]:
    assert principal.tenant_id is not None
    change = (
        await session.execute(
            select(SubscriptionChange)
            .where(
                SubscriptionChange.id == change_id,
                SubscriptionChange.tenant_id == principal.tenant_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if change is None:
        raise ApiError("not_found", "subscription change not found")
    if change.status not in subscription_state.OPEN_CHANGE_STATUSES:
        raise ApiError("change_conflict", "only a scheduled or unpaid change can be canceled")
    change.status = "canceled"
    subscription = await session.get(Subscription, change.subscription_id, with_for_update=True)
    if (
        subscription is not None
        and subscription.next_plan_version_id == change.target_plan_version_id
    ):
        subscription.next_plan_version_id = None
    order = (
        await session.get(Order, change.order_id, with_for_update=True) if change.order_id else None
    )
    if order is not None and order.status == "draft":
        order.status = "canceled"
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="subscription.change_canceled",
        payload={"change_id": str(change.id), "kind": change.kind},
        ip=client_ip(request),
    )
    return {"status": "canceled"}


@router.get("/orders")
async def list_orders(
    principal: OrgAdminDep,
    session: TenantSession,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=200),
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    total = int(
        (
            await session.execute(
                select(func.count(Order.id)).where(Order.tenant_id == principal.tenant_id)
            )
        ).scalar_one()
    )
    rows = (
        await session.execute(
            select(Order, Invoice.id)
            .outerjoin(Invoice, Invoice.order_id == Order.id)
            .where(Order.tenant_id == principal.tenant_id)
            .order_by(Order.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
    ).all()
    items = [
        {
            "id": str(row.id),
            "number": row.number,
            "kind": row.kind,
            "status": row.status,
            "amount_toman": row.amount_toman,
            "created_at": row.created_at,
            "paid_at": row.paid_at,
            "invoice_id": str(invoice_id) if invoice_id else None,
        }
        for row, invoice_id in rows
    ]
    return _page(items, total, offset, limit)


@router.get("/invoices/{invoice_id}")
async def get_invoice(
    invoice_id: UUID, principal: OrgAdminDep, session: TenantSession
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    row = (
        await session.execute(
            select(Invoice).where(
                Invoice.id == invoice_id, Invoice.tenant_id == principal.tenant_id
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise ApiError("not_found", "invoice not found")
    return {
        "id": str(row.id),
        "number": row.number,
        "amount_toman": row.amount_toman,
        "profile": row.profile_snapshot,
        "issued_at": row.issued_at,
    }


@router.get("/billing/credit-packages")
async def credit_packages(session: PublicSession) -> list[dict[str, Any]]:
    rows = (
        (
            await session.execute(
                select(Package).where(Package.active.is_(True)).order_by(Package.minutes)
            )
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(row.id),
            "name": row.name,
            "minutes": row.minutes,
            "price_toman": row.price_toman,
        }
        for row in rows
    ]


@router.post("/billing/credit-orders", status_code=status.HTTP_201_CREATED)
async def create_credit_order(
    payload: CreditOrderCreate,
    request: Request,
    principal: OrgAdminDep,
    session: TenantSession,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    if bool(payload.minutes) == bool(payload.package_id):
        raise ApiError("invalid_request", "select a package or enter custom minutes")
    minutes: int
    amount: int
    if payload.package_id:
        package = await session.get(Package, payload.package_id)
        if package is None or not package.active:
            raise ApiError("not_found", "credit package not found")
        # Ready packages are only minute bundles: the price is always minutes x the per-minute
        # price of the organization's plan, so packages and custom minutes can never disagree.
        minutes = package.minutes
        amount, _, _, _ = await _credit_amount(session, principal.tenant_id, minutes)
    else:
        minutes = int(payload.minutes or 0)
        amount, _, _, _ = await _credit_amount(session, principal.tenant_id, minutes)
    admin = await session.get(User, principal.id)
    assert admin is not None
    existing = (
        await session.execute(
            select(Order).where(
                Order.tenant_id == principal.tenant_id, Order.idempotency_key == idempotency_key
            )
        )
    ).scalar_one_or_none()
    if existing:
        return {"id": str(existing.id), "amount_toman": existing.amount_toman}
    order = Order(
        tenant_id=principal.tenant_id,
        number=f"CR-{datetime.now(UTC):%Y%m%d}-{secrets.token_hex(4).upper()}",
        kind="credit",
        status="draft",
        amount_toman=amount,
        callback_token=secrets.token_urlsafe(32),
        idempotency_key=idempotency_key,
        customer_name=admin.display_name or admin.email,
        customer_email=admin.email,
        customer_mobile=admin.mobile_number or "",
        invoice_profile={},
    )
    try:
        async with session.begin_nested():
            session.add(order)
            await session.flush()
    except IntegrityError:
        replay = (
            await session.execute(
                select(Order).where(
                    Order.tenant_id == principal.tenant_id,
                    Order.idempotency_key == idempotency_key,
                )
            )
        ).scalar_one_or_none()
        if replay is None:
            raise
        return {"id": str(replay.id), "amount_toman": replay.amount_toman}
    # The line total is authoritative; the unit price is rounded for display only.
    unit_price = (amount + minutes // 2) // minutes if minutes else 0
    session.add(
        OrderItem(
            order_id=order.id,
            tenant_id=principal.tenant_id,
            kind="credit",
            description=f"{minutes} دقیقه اعتبار تحلیل",
            quantity=minutes,
            unit_price_toman=unit_price,
            total_toman=amount,
            metadata_json={},
        )
    )
    await commerce.apply_tax(
        session, order, amount, (await get_commerce_settings(session)).tax_percent
    )
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="credit_order.created",
        payload={
            "order_id": str(order.id),
            "minutes": minutes,
            "amount_toman": order.amount_toman,
        },
        ip=client_ip(request),
    )
    return {"id": str(order.id), "amount_toman": order.amount_toman}


@router.get("/installation-requests")
async def list_installations(
    principal: OrgAdminDep,
    session: TenantSession,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=200),
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    total = int(
        (
            await session.execute(
                select(func.count(InstallationRequest.id)).where(
                    InstallationRequest.tenant_id == principal.tenant_id
                )
            )
        ).scalar_one()
    )
    rows = (
        (
            await session.execute(
                select(InstallationRequest)
                .where(InstallationRequest.tenant_id == principal.tenant_id)
                .order_by(InstallationRequest.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    items = [
        {
            "id": str(row.id),
            "kind": row.kind,
            "status": row.status,
            "pbx_type": row.pbx_type,
            "extension_count": row.extension_count,
            "scheduled_at": row.scheduled_at,
            "created_at": row.created_at,
            "order_id": str(row.order_id) if row.order_id else None,
        }
        for row in rows
    ]
    return _page(items, total, offset, limit)


@router.post("/installation-requests", status_code=status.HTTP_201_CREATED)
async def create_installation(
    payload: InstallationCreate,
    request: Request,
    principal: OrgAdminDep,
    session: TenantSession,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> dict[str, Any]:
    assert principal.tenant_id is not None
    if payload.kind != "initial":
        existing_order = (
            await session.execute(
                select(Order).where(
                    Order.tenant_id == principal.tenant_id,
                    Order.idempotency_key == idempotency_key,
                )
            )
        ).scalar_one_or_none()
        if existing_order is not None:
            existing_request = (
                await session.execute(
                    select(InstallationRequest).where(
                        InstallationRequest.order_id == existing_order.id
                    )
                )
            ).scalar_one_or_none()
            if existing_request is not None:
                return {
                    "id": str(existing_request.id),
                    "status": existing_request.status,
                    "order_id": str(existing_order.id),
                    "amount_toman": existing_order.amount_toman,
                }
    if payload.kind == "initial":
        previous = (
            await session.execute(
                select(InstallationRequest).where(
                    InstallationRequest.tenant_id == principal.tenant_id,
                    InstallationRequest.kind == "initial",
                )
            )
        ).scalar_one_or_none()
        if previous:
            raise ApiError(
                "conflict_idempotency", "initial installation has already been requested"
            )
    commerce_config = await get_commerce_settings(session)
    amount = {
        "initial": commerce_config.installation_initial_toman,
        "reinstall": commerce_config.installation_reinstall_toman,
        "dedicated": commerce_config.installation_dedicated_toman,
    }[payload.kind]
    order: Order | None = None
    if amount:
        admin = await session.get(User, principal.id)
        assert admin is not None
        order = Order(
            tenant_id=principal.tenant_id,
            number=f"IN-{datetime.now(UTC):%Y%m%d}-{secrets.token_hex(4).upper()}",
            kind="installation",
            status="draft",
            amount_toman=amount,
            callback_token=secrets.token_urlsafe(32),
            idempotency_key=idempotency_key,
            customer_name=admin.display_name or admin.email,
            customer_email=admin.email,
            customer_mobile=admin.mobile_number or "",
            invoice_profile={},
        )
        session.add(order)
        await session.flush()
        session.add(
            OrderItem(
                order_id=order.id,
                tenant_id=principal.tenant_id,
                kind="installation",
                description="نصب اختصاصی" if payload.kind == "dedicated" else "نصب مجدد عادی",
                quantity=1,
                unit_price_toman=amount,
                total_toman=amount,
                metadata_json={"installation_kind": payload.kind},
            )
        )
        await commerce.apply_tax(session, order, amount, commerce_config.tax_percent)
    row = InstallationRequest(
        tenant_id=principal.tenant_id,
        order_id=order.id if order else None,
        kind=payload.kind,
        # Keep the installation state machine limited to its documented
        # states.  The linked order is the source of truth before payment.
        status="requested",
        pbx_type=payload.pbx_type,
        pbx_version=payload.pbx_version,
        extension_count=payload.extension_count,
        connection_method=payload.connection_method,
        technical_contact=payload.technical_contact,
        preferred_time=payload.preferred_time,
        notes=payload.notes,
    )
    session.add(row)
    await session.flush()
    await audit.record(
        session,
        actor_type="user",
        actor_id=principal.id,
        tenant_id=principal.tenant_id,
        action="installation.created",
        payload={
            "installation_id": str(row.id),
            "order_id": str(order.id) if order else None,
            "kind": row.kind,
        },
        ip=client_ip(request),
    )
    return {
        "id": str(row.id),
        "status": row.status,
        "order_id": str(order.id) if order else None,
        "amount_toman": order.amount_toman if order else 0,
    }


def _page(items: list[dict[str, Any]], total: int, offset: int, limit: int) -> dict[str, Any]:
    next_cursor = str(offset + limit) if offset + len(items) < total else None
    return {"items": items, "next_cursor": next_cursor, "total": total}


async def _locate_tenant_record(model: Any, record_id: UUID) -> UUID:
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            found = (
                await tenant_session.execute(
                    select(model.id).where(
                        model.id == record_id,
                        model.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if found is not None:
                return tenant_id
    raise ApiError("not_found", "record not found")


@router.get("/admin/commerce/overview")
async def admin_commerce_overview(staff: StaffDep, session: StaffSession) -> dict[str, Any]:
    now = datetime.now(UTC)
    month_start = (
        now.astimezone(ZoneInfo("Asia/Tehran"))
        .replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        .astimezone(UTC)
    )
    revenue_month = 0
    pending_orders = 0
    payment_attention = 0
    subscription_counts: dict[str, int] = {}
    renewals_due = 0
    refunds_total = 0
    installations_open = 0
    tenants_with_subscription: set[UUID] = set()
    tenant_ids = await routable_tenant_ids()
    for tenant_id in tenant_ids:
        async with session_scope(tenant_id) as tenant_session:
            revenue_month += int(
                (
                    await tenant_session.execute(
                        select(func.coalesce(func.sum(Order.amount_toman), 0)).where(
                            Order.tenant_id == tenant_id,
                            Order.status.in_(("paid", "partially_refunded", "refunded")),
                            Order.paid_at >= month_start,
                        )
                    )
                ).scalar_one()
            )
            # Net revenue: money refunded this month leaves this month's total.
            revenue_month -= int(
                (
                    await tenant_session.execute(
                        select(func.coalesce(func.sum(Refund.amount_toman), 0)).where(
                            Refund.tenant_id == tenant_id,
                            Refund.status == "completed",
                            Refund.created_at >= month_start,
                        )
                    )
                ).scalar_one()
            )
            pending_orders += int(
                (
                    await tenant_session.execute(
                        select(func.count(Order.id)).where(
                            Order.tenant_id == tenant_id,
                            Order.status.in_(("draft", "pending_payment")),
                        )
                    )
                ).scalar_one()
            )
            payment_attention += int(
                (
                    await tenant_session.execute(
                        select(func.count(PaymentAttempt.id)).where(
                            PaymentAttempt.tenant_id == tenant_id,
                            PaymentAttempt.status == "pending_verification",
                        )
                    )
                ).scalar_one()
            )
            for subscription_status, count in (
                await tenant_session.execute(
                    select(Subscription.status, func.count(Subscription.id))
                    .where(Subscription.tenant_id == tenant_id)
                    .group_by(Subscription.status)
                )
            ).all():
                subscription_counts[subscription_status] = subscription_counts.get(
                    subscription_status, 0
                ) + int(count)
                tenants_with_subscription.add(tenant_id)
            renewals_due += int(
                (
                    await tenant_session.execute(
                        select(func.count(Subscription.id)).where(
                            Subscription.tenant_id == tenant_id,
                            Subscription.status == "active",
                            Subscription.period_end <= now + timedelta(days=7),
                            Subscription.period_end > now,
                        )
                    )
                ).scalar_one()
            )
            refunds_total += int(
                (
                    await tenant_session.execute(
                        select(func.coalesce(func.sum(Refund.amount_toman), 0)).where(
                            Refund.tenant_id == tenant_id, Refund.status == "completed"
                        )
                    )
                ).scalar_one()
            )
            installations_open += int(
                (
                    await tenant_session.execute(
                        select(func.count(InstallationRequest.id)).where(
                            InstallationRequest.tenant_id == tenant_id,
                            InstallationRequest.status.not_in(("completed", "canceled")),
                        )
                    )
                ).scalar_one()
            )
    leads_new = int(
        (
            await session.execute(
                select(func.count(ContactLead.id)).where(ContactLead.status == "new")
            )
        ).scalar_one()
    )
    missing_subscriptions = len(set(tenant_ids) - tenants_with_subscription)
    return {
        "revenue_month_toman": revenue_month,
        "pending_orders": pending_orders,
        "payments_need_attention": payment_attention,
        "subscriptions": subscription_counts,
        "renewals_due": renewals_due,
        "refunds_total_toman": refunds_total,
        "new_leads": leads_new,
        "open_installations": installations_open,
        "missing_subscriptions": missing_subscriptions,
    }


@router.get("/admin/commerce/leads")
async def admin_leads(
    staff: StaffDep,
    session: StaffSession,
    q: str | None = None,
    lead_status: str | None = Query(default=None, alias="status"),
    cursor: int = 0,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    stmt = select(ContactLead)
    if lead_status:
        stmt = stmt.where(ContactLead.status == lead_status)
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                ContactLead.name.ilike(term),
                ContactLead.organization.ilike(term),
                ContactLead.mobile.ilike(latin_digits(term)),
                ContactLead.email.ilike(term),
            )
        )
    total = int(
        (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    )
    rows = (
        (
            await session.execute(
                stmt.order_by(ContactLead.created_at.desc()).offset(cursor).limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return _page(
        [
            {
                "id": str(row.id),
                "name": row.name,
                "organization": row.organization,
                "mobile": row.mobile,
                "email": row.email,
                "message": row.message,
                "source": row.source,
                "status": row.status,
                "owner_id": str(row.owner_id) if row.owner_id else None,
                "internal_notes": row.internal_notes,
                "follow_up_at": row.follow_up_at,
                "created_at": row.created_at,
            }
            for row in rows
        ],
        total,
        cursor,
        limit,
    )


@router.patch("/admin/commerce/leads/{lead_id}")
async def update_admin_lead(
    lead_id: UUID, payload: LeadUpdate, request: Request, staff: StaffDep, session: StaffSession
) -> dict[str, Any]:
    row = await session.get(ContactLead, lead_id, with_for_update=True)
    if row is None:
        raise ApiError("not_found", "contact lead not found")
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(row, field, value)
    row.owner_id = staff.id
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="contact_lead.update",
        payload={
            "lead_id": str(row.id),
            "changes": {
                key: str(value) if isinstance(value, datetime) else value
                for key, value in changes.items()
            },
        },
        ip=client_ip(request),
    )
    return {"id": str(row.id), "status": row.status}


async def _version_counts() -> dict[UUID, int]:
    """Subscriptions per plan version; one query on a shared database, a walk otherwise."""
    counts: dict[UUID, int] = {}
    if not get_settings().tenant_databases_enabled:
        async with session_scope(staff=True) as staff_session:
            for version_id, count in (
                await staff_session.execute(
                    select(Subscription.plan_version_id, func.count(Subscription.id)).group_by(
                        Subscription.plan_version_id
                    )
                )
            ).all():
                counts[version_id] = int(count)
        return counts
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            for version_id, count in (
                await tenant_session.execute(
                    select(Subscription.plan_version_id, func.count(Subscription.id))
                    .where(Subscription.tenant_id == tenant_id)
                    .group_by(Subscription.plan_version_id)
                )
            ).all():
                counts[version_id] = counts.get(version_id, 0) + int(count)
    return counts


@router.get("/admin/commerce/plans")
async def admin_plans(
    staff: StaffDep,
    session: StaffSession,
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=200),
    product: Literal["sedasanj", "jalase_negar"] | None = None,
) -> dict[str, Any]:
    # Outer join: a plan that has no version yet must still be listed so its first one can be made.
    stmt = select(Plan, PlanVersion).outerjoin(PlanVersion, PlanVersion.plan_id == Plan.id)
    if product is not None:
        stmt = stmt.where(Plan.product == product)
    total = int(
        (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    )
    rows = (
        await session.execute(
            stmt.order_by(Plan.sort_order, Plan.code, PlanVersion.version.desc().nulls_last())
            .offset(cursor)
            .limit(limit)
        )
    ).all()
    counts = await _version_counts()
    items = [
        {
            **_plan_summary(plan),
            "subscription_count": int(counts.get(version.id, 0)) if version else 0,
            "monthly_price_toman": version.monthly_price_toman if version else None,
            **(_plan_out(plan, version) if version else {"id": None, "plan_id": str(plan.id)}),
        }
        for plan, version in rows
    ]
    return _page(items, total, cursor, limit)


PROTECTED_PLAN_CODES = ("demo", "legacy_custom")


@router.post("/admin/commerce/plans", status_code=status.HTTP_201_CREATED)
async def create_plan(
    payload: PlanCreate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> dict[str, Any]:
    if (
        await session.execute(select(Plan.id).where(Plan.code == payload.code))
    ).scalar_one_or_none() is not None:
        raise ApiError("plan_code_exists", "plan code already exists; choose another code")
    if payload.is_trial and payload.sellable:
        raise ApiError("invalid_request", "a trial plan cannot be sellable")
    row = Plan(**payload.model_dump(), active=True)
    session.add(row)
    await session.flush()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="plan.created",
        payload={"plan_id": str(row.id), "code": row.code},
        ip=client_ip(request),
    )
    return _plan_summary(row)


@router.patch("/admin/commerce/plans/{plan_code}")
async def update_plan(
    plan_code: str,
    payload: PlanUpdate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    row = (
        await session.execute(select(Plan).where(Plan.code == plan_code).with_for_update())
    ).scalar_one_or_none()
    if row is None:
        raise ApiError("not_found", "plan not found")
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    changes.pop("reason", None)
    if row.code in PROTECTED_PLAN_CODES and changes.get("active") is False:
        raise ApiError("plan_in_use", "this system plan cannot be deactivated")
    if row.is_trial and changes.get("sellable"):
        raise ApiError("invalid_request", "a trial plan cannot be sellable")
    subscribers = 0
    if changes.get("active") is False and row.active:
        subscribers = int(
            (
                await session.execute(
                    select(func.count(Subscription.id))
                    .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
                    .where(
                        PlanVersion.plan_id == row.id,
                        Subscription.status.in_(("active", "trialing", "pending_payment")),
                    )
                )
            ).scalar_one()
        )
    for field, value in changes.items():
        setattr(row, field, value)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="plan.update",
        payload={
            "plan": plan_code,
            "changes": changes,
            "reason": payload.reason,
            "live_subscriptions": subscribers,
        },
        ip=client_ip(request),
    )
    return {**_plan_summary(row), "live_subscriptions": subscribers}


async def _make_version(
    plan_code: str,
    payload: PlanVersionCreate,
    request: Request,
    staff: Any,
    session: AsyncSession,
    *,
    product: str,
) -> dict[str, Any]:
    plan = (
        await session.execute(select(Plan).where(Plan.code == plan_code).with_for_update())
    ).scalar_one_or_none()
    if plan is None:
        raise ApiError("not_found", "plan not found")
    if plan.product != product:
        raise ApiError("invalid_request", "this plan belongs to the other product's price form")
    next_version = (
        int(
            (
                await session.execute(
                    select(func.coalesce(func.max(PlanVersion.version), 0)).where(
                        PlanVersion.plan_id == plan.id
                    )
                )
            ).scalar_one()
        )
        + 1
    )
    row = PlanVersion(
        plan_id=plan.id,
        version=next_version,
        status="draft",
        created_by=staff.id,
        **payload.model_dump(),
    )
    session.add(row)
    await session.flush()
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="plan_version.created",
        payload={"plan": plan.code, "version": next_version},
        ip=client_ip(request),
    )
    return _plan_out(plan, row)


@router.post("/admin/commerce/plans/{plan_code}/versions", status_code=status.HTTP_201_CREATED)
async def create_plan_version(
    plan_code: str,
    payload: PlanVersionCreate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    return await _make_version(plan_code, payload, request, staff, session, product="sedasanj")


@router.post(
    "/admin/commerce/plans/{plan_code}/jalase-versions", status_code=status.HTTP_201_CREATED
)
async def create_jalase_plan_version(
    plan_code: str,
    payload: JalasePlanVersionCreate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    return await _make_version(plan_code, payload, request, staff, session, product="jalase_negar")


@router.post("/admin/commerce/plan-versions/{version_id}/publish")
async def publish_plan_version(
    version_id: UUID,
    payload: PlanPublish,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    version = await session.get(PlanVersion, version_id, with_for_update=True)
    if version is None:
        raise ApiError("not_found", "plan version not found")
    if version.status != "draft":
        raise ApiError("invalid_request", "only draft versions can be published")
    plan = await session.get(Plan, version.plan_id)
    assert plan is not None
    if plan.code == "legacy_custom":
        raise ApiError("invalid_request", "legacy custom plan versions cannot be published")
    now = datetime.now(UTC)
    effective_at = payload.effective_at or now
    if effective_at < now - timedelta(minutes=5):
        raise ApiError("invalid_request", "effective_at cannot be in the past")
    if plan.sellable and not plan.is_trial:
        if plan.product == "jalase_negar":
            if version.monthly_price_toman <= 0:
                raise ApiError(
                    "invalid_request", "a sellable plan needs a monthly price above zero"
                )
        elif (version.annual_price_toman or 0) <= 0:
            raise ApiError("invalid_request", "a sellable plan needs an annual price above zero")
    if plan.is_trial and not version.trial_days:
        raise ApiError("invalid_request", "a trial plan version needs trial_days")
    version.status = "published"
    version.published_at = now
    version.effective_at = effective_at
    if effective_at <= now + timedelta(minutes=5):
        # The newer version takes over the catalog now; keep one live version per plan.
        for previous in (
            (
                await session.execute(
                    select(PlanVersion)
                    .where(
                        PlanVersion.plan_id == plan.id,
                        PlanVersion.status == "published",
                        PlanVersion.version < version.version,
                    )
                    .with_for_update()
                )
            )
            .scalars()
            .all()
        ):
            previous.status = "retired"
            previous.retired_at = now
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="plan_version.published",
        payload={
            "plan": plan.code,
            "version": version.version,
            "effective_at": version.effective_at.isoformat(),
            "reason": payload.reason,
        },
        ip=client_ip(request),
    )
    return _plan_out(plan, version)


@router.post("/admin/commerce/plan-versions/{version_id}/retire")
async def retire_plan_version(
    version_id: UUID,
    payload: PlanRetire,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
) -> dict[str, Any]:
    version = await session.get(PlanVersion, version_id, with_for_update=True)
    if version is None:
        raise ApiError("not_found", "plan version not found")
    if version.status == "retired":
        return {"id": str(version.id), "status": version.status}
    plan = await session.get(Plan, version.plan_id, with_for_update=True)
    assert plan is not None
    subscriptions = int(
        (
            await session.execute(
                select(func.count(Subscription.id)).where(
                    Subscription.plan_version_id == version.id,
                    Subscription.status.in_(("active", "trialing", "pending_payment")),
                )
            )
        ).scalar_one()
    )
    others = int(
        (
            await session.execute(
                select(func.count(PlanVersion.id)).where(
                    PlanVersion.plan_id == plan.id,
                    PlanVersion.status == "published",
                    PlanVersion.id != version.id,
                )
            )
        ).scalar_one()
    )
    if version.status == "published" and plan.active and others == 0 and not payload.force:
        raise ApiError(
            "plan_in_use",
            "this is the only published version of an active plan; publish a replacement "
            "first or confirm the retirement with force",
        )
    version.status = "retired"
    version.retired_at = datetime.now(UTC)
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="plan_version.retired",
        payload={
            "version_id": str(version.id),
            "reason": payload.reason,
            "forced": payload.force,
            "live_subscriptions": subscriptions,
        },
        ip=client_ip(request),
    )
    return {"id": str(version.id), "status": version.status, "live_subscriptions": subscriptions}


def _subscription_item(
    sub: Subscription, plan: Plan, version: PlanVersion, tenant_name: str
) -> dict[str, Any]:
    return {
        "id": str(sub.id),
        "tenant_id": str(sub.tenant_id),
        "tenant_name": tenant_name,
        "plan_code": plan.code,
        "plan_name": plan.name,
        "plan_version": version.version,
        "status": sub.status,
        "billing_period": "legacy_monthly"
        if sub.billing_period == "monthly"
        else sub.billing_period,
        "period_start": sub.period_start,
        "period_end": sub.period_end,
        "cancel_at_period_end": sub.cancel_at_period_end,
        "base_operators": sub.base_operators,
        "extra_operators": sub.extra_operators,
        "assistant_monthly_messages": sub.assistant_monthly_messages,
        "llm_monthly_tokens": sub.llm_monthly_tokens,
        "next_plan_version_id": str(sub.next_plan_version_id) if sub.next_plan_version_id else None,
    }


@router.get("/admin/commerce/subscriptions")
async def admin_subscriptions(
    staff: StaffDep,
    session: StaffSession,
    q: str | None = None,
    subscription_status: str | None = Query(default=None, alias="status"),
    plan_code: str | None = Query(default=None, max_length=32),
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    needle = q.strip().lower() if q else None
    if not get_settings().tenant_databases_enabled:
        # One shared database: filter, count and page in SQL instead of walking tenants.
        stmt = (
            select(Subscription, Plan, PlanVersion, Tenant.name)
            .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
            .join(Plan, Plan.id == PlanVersion.plan_id)
            .join(Tenant, Tenant.id == Subscription.tenant_id)
        )
        if subscription_status:
            stmt = stmt.where(Subscription.status == subscription_status)
        if plan_code:
            stmt = stmt.where(Plan.code == plan_code)
        if needle:
            like = f"%{needle.replace('%', '').replace('_', '')}%"
            stmt = stmt.where(Tenant.name.ilike(like) | Plan.name.ilike(like))
        total = int(
            (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
        )
        rows = (
            await session.execute(
                stmt.order_by(Subscription.created_at.desc(), Subscription.id)
                .offset(cursor)
                .limit(limit)
            )
        ).all()
        items = [_subscription_item(sub, plan, ver, name) for sub, plan, ver, name in rows]
        return _page(items, total, cursor, limit)

    tenant_names: dict[UUID, str] = {
        row[0]: row[1] for row in (await session.execute(select(Tenant.id, Tenant.name))).all()
    }
    collected: list[tuple[datetime, dict[str, Any]]] = []
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            tenant_stmt = (
                select(Subscription, Plan, PlanVersion)
                .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
                .join(Plan, Plan.id == PlanVersion.plan_id)
                .where(Subscription.tenant_id == tenant_id)
            )
            if subscription_status:
                tenant_stmt = tenant_stmt.where(Subscription.status == subscription_status)
            if plan_code:
                tenant_stmt = tenant_stmt.where(Plan.code == plan_code)
            tenant_rows = (await tenant_session.execute(tenant_stmt)).all()
        tenant_name = tenant_names.get(tenant_id, "")
        for sub, plan, version in tenant_rows:
            if needle and needle not in f"{tenant_name} {plan.name}".lower():
                continue
            collected.append((sub.created_at, _subscription_item(sub, plan, version, tenant_name)))
    collected.sort(key=lambda pair: pair[0], reverse=True)
    return _page(
        [item for _, item in collected[cursor : cursor + limit]], len(collected), cursor, limit
    )


@router.get("/admin/commerce/tenants/{tenant_id}")
async def admin_tenant_commerce(
    tenant_id: UUID, staff: StaffDep, session: StaffSession
) -> dict[str, Any]:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError("not_found", "tenant not found")
    async with session_scope(tenant_id) as tenant_session:
        subscriptions = (
            (
                await tenant_session.execute(
                    select(Subscription)
                    .where(Subscription.tenant_id == tenant_id)
                    .order_by(Subscription.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        orders = (
            (
                await tenant_session.execute(
                    select(Order)
                    .where(Order.tenant_id == tenant_id)
                    .order_by(Order.created_at.desc())
                    .limit(200)
                )
            )
            .scalars()
            .all()
        )
        grants = (
            (
                await tenant_session.execute(
                    select(CreditGrant)
                    .where(CreditGrant.tenant_id == tenant_id)
                    .order_by(CreditGrant.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        reservations = (
            (
                await tenant_session.execute(
                    select(CreditReservation)
                    .where(CreditReservation.tenant_id == tenant_id)
                    .order_by(CreditReservation.created_at.desc())
                    .limit(200)
                )
            )
            .scalars()
            .all()
        )
        ledger = (
            (
                await tenant_session.execute(
                    select(LedgerEntry)
                    .where(LedgerEntry.tenant_id == tenant_id)
                    .order_by(LedgerEntry.created_at.desc())
                    .limit(200)
                )
            )
            .scalars()
            .all()
        )
        audit_rows = (
            (
                await tenant_session.execute(
                    select(AuditEvent)
                    .where(AuditEvent.tenant_id == tenant_id)
                    .order_by(AuditEvent.created_at.desc())
                    .limit(200)
                )
            )
            .scalars()
            .all()
        )
        current_subscription = next(
            (item for item in subscriptions if item.status in ("active", "trialing")), None
        )
        quota_start = (
            assistant_quota.period_start(current_subscription.period_start, datetime.now(UTC))
            if current_subscription
            else None
        )
        assistant_used = (
            await assistant_quota.used_messages(tenant_session, tenant_id, quota_start)
            if quota_start
            else 0
        )
    return {
        "subscriptions": [
            {
                "id": str(row.id),
                "plan_version_id": str(row.plan_version_id),
                "status": row.status,
                "billing_period": row.billing_period,
                "period_start": row.period_start,
                "period_end": row.period_end,
                "cancel_at_period_end": row.cancel_at_period_end,
                "base_operators": row.base_operators,
                "extra_operators": row.extra_operators,
                "price_per_minute_toman": row.price_per_minute_toman,
                "assistant_monthly_messages": row.assistant_monthly_messages,
                "llm_monthly_tokens": row.llm_monthly_tokens,
            }
            for row in subscriptions
        ],
        "orders": [_order_summary(row) for row in orders],
        "credit_grants": [
            {
                "id": str(row.id),
                "source": row.source,
                "source_id": str(row.source_id) if row.source_id else None,
                "total_seconds": row.total_seconds,
                "remaining_seconds": row.remaining_seconds,
                "expires_at": row.expires_at,
                "created_at": row.created_at,
            }
            for row in grants
        ],
        "reservations": [
            {
                "id": str(row.id),
                "call_id": str(row.call_id),
                "seconds": row.seconds,
                "status": row.status,
                "created_at": row.created_at,
            }
            for row in reservations
        ],
        "ledger": [
            {
                "id": str(row.id),
                "kind": row.kind,
                "seconds_delta": row.seconds_delta,
                "toman_delta": row.toman_delta,
                "created_at": row.created_at,
            }
            for row in ledger
        ],
        "assistant_messages_total": assistant_used,
        "audit": [
            {
                "id": str(row.id),
                "actor_type": row.actor_type,
                "actor_id": str(row.actor_id) if row.actor_id else None,
                "action": row.action,
                "payload": row.payload,
                "created_at": row.created_at,
            }
            for row in audit_rows
        ],
    }


@router.post("/admin/commerce/subscriptions/{subscription_id}/actions")
async def admin_subscription_action(
    subscription_id: UUID,
    payload: SubscriptionAdminAction,
    request: Request,
    staff: StaffDep,
    session: StaffSession,
) -> dict[str, Any]:
    tenant_id = await _locate_tenant_record(Subscription, subscription_id)
    async with session_scope(tenant_id) as tenant_session:
        row = await tenant_session.get(Subscription, subscription_id, with_for_update=True)
        if row is None:
            raise ApiError("not_found", "subscription not found")
        now = datetime.now(UTC)
        if payload.action == "cancel_at_period_end":
            if row.status not in {"active", "trialing"}:
                raise ApiError("invalid_request", "only live subscriptions can be canceled")
            row.cancel_at_period_end = True
        elif payload.action == "resume":
            if row.status != "active":
                raise ApiError("invalid_request", "only active subscriptions can be resumed")
            row.cancel_at_period_end = False
        elif payload.action == "stop_now":
            if row.status not in {"active", "trialing"}:
                raise ApiError("invalid_request", "subscription is not live")
            row.status = "canceled"
            row.period_end = now
            row.next_plan_version_id = None
            await subscription_state.close_open_changes(tenant_session, row.id, status="canceled")
            # Stopping now also ends this term's plan minutes; prepaid credit is untouched.
            await tenant_session.execute(
                update(CreditGrant)
                .where(
                    CreditGrant.tenant_id == row.tenant_id,
                    CreditGrant.source == "monthly_plan",
                    CreditGrant.expires_at > now,
                )
                .values(expires_at=now)
            )
            cache = await billing._lock_cache(tenant_session, row.tenant_id)
            await plan_credit.expire_lapsed_grants(tenant_session, row.tenant_id, cache, now)
        elif payload.action == "extend":
            if not payload.days:
                raise ApiError("invalid_request", "days are required")
            if row.status not in {"active", "expired"}:
                raise ApiError("invalid_request", "subscription cannot be extended")
            row.period_end = max(row.period_end, now) + timedelta(days=payload.days)
            row.status = "active"
        elif payload.action == "extend_trial":
            if not payload.days:
                raise ApiError("invalid_request", "days are required")
            if row.status != "trialing":
                raise ApiError("invalid_request", "only trial subscriptions can extend a trial")
            row.period_end += timedelta(days=payload.days)
        row.updated_at = now
        await audit.record(
            tenant_session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=row.tenant_id,
            action=f"subscription.{payload.action}",
            payload={
                "subscription_id": str(row.id),
                "days": payload.days,
                "reason": payload.reason,
            },
            ip=client_ip(request),
        )
        return {
            "id": str(row.id),
            "status": row.status,
            "period_end": row.period_end,
            "cancel_at_period_end": row.cancel_at_period_end,
        }


def _order_summary(row: Order, tenant_name: str | None = None) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "tenant_id": str(row.tenant_id),
        "tenant_name": tenant_name,
        "number": row.number,
        "kind": row.kind,
        "status": row.status,
        "amount_toman": row.amount_toman,
        "customer_name": row.customer_name,
        "customer_mobile": row.customer_mobile,
        "created_at": row.created_at,
        "paid_at": row.paid_at,
    }


@router.get("/admin/commerce/orders")
async def admin_orders(
    staff: StaffDep,
    session: StaffSession,
    q: str | None = None,
    order_status: str | None = Query(default=None, alias="status"),
    cursor: int = 0,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    tenant_names: dict[UUID, str] = {
        row[0]: row[1] for row in (await session.execute(select(Tenant.id, Tenant.name))).all()
    }
    items: list[dict[str, Any]] = []
    normalized_query = q.strip().lower() if q else None
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            stmt = select(Order).where(Order.tenant_id == tenant_id)
            if order_status:
                stmt = stmt.where(Order.status == order_status)
            rows = (await tenant_session.execute(stmt)).scalars().all()
            for order in rows:
                item = _order_summary(order, tenant_names.get(tenant_id))
                if normalized_query and normalized_query not in " ".join(
                    str(value or "").lower()
                    for value in (order.number, order.customer_mobile, item["tenant_name"])
                ):
                    continue
                items.append(item)
    items.sort(key=lambda item: item["created_at"], reverse=True)
    total = len(items)
    return _page(items[cursor : cursor + limit], total, cursor, limit)


@router.get("/admin/commerce/orders/{order_id}")
async def admin_order_detail(
    order_id: UUID, staff: StaffDep, session: StaffSession
) -> dict[str, Any]:
    tenant_id = await _locate_tenant_record(Order, order_id)
    async with session_scope(tenant_id) as tenant_session:
        order = await tenant_session.get(Order, order_id)
        if order is None:
            raise ApiError("not_found", "order not found")
        items = (
            (await tenant_session.execute(select(OrderItem).where(OrderItem.order_id == order.id)))
            .scalars()
            .all()
        )
        attempts = (
            (
                await tenant_session.execute(
                    select(PaymentAttempt)
                    .where(PaymentAttempt.order_id == order.id)
                    .order_by(PaymentAttempt.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        invoice = (
            await tenant_session.execute(select(Invoice).where(Invoice.order_id == order.id))
        ).scalar_one_or_none()
        refunds = (
            (
                await tenant_session.execute(
                    select(Refund)
                    .where(Refund.order_id == order.id)
                    .order_by(Refund.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
    return {
        **_order_summary(order),
        "customer_email": order.customer_email,
        "invoice_profile": order.invoice_profile,
        "terms_version": order.terms_version,
        "items": [
            {
                "id": str(item.id),
                "kind": item.kind,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price_toman": item.unit_price_toman,
                "total_toman": item.total_toman,
                "metadata": item.metadata_json,
            }
            for item in items
        ],
        "payments": [
            {
                "id": str(item.id),
                "status": item.status,
                "gateway": item.gateway,
                "amount_rial": item.amount_rial,
                "authority_hint": f"…{item.authority[-8:]}" if item.authority else None,
                "ref_id": item.ref_id,
                "created_at": item.created_at,
                "verified_at": item.verified_at,
            }
            for item in attempts
        ],
        "invoice": {
            "id": str(invoice.id),
            "number": invoice.number,
            "amount_toman": invoice.amount_toman,
            "profile": invoice.profile_snapshot,
            "issued_at": invoice.issued_at,
        }
        if invoice
        else None,
        "refunds": [
            {
                "id": str(item.id),
                "amount_toman": item.amount_toman,
                "status": item.status,
                "method": item.method,
                "reason": item.reason,
                "gateway_reference": item.gateway_reference,
                "created_at": item.created_at,
            }
            for item in refunds
        ],
    }


@router.post("/admin/commerce/orders/{order_id}/cancel")
async def cancel_admin_order(
    order_id: UUID, payload: ReasonAction, request: Request, staff: StaffDep, session: StaffSession
) -> dict[str, Any]:
    tenant_id = await _locate_tenant_record(Order, order_id)
    async with session_scope(tenant_id) as tenant_session:
        order = await tenant_session.get(Order, order_id, with_for_update=True)
        if order is None:
            raise ApiError("not_found", "order not found")
        if order.status not in {"draft", "pending_payment"}:
            raise ApiError("invalid_request", "paid or fulfilled orders cannot be canceled")
        order.status = "canceled"
        await audit.record(
            tenant_session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=order.tenant_id,
            action="order.canceled",
            payload={"order_id": str(order.id), "reason": payload.reason},
            ip=client_ip(request),
        )
        return {"id": str(order.id), "status": order.status}


@router.get("/admin/commerce/payments")
async def admin_payments(
    staff: StaffDep,
    session: StaffSession,
    payment_status: str | None = Query(default=None, alias="status"),
    needs_attention: bool = False,
    cursor: int = 0,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows: list[PaymentAttempt] = []
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            stmt = select(PaymentAttempt).where(PaymentAttempt.tenant_id == tenant_id)
            if payment_status:
                stmt = stmt.where(PaymentAttempt.status == payment_status)
            if needs_attention:
                # Money was taken by the bank but the order could not be applied.
                stmt = stmt.where(
                    PaymentAttempt.status == "pending_verification",
                    PaymentAttempt.failure_code.like("fulfill_failed:%"),
                )
            rows.extend((await tenant_session.execute(stmt)).scalars())
    rows.sort(key=lambda row: row.created_at, reverse=True)
    total = len(rows)
    page_rows = rows[cursor : cursor + limit]
    return _page(
        [
            {
                "id": str(row.id),
                "order_id": str(row.order_id),
                "tenant_id": str(row.tenant_id),
                "status": row.status,
                "gateway": row.gateway,
                "amount_rial": row.amount_rial,
                "authority_hint": f"…{row.authority[-8:]}" if row.authority else None,
                "ref_id": row.ref_id,
                "rrn": row.rrn,
                "card_pan": row.card_pan,
                "failure_code": row.failure_code,
                "needs_attention": row.status == "pending_verification"
                and (row.failure_code or "").startswith("fulfill_failed:"),
                "order_ref": row.order_ref,
                "settled_at": row.settled_at,
                "gateway_label": GATEWAYS[row.gateway].label
                if row.gateway in GATEWAYS
                else row.gateway,
                "created_at": row.created_at,
                "verified_at": row.verified_at,
            }
            for row in page_rows
        ],
        total,
        cursor,
        limit,
    )


@router.post("/admin/commerce/payments/{payment_id}/reconcile")
async def reconcile_payment(
    payment_id: UUID, request: Request, staff: StaffDep, session: StaffSession
) -> dict[str, str]:
    tenant_id = await _locate_tenant_record(PaymentAttempt, payment_id)
    async with session_scope(tenant_id) as tenant_session:
        order = await payments.reconcile_attempt(tenant_session, payment_id)
        await audit.record(
            tenant_session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=order.tenant_id,
            action="payment.reconciled",
            payload={"payment_id": str(payment_id), "order_id": str(order.id)},
            ip=client_ip(request),
        )
        return {"order_id": str(order.id), "status": order.status}


@router.post("/admin/commerce/orders/{order_id}/refunds", status_code=status.HTTP_201_CREATED)
async def create_admin_refund(
    order_id: UUID,
    payload: RefundCreate,
    request: Request,
    staff: SuperAdminDep,
    session: StaffSession,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> dict[str, Any]:
    tenant_id = await _locate_tenant_record(Order, order_id)
    async with session_scope(tenant_id) as tenant_session:
        row = await payments.refund_order(
            tenant_session,
            order_id=order_id,
            amount_toman=payload.amount_toman,
            method=payload.method,
            reason=payload.reason,
            idempotency_key=idempotency_key,
            created_by=staff.id,
            payment_attempt_id=payload.payment_attempt_id,
            external_reference=payload.external_reference,
        )
        await audit.record(
            tenant_session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=row.tenant_id,
            action="payment.refunded",
            payload={
                "refund_id": str(row.id),
                "order_id": str(row.order_id),
                "amount_toman": row.amount_toman,
                "method": row.method,
                "reason": row.reason,
            },
            ip=client_ip(request),
        )
        return {"id": str(row.id), "status": row.status, "amount_toman": row.amount_toman}


@router.get("/admin/commerce/invoices")
async def admin_invoices(
    staff: StaffDep,
    session: StaffSession,
    cursor: int = 0,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows: list[Invoice] = []
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            rows.extend(
                (
                    await tenant_session.execute(
                        select(Invoice).where(Invoice.tenant_id == tenant_id)
                    )
                ).scalars()
            )
    rows.sort(key=lambda row: row.issued_at, reverse=True)
    total = len(rows)
    return _page(
        [
            {
                "id": str(row.id),
                "order_id": str(row.order_id),
                "tenant_id": str(row.tenant_id),
                "number": row.number,
                "amount_toman": row.amount_toman,
                "profile": row.profile_snapshot,
                "issued_at": row.issued_at,
            }
            for row in rows[cursor : cursor + limit]
        ],
        total,
        cursor,
        limit,
    )


@router.get("/admin/commerce/refunds")
async def admin_refunds(
    staff: StaffDep,
    session: StaffSession,
    cursor: int = 0,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows: list[Refund] = []
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            rows.extend(
                (
                    await tenant_session.execute(
                        select(Refund).where(Refund.tenant_id == tenant_id)
                    )
                ).scalars()
            )
    rows.sort(key=lambda row: row.created_at, reverse=True)
    total = len(rows)
    return _page(
        [
            {
                "id": str(row.id),
                "order_id": str(row.order_id),
                "tenant_id": str(row.tenant_id),
                "amount_toman": row.amount_toman,
                "status": row.status,
                "method": row.method,
                "reason": row.reason,
                "gateway_reference": row.gateway_reference,
                "created_at": row.created_at,
            }
            for row in rows[cursor : cursor + limit]
        ],
        total,
        cursor,
        limit,
    )


@router.get("/admin/commerce/settings")
async def admin_commerce_settings(staff: StaffDep, session: StaffSession) -> dict[str, object]:
    return commerce_settings_public_view(await get_commerce_settings(session))


@router.patch("/admin/commerce/settings")
async def patch_admin_commerce_settings(
    payload: CommerceSettingsUpdate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> dict[str, object]:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    saved = await update_commerce_settings(session, changes)
    safe_changes = {
        key: ("configured" if key == "zarinpal_merchant_id" else value)
        for key, value in changes.items()
    }
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="commerce.settings_update",
        payload=safe_changes,
        ip=client_ip(request),
    )
    return commerce_settings_public_view(saved)


class GatewayUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    enabled: bool | None = None
    sandbox: bool | None = None
    credentials: dict[str, str] = Field(default_factory=dict)


def _gateway_view(state: gateway_settings.GatewayState) -> dict[str, Any]:
    cls = GATEWAYS.get(state.code)
    ready = cls is not None
    return {
        "code": state.code,
        "name": cls.label if cls else "بازارپی",
        "checkout_ready": ready,
        "description": gateway_settings.DESCRIPTIONS[state.code],
        "enabled": state.enabled,
        "sandbox": state.sandbox,
        "supports_sandbox": state.code in gateway_settings.SANDBOX_GATEWAYS,
        "configured": state.configured,
        "usable": state.usable,
        "min_toman": -(-cls.min_rial // 10) if cls else None,
        "max_toman": payments.gateway_max_amount_rial(state) // 10
        if cls and cls.max_rial
        else None,
        "supports_reverse": cls.supports_reverse if cls else False,
        "fields": [
            {
                "name": name,
                "label": label,
                "configured": bool(state.credentials.get(name)),
                "hint": (
                    state.credentials.get(name, "")
                    if name in {"amount_unit", "base_url", "category"}
                    else gateway_settings.hint(state.credentials.get(name, ""))
                    if name not in {"merchant_token", "client_secret"}
                    and not (state.code == gateway_settings.TOROBPAY and name == "password")
                    else ""
                ),
            }
            for name, label in gateway_settings.CREDENTIAL_FIELDS[state.code].items()
        ],
        "callback_url": (
            f"{get_settings().public_base_url.rstrip('/')}/v1/payments/{state.code}/callback"
            if ready
            else None
        ),
    }


@router.get("/admin/commerce/gateways")
async def admin_gateways(staff: StaffDep, session: StaffSession) -> list[dict[str, Any]]:
    states = await gateway_settings.load_with(session)
    return [_gateway_view(states[code]) for code in gateway_settings.ADMIN_GATEWAY_ORDER]


@router.patch("/admin/commerce/gateways/{code}")
async def update_admin_gateway(
    code: str, payload: GatewayUpdate, request: Request, staff: SuperAdminDep, session: StaffSession
) -> dict[str, Any]:
    state = await gateway_settings.save(
        session,
        code,
        enabled=payload.enabled,
        sandbox=payload.sandbox,
        credentials=payload.credentials,
    )
    await audit.record(
        session,
        actor_type="staff",
        actor_id=staff.id,
        action="gateway.settings_changed",
        payload={
            "gateway": code,
            "enabled": state.enabled,
            "sandbox": state.sandbox,
            "credential_fields_changed": sorted(
                k for k, v in payload.credentials.items() if v.strip()
            ),
        },
        ip=client_ip(request),
    )
    return _gateway_view(state)


@router.post("/admin/commerce/gateways/{code}/test")
async def test_admin_gateway(
    code: str, staff: SuperAdminDep, session: StaffSession
) -> dict[str, Any]:
    """Asks the bank for a payment token (no money moves) to prove credentials, IP and mode."""
    if code not in gateway_settings.ADMIN_GATEWAY_ORDER:
        raise ApiError("not_found", "payment gateway not found")
    state = (await gateway_settings.load_with(session))[code]
    if not state.configured:
        raise ApiError("invalid_request", "enter the gateway credentials first")
    if code == gateway_settings.BAZAARPAY:
        started_at = datetime.now(UTC)
        try:
            await BazaarPayClient(
                destination=state.credentials["destination"],
                merchant_token=state.credentials["merchant_token"],
            ).test_access()
        except GatewayError as exc:
            return {
                "ok": False,
                "code": exc.code,
                "message": "توکن پذیرنده و مجوز گزارش بازارپی را بررسی کنید.",
                "retryable": exc.retryable,
            }
        return {
            "ok": True,
            "mode": "live",
            "latency_ms": int((datetime.now(UTC) - started_at).total_seconds() * 1000),
        }
    if code == gateway_settings.TOROBPAY:
        started_at = datetime.now(UTC)
        try:
            await TorobPayGateway(state.credentials).test_access()
        except GatewayError as exc:
            return {
                "ok": False,
                "code": exc.code,
                "message": "شناسه، کلید، نام کاربری و رمز پذیرندهٔ ترب‌پی را بررسی کنید.",
                "retryable": exc.retryable,
            }
        return {
            "ok": True,
            "mode": "live",
            "latency_ms": int((datetime.now(UTC) - started_at).total_seconds() * 1000),
        }
    cls = GATEWAYS[code]
    gateway = build_gateway(code, state.credentials, sandbox=state.sandbox)
    context = PaymentContext(
        amount_rial=cls.min_rial,
        order_ref=payments.new_order_ref(),
        order_number="TEST",
        description="تست اتصال",
        callback_url=f"{get_settings().public_base_url.rstrip('/')}/v1/payments/{code}/callback",
        mobile="",
        email="",
    )
    started_at = datetime.now(UTC)
    try:
        await gateway.request(context)
    except GatewayError as exc:
        return {"ok": False, "code": exc.code, "message": exc.message, "retryable": exc.retryable}
    return {
        "ok": True,
        "mode": "sandbox" if state.sandbox else "live",
        "latency_ms": int((datetime.now(UTC) - started_at).total_seconds() * 1000),
    }


@router.get("/admin/commerce/installations")
async def admin_installations(
    staff: StaffDep,
    session: StaffSession,
    installation_status: str | None = Query(default=None, alias="status"),
    cursor: int = 0,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    tenant_names: dict[UUID, str] = {
        row[0]: row[1] for row in (await session.execute(select(Tenant.id, Tenant.name))).all()
    }
    rows: list[InstallationRequest] = []
    for tenant_id in await routable_tenant_ids():
        async with session_scope(tenant_id) as tenant_session:
            stmt = select(InstallationRequest).where(InstallationRequest.tenant_id == tenant_id)
            if installation_status:
                stmt = stmt.where(InstallationRequest.status == installation_status)
            rows.extend((await tenant_session.execute(stmt)).scalars())
    rows.sort(key=lambda row: row.created_at, reverse=True)
    total = len(rows)
    items = [
        {
            "id": str(row.id),
            "tenant_id": str(row.tenant_id),
            "tenant_name": tenant_names.get(row.tenant_id),
            "order_id": str(row.order_id) if row.order_id else None,
            "kind": row.kind,
            "status": row.status,
            "pbx_type": row.pbx_type,
            "pbx_version": row.pbx_version,
            "extension_count": row.extension_count,
            "connection_method": row.connection_method,
            "technical_contact": row.technical_contact,
            "preferred_time": row.preferred_time,
            "notes": row.notes,
            "internal_notes": row.internal_notes,
            "scheduled_at": row.scheduled_at,
            "created_at": row.created_at,
        }
        for row in rows[cursor : cursor + limit]
    ]
    return _page(items, total, cursor, limit)


@router.patch("/admin/commerce/installations/{installation_id}")
async def update_admin_installation(
    installation_id: UUID,
    payload: InstallationUpdate,
    request: Request,
    staff: StaffDep,
    session: StaffSession,
) -> dict[str, Any]:
    tenant_id = await _locate_tenant_record(InstallationRequest, installation_id)
    async with session_scope(tenant_id) as tenant_session:
        row = await tenant_session.get(InstallationRequest, installation_id, with_for_update=True)
        if row is None:
            raise ApiError("not_found", "installation request not found")
        changes = payload.model_dump(exclude_unset=True)
        next_status = changes.get("status")
        allowed_transitions = {
            "requested": {"paid", "reviewing", "canceled"},
            "paid": {"reviewing", "scheduled", "canceled"},
            "reviewing": {"scheduled", "in_progress", "canceled"},
            "scheduled": {"in_progress", "canceled"},
            "in_progress": {"completed", "canceled"},
            "completed": set(),
            "canceled": set(),
        }
        if (
            next_status is not None
            and next_status != row.status
            and next_status not in allowed_transitions[row.status]
        ):
            raise ApiError("invalid_request", "installation status transition is not allowed")
        for field, value in changes.items():
            setattr(row, field, value)
        row.updated_at = datetime.now(UTC)
        await audit.record(
            tenant_session,
            actor_type="staff",
            actor_id=staff.id,
            tenant_id=row.tenant_id,
            action="installation.update",
            payload={
                "installation_id": str(row.id),
                "changes": {
                    key: str(value) if isinstance(value, datetime) else value
                    for key, value in changes.items()
                },
            },
            ip=client_ip(request),
        )
        return {"id": str(row.id), "status": row.status, "scheduled_at": row.scheduled_at}
