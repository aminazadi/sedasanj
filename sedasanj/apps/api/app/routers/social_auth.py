"""Social sign-in for customer, quick demo, Jalase-Negar, and staff accounts."""

import asyncio
import hmac
import html
import logging
import re
import secrets
import smtplib
from typing import Annotated, Any
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from uuid import UUID

from fastapi import APIRouter, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import control_session_scope
from app.deps import (
    PublicSession,
    client_ip,
)
from app.errors import ApiError
from app.models import SocialAuthFlow, SocialAuthLink, StaffUser, Tenant, User
from app.routers import admin, jalase_negar_app, phone_auth
from app.security import hash_refresh_token, verify_totp
from app.services import (
    audit,
    auth_cookies,
    commerce,
    demo_settings,
    jalase_accounts,
    member_account_actions,
    platform,
    ratelimit,
    sms_notify,
)
from app.services import social_auth as flow_service
from app.services import social_providers as providers
from app.services.phone_identity import mobile_accounts
from app.services.signup import create_account

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["social-auth"])
Code = Annotated[str, Field(pattern=r"^[0-9]{6}$")]
SECURE_PAGE = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}


class Start(BaseModel):
    provider: providers.Provider
    surface: providers.Surface
    plan: str = Field(default="demo", min_length=1, max_length=32)
    return_to: str | None = Field(default=None, max_length=2048)


class Proof(BaseModel):
    flow_id: UUID
    proof: str = Field(min_length=43, max_length=64)


class BaleCode(Proof):
    code: Code


class EmailRequest(Proof):
    email: EmailStr


class Complete(Proof):
    mobile_grant: str | None = Field(default=None, max_length=128)
    user_id: UUID | None = None
    email: EmailStr | None = None
    email_code: Code | None = None
    organization: str | None = Field(default=None, min_length=2, max_length=120)
    manager: str | None = Field(default=None, min_length=2, max_length=80)
    totp: Code | None = None
    device_name: str | None = Field(default=None, min_length=1, max_length=80)
    device_platform: jalase_negar_app.Platform | None = None
    app_version: str | None = Field(default=None, max_length=40)


def _wrong_code() -> ApiError:
    return ApiError("social_auth_email", "کد ایمیل معتبر نیست. کد را بررسی کنید یا دوباره بگیرید.")


async def _limit(request: Request, name: str, count: int = 20) -> None:
    await ratelimit.enforce(f"social:{name}:{client_ip(request)}", count, 600)


def _origin(value: str) -> str:
    parsed = urlsplit(value.strip())
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        return ""
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def _return_to(request: Request, value: str | None) -> str | None:
    """Only send the browser back to the app's own origins after OAuth."""
    settings = get_settings()
    candidate = (value or request.headers.get("referer") or "").strip()
    if (
        not candidate
        or len(candidate) > 2048
        or "\\" in candidate
        or any(ord(char) < 32 or ord(char) == 127 for char in candidate)
    ):
        return None
    if not urlsplit(candidate).scheme:
        candidate = urljoin(settings.public_app_url.rstrip("/") + "/", candidate)
    allowed = {
        _origin(origin) for origin in [*settings.cors_origin_list, settings.public_app_url]
    } - {""}
    origin = _origin(candidate)
    return candidate if origin and origin in allowed else None


def _redirect_target(flow: SocialAuthFlow, status: str) -> str | None:
    target = flow.data.get("return_to")
    if not isinstance(target, str) or not target:
        return None
    parsed = urlsplit(target)
    query = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key not in {"social", "social_status"}
    ]
    query.extend((("social", flow.provider), ("social_status", status)))
    return urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment)
    )


def _totp(actor: User | StaffUser, code: str | None) -> None:
    if actor.totp_secret and not verify_totp(actor.totp_secret, code):
        raise ApiError("unauthorized", "کد ورود دومرحله‌ای حساب را بررسی کنید.")


@router.get("/social-auth/providers/{surface}")
async def available(surface: providers.Surface, session: PublicSession) -> dict[str, Any]:
    if surface == "jalase" and not await platform.jalase_standalone_enabled(session):
        return {"providers": []}
    names = []
    for name in providers.PROVIDERS:
        config = await providers.setting(session, name)
        if surface in config.get("surfaces", []) and providers.configured(config):
            names.append(name)
    return {"providers": names}


@router.post("/social-auth/start")
async def start(payload: Start, request: Request, session: PublicSession) -> dict[str, Any]:
    await _limit(request, "start")
    if payload.surface == "jalase":
        await jalase_negar_app._require_open(session)
    flow, proof, url, browser_code = await flow_service.start(
        session,
        payload.provider,
        payload.surface,
        payload.plan,
        return_to=_return_to(request, payload.return_to),
    )
    return {
        "flow_id": flow.id,
        "proof": proof,
        "url": url,
        "browser_code": browser_code,
        "bale_command": f"/login {flow.state}" if flow.provider == "bale" else None,
    }


def _browser_page(success: bool, redirect: str | None = None) -> HTMLResponse:
    if redirect:
        target = html.escape(redirect, quote=True)
        return HTMLResponse(
            '<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="refresh" content="1;url={target}">'
            "<title>در حال انتقال</title><style>"
            "body{font-family:system-ui,sans-serif;display:grid;place-items:center;"
            "min-height:100vh;margin:0;background:#f8fafc;color:#0f172a}"
            "main{text-align:center;max-width:32rem;padding:1.5rem}"
            ".spinner{width:2rem;height:2rem;margin:0 auto 1rem;border:3px solid #e2e8f0;"
            "border-top-color:#2563eb;border-radius:50%;animation:spin 1s linear infinite}"
            "@keyframes spin{to{transform:rotate(360deg)}}"
            "a{color:#2563eb}"
            '</style><body><main><div class="spinner"></div>'
            "<h1>در حال انتقال</h1><p>در حال انتقال به صفحه مورد نظر…</p>"
            f'<p><a href="{target}">اگر انتقال انجام نشد، اینجا بزنید</a></p>'
            "</main></body></html>",
            headers={
                **SECURE_PAGE,
                "Content-Security-Policy": (
                    "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"
                ),
            },
        )
    message = (
        "تأیید انجام شد. به پنجره یا برنامهٔ صدا‌سنج برگردید و «ادامه» را بزنید."
        if success
        else "تأیید انجام نشد. به فرم ورود برگردید و دوباره تلاش کنید."
    )
    return HTMLResponse(
        '<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>تأیید ورود</title><body><main><h1>تأیید ورود</h1>"
        f"<p>{message}</p></main></body></html>",
        headers={
            **SECURE_PAGE,
            "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
        },
    )


@router.get("/social-auth/launch/{state}", response_model=None)
async def browser_prompt(state: str) -> Response:
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", state):
        return _browser_page(False)
    return HTMLResponse(
        '<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>تأیید ورود</title><body><main><h1>تأیید ورود</h1>"
        "<p>کدی را وارد کنید که در فرم ورود صدا‌سنج یا جلسه‌نگار نمایش داده شده است.</p>"
        '<form method="post"><label>کد ورود <input name="browser_code" dir="ltr" '
        'autocomplete="off" inputmode="numeric" pattern="[0-9]{8}" required></label> '
        "<button>ادامه</button></form></main></body></html>",
        headers={
            **SECURE_PAGE,
            "Content-Security-Policy": (
                "default-src 'none'; frame-ancestors 'none'; form-action 'self' "
                "https://accounts.google.com https://github.com https://oauth.telegram.org "
                "https://cafebazaar.ir"
            ),
        },
    )


@router.post("/social-auth/launch/{state}", response_model=None)
async def launch(
    state: str,
    request: Request,
    session: PublicSession,
    browser_code: Annotated[str, Form(min_length=8, max_length=8)],
) -> Response:
    await _limit(request, "browser-launch", 40)
    flow = await session.scalar(
        select(SocialAuthFlow)
        .where(
            SocialAuthFlow.state == state,
            SocialAuthFlow.expires_at > flow_service.now(),
        )
        .with_for_update()
    )
    if not flow or flow.provider not in providers.OAUTH:
        return _browser_page(False)
    config = await flow_service.configuration(session, flow)
    cookie = f"ss_oauth_{flow.id.hex}"
    if flow.data.get("browser") or flow.data.get("failed"):
        return _browser_page(False)
    attempts = flow.data.get("launch_attempts", 0)
    if attempts >= 5:
        return _browser_page(False)
    if not hmac.compare_digest(
        flow.data.get("launch_hash", ""), flow_service.code_hash(flow, browser_code)
    ):
        flow.data = {**flow.data, "launch_attempts": attempts + 1}
        return _browser_page(False)
    browser_proof = secrets.token_urlsafe(32)
    flow.data = {**flow.data, "browser": hash_refresh_token(browser_proof), "launch_hash": ""}
    url = providers.authorization_url(
        flow.provider,
        config["client_id"],
        state=state,
        verifier=flow.data["verifier"],
        nonce=flow.data["nonce"],
    )
    response = RedirectResponse(url, status_code=303, headers=SECURE_PAGE)
    response.set_cookie(
        cookie,
        browser_proof,
        httponly=True,
        samesite="lax",
        max_age=1200,
        secure=get_settings().public_base_url.startswith("https://"),
        path="/v1/social-auth",
    )
    return response


@router.get("/social-auth/callback/{provider}", response_model=None)
async def callback(
    provider: providers.Provider,
    request: Request,
    session: PublicSession,
    state: str = "",
    code: str = "",
) -> Response:
    await _limit(request, "callback", 40)
    if provider not in providers.OAUTH or not state or len(state) > 64 or len(code) > 4096:
        logger.warning("social callback rejected provider=%s reason=invalid_request", provider)
        return _browser_page(False)
    flow = await session.scalar(
        select(SocialAuthFlow)
        .where(
            SocialAuthFlow.state == state,
            SocialAuthFlow.provider == provider,
            SocialAuthFlow.expires_at > flow_service.now(),
        )
        .with_for_update()
    )
    if not flow or flow.data.get("subject") or not flow.data.get("browser"):
        logger.warning("social callback rejected provider=%s reason=unknown_flow", provider)
        return _browser_page(False)
    cookie = f"ss_oauth_{flow.id.hex}"
    proof = request.cookies.get(cookie, "")
    if not hmac.compare_digest(flow.data["browser"], hash_refresh_token(proof)):
        logger.warning("social callback rejected provider=%s reason=browser_mismatch", provider)
        return _browser_page(False, _redirect_target(flow, "error"))
    try:
        config = await flow_service.configuration(session, flow)
        identity = (
            await providers.identify(
                provider,
                config,
                code=code,
                verifier=flow.data["verifier"],
                nonce=flow.data["nonce"],
            )
            if code
            else None
        )
    except ApiError as error:
        logger.warning("social callback failed provider=%s code=%s", provider, error.code)
        identity = None
    data = {
        key: value
        for key, value in flow.data.items()
        if key not in {"verifier", "nonce", "browser"}
    }
    if identity:
        flow.data = {
            **data,
            "subject": flow_service.subject(flow, config, identity.subject),
            "suggested_email": identity.email,
        }
    else:
        flow.data = {**data, "failed": True}
    response = _browser_page(
        identity is not None, _redirect_target(flow, "ok" if identity is not None else "error")
    )
    response.delete_cookie(cookie, path="/v1/social-auth")
    return response


@router.post("/social-auth/status")
async def status(payload: Proof, request: Request, session: PublicSession) -> dict[str, Any]:
    await _limit(request, "status", 300)
    flow = await flow_service.load(session, payload.flow_id, payload.proof, lock=False)
    if flow.data.get("failed"):
        raise providers.failure()
    link = await flow_service.link_for(session, flow) if flow.data.get("subject") else None
    actor: StaffUser | User | None = None
    if link and link.staff_id:
        actor = await session.get(StaffUser, link.staff_id)
    elif link and link.user_id:
        actor = await session.get(User, link.user_id)
    return {
        "verified": bool(flow.data.get("subject")),
        "linked": link is not None,
        "requires_totp": bool(actor and actor.totp_secret),
        "email": flow.data.get("suggested_email"),
    }


@router.post("/social-auth/bale/check")
async def request_bale_code(
    payload: Proof, request: Request, session: PublicSession
) -> dict[str, Any]:
    await _limit(request, "bale-check", 15)
    flow = await flow_service.load(session, payload.flow_id, payload.proof, lock=False)
    if flow.provider != "bale":
        raise flow_service.expired()
    if not flow.data.get("bale_hash") and not flow.data.get("subject"):
        await flow_service.poll_bale(session, await flow_service.configuration(session, flow))
        await session.flush()
        await session.refresh(flow)
    return {"sent": bool(flow.data.get("bale_hash") or flow.data.get("subject"))}


@router.post("/social-auth/bale")
async def verify_bale(payload: BaleCode, request: Request) -> dict[str, Any]:
    await _limit(request, "bale", 12)
    async with control_session_scope() as session:
        flow = await flow_service.load(session, payload.flow_id, payload.proof)
        if flow.provider != "bale":
            raise flow_service.expired()
        if flow.data.get("subject"):
            return {"verified": True}
        valid = flow_service.check_code(flow, "bale", payload.code)
        if valid:
            flow.data = {**flow.data, "subject": flow.data["bale_subject"], "bale_hash": ""}
    if not valid:
        raise ApiError(
            "invalid_request",
            "کد بله معتبر نیست. پیام بازو را بررسی کنید یا دوباره شروع کنید.",
        )
    return {"verified": True}


class MobileVerify(Proof):
    otp_id: UUID
    code: Code


@router.post("/social-auth/mobile/verify")
async def verify_mobile(
    payload: MobileVerify, request: Request, session: PublicSession
) -> dict[str, Any]:
    flow = await flow_service.load(session, payload.flow_id, payload.proof, lock=False)
    if flow.surface == "staff" or not flow.data.get("subject"):
        raise flow_service.expired()
    return await phone_auth.verify_otp_grant(
        phone_auth.PhoneVerify(otp_id=payload.otp_id, code=payload.code),
        request,
        product=flow_service.realm(flow.surface),
    )


@router.post("/social-auth/email", status_code=204)
async def send_email(payload: EmailRequest, request: Request, session: PublicSession) -> None:
    await _limit(request, "email", 8)
    flow = await flow_service.load(session, payload.flow_id, payload.proof)
    if not flow.data.get("subject") or flow.surface == "staff":
        raise flow_service.expired()
    email = str(payload.email).lower()
    await ratelimit.enforce(f"social:email-target:{hash_refresh_token(email)}", 4, 600)
    config = await providers.setting(session, "email")
    if not config.get("secret"):
        raise ApiError("social_auth_email", "ارسال ایمیل تنظیم نشده است. با پشتیبانی تماس بگیرید.")
    code = flow_service.issue_email_challenge(flow, email)
    try:
        await asyncio.to_thread(
            member_account_actions.send_message,
            providers.secret(config["secret"]),
            flow_service.email_message(config["sender"], email, code),
        )
    except (OSError, ValueError, smtplib.SMTPException):
        raise ApiError("social_auth_email", "ایمیل ارسال نشد. دوباره تلاش کنید.") from None


async def _new_account(
    session: AsyncSession, flow: SocialAuthFlow, payload: Complete, mobile: str, request: Request
) -> tuple[Tenant, User, bool]:
    scope = flow_service.realm(flow.surface)
    if (
        not payload.organization
        or not payload.manager
        or not payload.organization.strip()
        or not payload.manager.strip()
    ):
        raise ApiError("invalid_request", "نام سازمان و نام صاحب حساب را وارد کنید.")
    if scope == jalase_accounts.PRODUCT:
        await jalase_negar_app._require_open(session)
        plan_code = jalase_accounts.FREE_PLAN_CODE
    elif flow.surface == "quick_demo":
        if not (await demo_settings.load(session)).enabled:
            raise ApiError("forbidden", "ایجاد دموی سریع فعال نیست. با پشتیبانی تماس بگیرید.")
        plan_code = "demo"
    else:
        plan_code = flow.data["plan"]
    plan, _ = await commerce.plan_version_by_code(session, plan_code, product=scope)
    tenant, user = await create_account(
        session,
        mobile=mobile,
        email=str(payload.email).lower(),
        organization_name=payload.organization,
        manager_name=payload.manager,
        password=secrets.token_urlsafe(48),
        plan_code=plan_code,
        ip=client_ip(request),
        product=scope,
        signup_channel=jalase_accounts.CHANNEL if scope == jalase_accounts.PRODUCT else "web",
    )
    return tenant, user, scope != jalase_accounts.PRODUCT and not plan.is_trial


async def _complete_customer(
    session: AsyncSession,
    flow: SocialAuthFlow,
    link: SocialAuthLink | None,
    payload: Complete,
    request: Request,
    response: Response,
) -> dict[str, Any] | None:
    scope = flow_service.realm(flow.surface)
    created = requires_payment = False
    if link:
        user = await session.get(User, link.user_id, with_for_update=True)
        tenant = await session.get(Tenant, user.tenant_id) if user else None
    else:
        if not payload.mobile_grant:
            raise ApiError("invalid_request", "ابتدا شماره موبایل را تأیید کنید.")
        grant = await phone_auth.lock_verified_phone(
            session, payload.mobile_grant, error_code="social_auth_expired"
        )
        accounts = await mobile_accounts(session, grant.mobile, product=scope)
        if accounts:
            chosen = next(
                ((user, tenant) for user, tenant in accounts if user.id == payload.user_id), None
            )
            if chosen is None:
                raise ApiError("invalid_request", "حساب قبلی را انتخاب و اتصال را تأیید کنید.")
            user, tenant = chosen
        else:
            # A provider-verified email is already proven, so signup does not ask
            # for a second email code when the user keeps that address.
            suggested = flow.data.get("suggested_email")
            trusted = (
                payload.email is not None
                and bool(suggested)
                and str(payload.email).lower() == str(suggested).lower()
            )
            if not trusted:
                if payload.email is None or str(payload.email).lower() != flow.data.get(
                    "email_target"
                ):
                    raise _wrong_code()
                if not payload.email_code or not flow_service.check_code(
                    flow, "email", payload.email_code
                ):
                    return None
            tenant, user, requires_payment = await _new_account(
                session, flow, payload, grant.mobile, request
            )
            created = True
        grant.consumed_at = flow_service.now()
    if not user or not tenant or tenant.product != scope or tenant.status != "active":
        raise ApiError("tenant_suspended", "حساب فعال نیست. با پشتیبانی تماس بگیرید.")
    _totp(user, payload.totp)
    if not link:
        await flow_service.connect(session, flow, user.id)
    await audit.record(
        session,
        actor_type="user",
        actor_id=user.id,
        tenant_id=tenant.id,
        action="social.signup" if created else "social.login",
        payload={"provider": flow.provider},
        ip=client_ip(request),
    )
    if scope == jalase_accounts.PRODUCT:
        if not payload.device_name or not payload.device_platform:
            raise ApiError("invalid_request", "ورود را از داخل اپ جلسه‌نگار تکرار کنید.")
        token, prefix, _ = await jalase_accounts.issue_device_key(
            session,
            user=user,
            device_name=payload.device_name,
            platform=payload.device_platform,
            app_version=payload.app_version,
            ip=client_ip(request),
        )
        return {
            "token": token,
            "token_prefix": prefix,
            "created": created,
            "tenant_id": str(tenant.id),
            "user_id": str(user.id),
            "user": {
                "display_name": user.display_name,
                "mobile": jalase_accounts.mask_mobile(user.mobile_number or ""),
            },
        }
    pair = auth_cookies.deliver_pair(
        request,
        response,
        await phone_auth.issue_tokens(session, user),
        name=auth_cookies.CUSTOMER_COOKIE,
        path=auth_cookies.CUSTOMER_PATH,
    )
    return {**pair.model_dump(), "requires_payment": requires_payment, "plan": flow.data["plan"]}


@router.post("/social-auth/complete")
async def complete(payload: Complete, request: Request, response: Response) -> dict[str, Any]:
    await _limit(request, "complete", 20)
    response.headers["Cache-Control"] = "no-store"
    result: dict[str, Any] | None
    async with control_session_scope() as session:
        flow = await flow_service.load(session, payload.flow_id, payload.proof)
        if not flow.data.get("subject"):
            raise ApiError("invalid_request", "ابتدا ورود را در سرویس انتخاب‌شده تأیید کنید.")
        if flow.surface == "jalase":
            await jalase_negar_app._require_open(session)
        link = await flow_service.link_for(session, flow)
        if flow.surface == "staff":
            staff = (
                await session.get(StaffUser, link.staff_id, with_for_update=True) if link else None
            )
            if not staff or staff.disabled_at is not None:
                raise ApiError(
                    "unauthorized", "ابتدا با روش فعلی وارد ادمین شوید و حساب را متصل کنید."
                )
            _totp(staff, payload.totp)
            result = (
                await admin.issue_staff_session(session, staff, request, response)
            ).model_dump()
        else:
            result = await _complete_customer(session, flow, link, payload, request, response)
        welcome = None
        if result is not None:
            if flow.surface == "jalase" and result.get("created") and payload.mobile_grant:
                tenant_id = UUID(result["tenant_id"])
                user = await session.get(User, UUID(result["user_id"]))
                if user and user.mobile_number:
                    welcome = (user.mobile_number, user.display_name or "", tenant_id)
            await session.delete(flow)
    if welcome:
        await sms_notify.enqueue(
            "jalase_welcome",
            welcome[0],
            {"NAME": welcome[1]},
            f"jalase-welcome:{welcome[2]}",
            tenant_id=welcome[2],
        )
    if result is None:
        raise _wrong_code()
    return result
