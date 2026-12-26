import re
from datetime import UTC, datetime, timedelta
from html import unescape
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import delete, select, update
from test_quick_demo import demo_env, login, mobile_number  # noqa: F401

from app.config import get_settings
from app.db import control_session_scope
from app.logging import _redact_log_secrets
from app.models import (
    PhoneOtp,
    PlatformSetting,
    SocialAuthLink,
    StaffUser,
    Tenant,
    User,
)
from app.routers.social_auth import router as social_auth_router
from app.security import decode_access_token, generate_totp_secret, totp_code
from app.services import member_account_actions, social_auth, social_providers


def test_authorization_requests_minimum_scopes_and_s256():
    for provider, scope in (
        ("google", "openid email"),
        ("github", "user:email"),
        ("telegram", "openid"),
    ):
        query = parse_qs(
            urlsplit(
                social_providers.authorization_url(
                    provider,
                    "client",
                    state="example-state",
                    verifier="a" * 48,
                    nonce="nonce",
                )
            ).query
        )
        assert query["scope"] == [scope]
        assert query["code_challenge_method"] == ["S256"]
        assert len(query["code_challenge"][0]) == 43
        assert query["state"] == ["example-state"]
        assert query["redirect_uri"][0].endswith(f"/v1/social-auth/callback/{provider}")


def test_oauth_credentials_are_removed_from_logs():
    value = _redact_log_secrets(
        "GET /v1/social-auth/callback/google?code=secret-code&state=secret-state "
        "POST https://tapi.bale.ai/bot987:secret-bot/getUpdates "
        "GET /v1/social-auth/launch/secret-launch"
    )
    assert all(f"secret-{item}" not in value for item in ("code", "state", "bot", "launch"))


def _pages_client():
    app = FastAPI()
    app.include_router(social_auth_router)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def test_sign_in_pages_use_the_brand_logo_and_panel_font(monkeypatch):
    monkeypatch.setattr(get_settings(), "queue_backend", "memory")
    async with _pages_client() as client:
        prompt = await client.get("/v1/social-auth/callback/google")
        failed = await client.get("/v1/social-auth/callback/github")
    assert prompt.status_code == 200 and failed.status_code == 200
    for response in (prompt, failed):
        assert "/v1/social-auth/assets/logo.svg" in response.text
        assert "/v1/social-auth/assets/logo-dark.svg" in response.text
        assert "(prefers-color-scheme: dark)" in response.text
        assert "yekanbakh-regular.woff2" in response.text
        assert "yekanbakh-semibold.woff2" in response.text
        assert "font-src 'self'" in response.headers["content-security-policy"]
        assert response.text.index('class="brand"') < response.text.index('class="card"')
    assert "تأیید انجام نشد" in failed.text


async def test_sign_in_page_assets_are_served_with_cache_headers():
    async with _pages_client() as client:
        logo = await client.get("/v1/social-auth/assets/logo.svg")
        dark_logo = await client.get("/v1/social-auth/assets/logo-dark.svg")
        regular = await client.get("/v1/social-auth/assets/yekanbakh-regular.woff2")
        semibold = await client.get("/v1/social-auth/assets/yekanbakh-semibold.woff2")
    for mark in (logo, dark_logo):
        assert mark.status_code == 200
        assert mark.headers["content-type"].startswith("image/svg+xml")
        assert mark.headers["cache-control"] == "public, max-age=86400"
    for font in (regular, semibold):
        assert font.status_code == 200
        assert font.headers["content-type"] == "font/woff2"
        assert font.headers["cache-control"] == "public, max-age=86400"


@pytest.fixture
async def social(demo_env, monkeypatch):  # noqa: F811
    async with control_session_scope() as session:
        await session.execute(delete(PlatformSetting).where(PlatformSetting.key.like("social.%")))
        await social_providers.save_setting(
            session,
            "google",
            {
                "client_id": "test-client",
                "secret": social_providers.protected("test-secret"),
                "revision": uuid4().hex,
                "surfaces": ["customer", "quick_demo", "jalase", "staff"],
            },
        )
        enabled = await session.get(PlatformSetting, "jalase_standalone_enabled")
        if enabled:
            enabled.value = "true"
        else:
            session.add(PlatformSetting(key="jalase_standalone_enabled", value="true"))

    emails = {}

    def send_message(server, message):
        emails[str(message["To"])] = message.get_content().split()[3]

    async with control_session_scope() as session:
        await social_providers.save_setting(
            session,
            "email",
            {
                "secret": social_providers.protected("smtps://mail.example.test"),
                "sender": "auth@example.com",
            },
        )

    monkeypatch.setattr(member_account_actions, "send_message", send_message)
    demo_env.emails = emails
    identified = {}

    async def identify(provider, config, *, code, verifier, nonce):
        return identified[code]

    monkeypatch.setattr(social_providers, "identify", identify)
    demo_env.identified = identified
    return demo_env


async def authorize(env, surface, identity, *, plan="demo", reject_wrong_browser=False):
    code = uuid4().hex
    env.identified[code] = identity
    response = await env.client.post(
        "/v1/social-auth/start",
        json={
            "provider": "google",
            "surface": surface,
            "plan": plan,
            "automatic": True,
        },
    )
    assert response.status_code == 200, response.text
    flow = response.json()
    launch = urlsplit(flow["url"]).path
    assert "browser_code" not in flow
    assert len(flow["launch_token"]) == 43
    assert flow["launch_token"] not in flow["url"]
    assert flow["proof"] not in flow["url"]
    if reject_wrong_browser:
        untrusted = await env.client.get(launch)
        assert untrusted.status_code == 200 and "<form" not in untrusted.text
        blocked = await env.client.post(
            launch,
            data={"launch_token": flow["launch_token"]},
            headers={"Origin": "https://external.invalid"},
        )
        assert "انجام نشد" in blocked.text
        bad = await env.client.post(
            launch,
            data={"launch_token": "x" * 43},
            headers={"Origin": get_settings().public_app_url},
        )
        assert bad.status_code == 200 and "انجام نشد" in bad.text
    form = {"launch_token": flow["launch_token"]}
    origin = "http://127.0.0.1:54321" if surface == "jalase" else get_settings().public_app_url
    response = await env.client.post(launch, data=form, headers={"Origin": origin})
    assert "httponly" in response.headers.get("set-cookie", "").lower()
    replay = await env.client.post(launch, data=form, headers={"Origin": origin})
    assert "انجام نشد" in replay.text and "set-cookie" not in replay.headers
    assert response.status_code == 303, response.text
    state = parse_qs(urlsplit(response.headers["location"]).query)["state"][0]
    params = {"state": state, "code": code}
    if reject_wrong_browser:
        cookies = env.client.cookies
        env.client.cookies = {}
        bad = await env.client.get("/v1/social-auth/callback/google", params=params)
        assert "انجام نشد" in bad.text
        env.client.cookies = cookies
    response = await env.client.get("/v1/social-auth/callback/google", params=params)
    assert "تأیید انجام شد" in response.text
    return {"flow_id": flow["flow_id"], "proof": flow["proof"]}


async def test_automatic_launch_rejects_missing_origin_and_legacy_form(social):
    started = await social.client.post(
        "/v1/social-auth/start",
        json={"provider": "google", "surface": "customer", "automatic": True},
    )
    flow = started.json()
    path = urlsplit(flow["url"]).path
    for form, origin in (
        ({"launch_token": flow["launch_token"]}, ""),
        ({"launch_token": flow["launch_token"]}, "null"),
        ({"launch_token": flow["launch_token"]}, "http://127.0.0.1:8080"),
        ({"browser_code": "12345678"}, get_settings().public_app_url),
    ):
        result = await social.client.post(path, data=form, headers={"Origin": origin})
        assert "انجام نشد" in result.text and "set-cookie" not in result.headers


async def test_admin_relay_rejects_cross_site_submission(social):
    body = {"state": "s" * 43, "launch_token": "t" * 43}
    for site in ("cross-site", "same-origin"):
        result = await social.client.post(
            "/v1/social-auth/relay", data=body, headers={"Sec-Fetch-Site": site}
        )
        assert ("document.forms[0].submit()" in result.text) == (site == "same-origin")
        assert "no-store" in result.headers["cache-control"]


async def oauth_callback(env, identity, *, return_to=None, browser=True):
    code = uuid4().hex
    env.identified[code] = identity
    body = {"provider": "google", "surface": "customer"}
    if return_to is not None:
        body["return_to"] = return_to
    started = await env.client.post("/v1/social-auth/start", json=body)
    assert started.status_code == 200, started.text
    flow = started.json()
    launch = urlsplit(flow["url"]).path
    response = await env.client.post(launch, data={"browser_code": flow["browser_code"]})
    assert response.status_code == 303, response.text
    state = parse_qs(urlsplit(response.headers["location"]).query)["state"][0]
    if not browser:
        env.client.cookies = {}
    return await env.client.get(
        "/v1/social-auth/callback/google", params={"state": state, "code": code}
    )


def redirect_url(response) -> str:
    match = re.search(r'http-equiv="refresh" content="1;url=([^"]+)"', response.text)
    assert match, response.text
    return unescape(match.group(1))


async def test_callback_redirects_to_the_app_with_the_social_result(social):
    app = get_settings().public_app_url.rstrip("/")
    response = await oauth_callback(
        social,
        social_providers.Identity(uuid4().hex, "user@example.com"),
        return_to=f"{app}/login?next=/dashboard&social=google&social_status=error",
    )
    assert "در حال انتقال به صفحه مورد نظر" in response.text
    target = urlsplit(redirect_url(response))
    assert f"{target.scheme}://{target.netloc}{target.path}" == f"{app}/login"
    query = parse_qs(target.query)
    assert query["next"] == ["/dashboard"]
    assert query["social"] == ["google"]
    assert query["social_status"] == ["ok"]


async def test_relative_return_to_uses_the_public_app_origin(social):
    app = get_settings().public_app_url.rstrip("/")
    response = await oauth_callback(
        social, social_providers.Identity(uuid4().hex), return_to="/settings?tab=security"
    )
    target = urlsplit(redirect_url(response))
    assert f"{target.scheme}://{target.netloc}{target.path}" == f"{app}/settings"
    assert parse_qs(target.query)["tab"] == ["security"]


@pytest.mark.parametrize(
    "return_to",
    [
        "https://evil.example/login",
        "javascript:alert(1)",
        "//evil.example/login",
        "http://localhost:5173@evil.example/login",
    ],
)
async def test_foreign_return_to_is_ignored(social, return_to):
    response = await oauth_callback(
        social, social_providers.Identity(uuid4().hex), return_to=return_to
    )
    assert "تأیید انجام شد" in response.text
    assert "evil.example" not in response.text


async def test_failed_callback_returns_to_the_app_with_an_error(social):
    response = await oauth_callback(
        social,
        social_providers.Identity(uuid4().hex),
        return_to=f"{get_settings().public_app_url.rstrip('/')}/login",
        browser=False,
    )
    query = parse_qs(urlsplit(redirect_url(response)).query)
    assert query["social"] == ["google"]
    assert query["social_status"] == ["error"]


async def test_failed_callback_without_return_to_offers_a_way_back(social):
    response = await oauth_callback(social, social_providers.Identity(uuid4().hex), browser=False)
    assert "تأیید انجام نشد" in response.text
    assert f'href="{get_settings().public_app_url.rstrip("/")}/login"' in response.text


async def mobile_proof(env, flow, phone):
    response = await env.client.post("/v1/auth/phone/request", json={"mobile": phone})
    assert response.status_code == 201, response.text
    response = await env.client.post(
        "/v1/social-auth/mobile/verify",
        json={
            **flow,
            "otp_id": response.json()["otp_id"],
            "code": env.sent[phone],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


async def registration(env, flow, phone, email):
    grant = await mobile_proof(env, flow, phone)
    assert grant["accounts"] == []
    response = await env.client.post("/v1/social-auth/email", json={**flow, "email": email})
    assert response.status_code == 204, response.text
    return {
        **flow,
        "mobile_grant": grant["verified_token"],
        "email": email,
        "email_code": env.emails[email],
        "organization": "سازمان آزمایشی",
        "manager": "مسئول آزمایش",
    }


async def test_quick_demo_and_jalase_social_signup_share_email_without_sharing_accounts(
    social, wav_factory
):
    email = f"signup-{uuid4().hex}@example.com"
    identity = social_providers.Identity(uuid4().hex, email)
    phone = mobile_number()
    demo = await authorize(social, "quick_demo", identity, reject_wrong_browser=True)
    data = await registration(social, demo, phone, email)
    # The provider already verified this email, so a code is not required.
    wrong = "654321" if data["email_code"] != "654321" else "123456"
    demo_session = await social.client.post(
        "/v1/social-auth/complete", json={**data, "email_code": wrong}
    )
    assert demo_session.status_code == 200, demo_session.text
    access = demo_session.json()["access_token"]
    claims = decode_access_token(access)
    result = await social.client.post(
        "/v1/quick-demo/sessions", headers={"Authorization": f"Bearer {access}"}
    )
    assert result.status_code == 201, result.text
    recording = await social.client.post(
        "/v1/quick-demo/recording/upload",
        data={"token": result.json()["token"]},
        files={"file": ("sample.wav", wav_factory(), "audio/wav")},
    )
    assert recording.status_code == 200, recording.text
    assert len(social.queue.jobs) == 1
    replay = await social.client.post("/v1/social-auth/complete", json=data)
    assert replay.status_code == 400
    assert replay.json()["error"]["code"] == "social_auth_expired"

    jalase_flow = await authorize(social, "jalase", identity)
    jalase_data = await registration(social, jalase_flow, mobile_number(), email)
    device = {"device_name": "test-device", "device_platform": "android", "app_version": "test"}
    result = await social.client.post("/v1/social-auth/complete", json={**jalase_data, **device})
    assert result.status_code == 200, result.text
    assert result.json()["created"]
    assert result.json()["tenant_id"] != claims["tenant_id"]
    me = await social.client.get(
        "/v1/jalase-negar/me", headers={"Authorization": "Bearer " + result.json()["token"]}
    )
    assert me.status_code == 200, me.text
    async with control_session_scope() as session:
        products = (
            await session.scalars(select(Tenant.product).join(User).where(User.email == email))
        ).all()
        assert set(products) == {"sedasanj", "jalase_negar"}


async def test_existing_phone_account_links_explicitly_and_resists_cross_product_use(social):
    account = await login(social)
    async with control_session_scope() as session:
        await session.execute(
            update(PhoneOtp)
            .where(PhoneOtp.mobile == account.mobile)
            .values(created_at=datetime.now(UTC) - timedelta(minutes=5))
        )
    identity = social_providers.Identity(uuid4().hex, "suggested@example.com")
    flow = await authorize(social, "customer", identity)
    result = await social.client.post("/v1/social-auth/status", json=flow)
    assert result.json()["linked"] is False
    grant = await mobile_proof(social, flow, account.mobile)
    assert len(grant["accounts"]) == 1
    user_id = grant["accounts"][0]["user_id"]
    missing_confirmation = await social.client.post(
        "/v1/social-auth/complete",
        json={
            **flow,
            "mobile_grant": grant["verified_token"],
        },
    )
    assert missing_confirmation.status_code == 422
    linked = await social.client.post(
        "/v1/social-auth/complete",
        json={
            **flow,
            "mobile_grant": grant["verified_token"],
            "user_id": user_id,
        },
    )
    assert linked.status_code == 200, linked.text
    profile = await social.client.get("/v1/auth/social-links", headers=account.headers)
    assert profile.json()["providers"] == ["google"]
    foreign = await authorize(social, "jalase", identity)
    result = await social.client.post("/v1/social-auth/status", json=foreign)
    assert result.json()["linked"] is False


async def test_staff_requires_prelinked_account_and_totp(social):
    claims = decode_access_token(social.staff_headers["Authorization"].split()[1])
    staff_id = UUID(claims["sub"])
    totp = generate_totp_secret()
    current_code = totp_code(totp, int(datetime.now(UTC).timestamp()) // 30)
    identity = social_providers.Identity(uuid4().hex, "staff@example.com")
    async with control_session_scope() as session:
        staff = await session.get(StaffUser, staff_id)
        staff.totp_secret = totp
    flow = await authorize(social, "staff", identity)
    missing = await social.client.post("/v1/social-auth/complete", json=flow)
    assert missing.status_code == 401
    attached = await social.client.post(
        "/v1/admin/auth/social-links",
        headers=social.staff_headers,
        json={**flow, "password": "test-only-password", "totp": current_code},
    )
    assert attached.status_code == 204, attached.text
    flow = await authorize(social, "staff", identity)
    assert (await social.client.post("/v1/social-auth/complete", json=flow)).status_code == 401
    signed_in = await social.client.post(
        "/v1/social-auth/complete",
        json={**flow, "totp": current_code},
    )
    assert signed_in.status_code == 200, signed_in.text
    assert decode_access_token(signed_in.json()["access_token"])["actor"] == "staff"
    async with control_session_scope() as session:
        link = await session.scalar(
            select(SocialAuthLink).where(SocialAuthLink.staff_id == staff_id)
        )
        assert link.user_id is None


async def test_bale_sends_a_private_code_before_verifying_the_subject(social, monkeypatch):
    async with control_session_scope() as session:
        await social_providers.save_setting(
            session,
            "bale",
            {
                "client_id": "test_bot",
                "secret": social_providers.protected("123456:test_bot"),
                "revision": uuid4().hex,
                "surfaces": ["customer"],
            },
        )
    started = await social.client.post(
        "/v1/social-auth/start",
        json={
            "provider": "bale",
            "surface": "customer",
        },
    )
    assert started.status_code == 200, started.text
    data = started.json()
    proof = {"flow_id": data["flow_id"], "proof": data["proof"]}
    deliveries = []

    class BaleClient:
        def __init__(self, **options):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            pass

        async def post(self, url, json):
            request = httpx.Request("POST", url)
            if url.endswith("/getUpdates"):
                assert json["offset"] == 0
                return httpx.Response(
                    200,
                    request=request,
                    json={
                        "ok": True,
                        "result": [
                            {
                                "update_id": 1,
                                "message": {
                                    "chat": {"type": "private", "id": 456},
                                    "from": {"id": 123},
                                    "text": data["bale_command"],
                                },
                            }
                        ],
                    },
                )
            assert url.endswith("/sendMessage")
            assert json["chat_id"] == 456
            deliveries.append(json["text"].splitlines()[0].split()[-1])
            return httpx.Response(200, request=request, json={"ok": True})

    monkeypatch.setattr(social_auth.httpx, "AsyncClient", BaleClient)
    checked = await social.client.post("/v1/social-auth/bale/check", json=proof)
    assert checked.status_code == 200, checked.text
    assert checked.json()["sent"] is True
    assert len(deliveries) == 1
    status = await social.client.post("/v1/social-auth/status", json=proof)
    assert status.json()["verified"] is False
    verified = await social.client.post(
        "/v1/social-auth/bale",
        json={
            **proof,
            "code": deliveries[0],
        },
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["verified"] is True


@pytest.mark.parametrize("provider", ["google", "telegram"])
async def test_oidc_adapter_validates_signed_tokens_and_scopes_basic_credentials(
    provider, monkeypatch
):
    import json

    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa

    from app.errors import ApiError

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    provider_config = social_providers.OAUTH[provider]
    now = datetime.now(UTC)
    claims = {
        "sub": "provider-id",
        "iss": provider_config.issuer,
        "aud": "client",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "email": "suggested@example.com",
        "email_verified": True,
    }
    if provider == "google":
        claims["nonce"] = "bound-nonce"

    def handler(request):
        if request.url.path == urlsplit(provider_config.token).path:
            assert (request.headers.get("Authorization", "").startswith("Basic ")) == (
                provider == "telegram"
            )
            data = parse_qs(request.content.decode())
            assert data["code_verifier"] == ["verifier"]
            return httpx.Response(
                200,
                json={
                    "id_token": jwt.encode(
                        claims, key, algorithm="RS256", headers={"kid": "test-key"}
                    )
                },
            )
        assert request.url.path == urlsplit(provider_config.jwks).path
        assert request.headers.get("Authorization") is None
        return httpx.Response(200, json={"keys": [{**public, "kid": "test-key"}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(social_providers, "secret", lambda value: value)
    monkeypatch.setattr(
        social_providers.httpx,
        "AsyncClient",
        lambda **options: real_client(transport=httpx.MockTransport(handler), **options),
    )
    settings = {"client_id": "client", "secret": "client-secret"}
    values = {"code": "authorization-code", "verifier": "verifier", "nonce": "bound-nonce"}
    identity = await social_providers.identify(provider, settings, **values)
    assert identity.subject == "provider-id"
    claims["aud"] = "another-client"
    with pytest.raises(ApiError, match="ورود با این سرویس انجام نشد"):
        await social_providers.identify(provider, settings, **values)


async def test_github_adapter_uses_private_verified_primary_email(monkeypatch):
    def handler(request):
        if request.url.host == "github.com":
            return httpx.Response(200, json={"access_token": "fixture-token"})
        assert request.headers["Authorization"] == "Bearer fixture-token"
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 123, "login": "mutable-name"})
        assert request.url.path == "/user/emails"
        return httpx.Response(
            200,
            json=[
                {"email": "other@example.com", "primary": False, "verified": True},
                {"email": "private@example.com", "primary": True, "verified": True},
            ],
        )

    real_client = httpx.AsyncClient
    monkeypatch.setattr(social_providers, "secret", lambda value: value)
    monkeypatch.setattr(
        social_providers.httpx,
        "AsyncClient",
        lambda **options: real_client(transport=httpx.MockTransport(handler), **options),
    )
    identity = await social_providers.identify(
        "github",
        {"client_id": "client", "secret": "fixture-secret"},
        code="code",
        verifier="verifier",
        nonce="unused",
    )
    assert identity == social_providers.Identity("123", "private@example.com")


def test_bazaar_authorization_uses_redirect_url_without_pkce_or_scope():
    query = parse_qs(
        urlsplit(
            social_providers.authorization_url(
                "bazaar",
                "client",
                state="example-state",
                verifier="a" * 48,
                nonce="nonce",
            )
        ).query
    )
    assert query["client_id"] == ["client"]
    assert query["redirect_url"][0].endswith("/v1/social-auth/callback/bazaar")
    assert query["state"] == ["example-state"]
    for omitted in ("redirect_uri", "scope", "response_type", "code_challenge", "nonce"):
        assert omitted not in query


def test_social_state_is_alphanumeric_for_every_provider():
    state = social_auth.state_token()
    assert len(state) == 43
    assert state.isalnum()
    assert state.isascii()


async def test_bazaar_adapter_exchanges_code_and_reads_account_id(monkeypatch):
    token_request = {}

    def handler(request):
        if request.url.path == "/api/v0/tokens":
            token_request.update(parse_qs(request.content.decode()))
            return httpx.Response(
                200,
                json={
                    "access_token": "fixture-token",
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "refresh_token": "fixture-refresh",
                },
            )
        assert request.url.path == "/api/v0/userinfo"
        assert request.headers["Authorization"] == "Bearer fixture-token"
        return httpx.Response(200, json={"account_id": 12345})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(social_providers, "secret", lambda value: value)
    monkeypatch.setattr(
        social_providers.httpx,
        "AsyncClient",
        lambda **options: real_client(transport=httpx.MockTransport(handler), **options),
    )
    identity = await social_providers.identify(
        "bazaar",
        {"client_id": "client", "secret": "fixture-secret"},
        code="authorization%2Bcode",
        verifier="unused",
        nonce="unused",
    )
    assert identity == social_providers.Identity("12345")
    assert token_request["grant_type"] == ["authorization_code"]
    assert token_request["code"] == ["authorization+code"]
    assert token_request["client_id"] == ["client"]
    assert token_request["client_secret"] == ["fixture-secret"]
    assert "redirect_uri" not in token_request
    assert "code_verifier" not in token_request


async def test_google_identify_uses_tokeninfo_when_the_certificate_host_is_blocked(monkeypatch):
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa

    from app.errors import ApiError

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(UTC)
    claims = {
        "sub": "provider-id",
        "iss": "https://accounts.google.com",
        "aud": "client",
        "azp": "client",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "nonce": "bound-nonce",
        "email": "suggested@example.com",
        "email_verified": True,
    }
    token = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "blocked-key"})

    def handler(request):
        if request.url.host == "oauth2.googleapis.com" and request.url.path == "/token":
            return httpx.Response(200, request=request, json={"id_token": token})
        if request.url.host == "www.googleapis.com":
            return httpx.Response(403, request=request)
        assert request.url.host == "oauth2.googleapis.com"
        assert request.url.path == "/tokeninfo"
        assert request.url.params["id_token"] == token
        return httpx.Response(
            200,
            request=request,
            json={
                "sub": "provider-id",
                "iss": "https://accounts.google.com",
                "aud": "client",
                "azp": "client",
                "iat": str(claims["iat"]),
                "exp": str(claims["exp"]),
                "email": "suggested@example.com",
                "email_verified": "true",
            },
        )

    real_client = httpx.AsyncClient
    monkeypatch.setattr(social_providers, "secret", lambda value: value)
    monkeypatch.setattr(
        social_providers.httpx,
        "AsyncClient",
        lambda **options: real_client(transport=httpx.MockTransport(handler), **options),
    )
    settings = {"client_id": "client", "secret": "client-secret"}
    identity = await social_providers.identify(
        "google", settings, code="authorization-code", verifier="verifier", nonce="bound-nonce"
    )
    assert identity == social_providers.Identity("provider-id", "suggested@example.com")
    with pytest.raises(ApiError, match="ورود با این سرویس انجام نشد"):
        await social_providers.identify(
            "google", settings, code="authorization-code", verifier="verifier", nonce="other"
        )


async def test_provider_without_a_secret_is_hidden_and_cannot_start(social):
    async with control_session_scope() as session:
        await social_providers.save_setting(
            session,
            "telegram",
            {"client_id": "bot", "surfaces": ["customer"], "revision": "rev"},
        )
    listed = await social.client.get("/v1/social-auth/providers/customer")
    assert "telegram" not in listed.json()["providers"]
    started = await social.client.post(
        "/v1/social-auth/start", json={"provider": "telegram", "surface": "customer"}
    )
    assert started.status_code == 503
    assert started.json()["error"]["code"] == "social_auth_unavailable"


async def test_signup_accepts_the_provider_verified_email_without_an_email_code(social):
    email = f"trusted-{uuid4().hex}@example.com"
    flow = await authorize(social, "quick_demo", social_providers.Identity(uuid4().hex, email))
    grant = await mobile_proof(social, flow, mobile_number())
    payload = {
        **flow,
        "mobile_grant": grant["verified_token"],
        "organization": "سازمان آزمایشی",
        "manager": "مسئول آزمایش",
    }
    wrong = await social.client.post(
        "/v1/social-auth/complete", json={**payload, "email": "other@example.com"}
    )
    assert wrong.status_code == 422
    result = await social.client.post("/v1/social-auth/complete", json={**payload, "email": email})
    assert result.status_code == 200, result.text
