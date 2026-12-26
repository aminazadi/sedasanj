import secrets
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import SecretStr

from app import voice_sync
from app.deps import Principal
from app.routers import voice
from app.services import voice_accounts


def test_gateway_requires_registered_trunk_and_matching_routes():
    trunk = f"t{uuid4().hex}"
    browser = f"b{uuid4().hex}"
    binding = f"101:{browser}"
    targets = {trunk: {"account:ready": binding}}
    endpoints = f" Endpoint:  {trunk}  Not in use\n Endpoint:  {browser}/101  Unavailable"
    contact = f"  Contact:  {trunk}/sip:{trunk[:8]} 40dcab1b33 "
    routes = f"""[ Context 'from-{trunk}' created by 'pbx_config' ]
  '101' =>          1. Set(VOICE_CONTACTS=${{PJSIP_DIAL_CONTACTS({browser})}})
                    2. GotoIf($[${{LEN(${{VOICE_CONTACTS}})}} = 0]?offline)
                    3. Dial(${{VOICE_CONTACTS}},45,i)
[ Context 'from-{browser}' created by 'pbx_config' ]
  '_[0-9+*#]!' =>   1. Set(CALLERID(num)=101)
                    2. Goto(out-{trunk},${{EXTEN}},1)
[ Context 'out-{trunk}' created by 'pbx_config' ]
  '_[0-9+*#]!' =>   1. GotoIf(1?:deny)
                    2. Dial(PJSIP/${{EXTEN}}@{trunk},60,i)
"""
    for status in ("Unavail  nan", "Unknown  nan", "", "Avail"):
        state = voice_sync.gateway_state(targets, contact + status, endpoints, routes)
        assert state[f"voice:trunk:{trunk}"] == "1"
        assert state["account:ready"] == "trunk_unregistered"
    for status in ("NonQual         nan", "Avail     14.213"):
        state = voice_sync.gateway_state(targets, contact + status, endpoints, routes)
        assert state["account:ready"] == binding
    for broken in (
        routes.replace("'101'", "'102'"),
        routes.replace(f"${{PJSIP_DIAL_CONTACTS({browser})}}", f"PJSIP/{browser}"),
        routes.replace("PJSIP_DIAL_CONTACTS(", "PJSIP_DIAL_CONTACTS(wrong"),
        routes.replace("Dial(${VOICE_CONTACTS}", "Dial(${WRONG_CONTACTS}"),
        routes.replace("CALLERID(num)=101", "CALLERID(num)=102"),
        routes.replace("Goto", "Hangup"),
        routes.replace(f"@{trunk}", "@trunk"),
    ):
        state = voice_sync.gateway_state(targets, contact + "Avail 1.000", endpoints, broken)
        assert state["account:ready"] == "routes_pending"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("state", "ready"),
    (
        (voice_accounts.AccountState(reason="routes_pending", bridge_online=True), False),
        (
            voice_accounts.AccountState(
                reason="trunk_unregistered", bridge_online=True, gateway_routes_ready=True
            ),
            False,
        ),
        (
            voice_accounts.AccountState(
                credentials=("browser", SecretStr("secret")),
                bridge_online=True,
                gateway_routes_ready=True,
                trunk_registered=True,
            ),
            True,
        ),
    ),
)
async def test_voice_status_exposes_central_readiness(monkeypatch, state, ready):
    tenant, host, user = uuid4(), uuid4(), uuid4()
    principal = Principal(kind="user", id=user, tenant_id=tenant, role="operator")
    session = AsyncMock()
    session.scalar.side_effect = ["101", host]
    account_status = AsyncMock(return_value=state)
    monkeypatch.setattr(voice, "get_settings", lambda: SimpleNamespace(voice_enabled=True))
    monkeypatch.setattr(voice.voice_accounts, "account_status", account_status)
    response = voice.Response()

    status = await voice.voice_status(principal, session, response)

    assert response.headers["cache-control"] == "no-store"
    if ready:
        assert status.registration_revision and len(status.registration_revision) == 24
        assert "browser" not in status.model_dump_json()
    else:
        assert status.registration_revision is None
    assert status.model_dump() == {
        "registration_revision": status.registration_revision,
        "enabled": True,
        "extension": "101",
        "ready": ready,
        "reason": state.reason,
        "bridge_online": state.bridge_online,
        "gateway_routes_ready": state.gateway_routes_ready,
        "trunk_registered": state.trunk_registered,
    }
    account_status.assert_awaited_once_with(tenant, host, user, "101")


@pytest.mark.asyncio
async def test_readiness_reasons_never_return_unverified_credentials(monkeypatch):
    ids = uuid4(), uuid4(), uuid4()
    settings = SimpleNamespace(
        voice_enabled=True,
        voice_gateway_secret=SecretStr(secrets.token_hex(32)),
        voice_turn_secret=SecretStr(secrets.token_hex(32)),
    )
    redis = AsyncMock()
    monkeypatch.setattr(voice_accounts, "get_settings", lambda: settings)
    monkeypatch.setattr(voice_accounts.ratelimit, "redis_connection", lambda: redis)
    credentials = voice_accounts.account(settings.voice_gateway_secret, *ids, "generation")
    binding = f"101:{credentials[0]}"
    for online, value, reason, routes, registered in (
        (None, None, "bridge_offline", False, False),
        ("live", None, "sync_pending", False, False),
        ("live", "routes_pending", "routes_pending", False, False),
        ("live", "trunk_unregistered", "trunk_unregistered", True, False),
        ("live", f"102:{credentials[0]}", "sync_pending", False, False),
    ):
        redis.mget.return_value = [online, "generation", value]
        state = await voice_accounts.account_status(*ids, "101")
        assert state.credentials is None
        assert not state.ready
        assert state.reason == reason
        assert state.bridge_online == bool(online)
        assert state.gateway_routes_ready is routes
        assert state.trunk_registered is registered
        assert await voice_accounts.active_account(*ids, "101") is None
    redis.mget.return_value = ["live", "generation", binding]
    state = await voice_accounts.account_status(*ids, "101")
    assert state.credentials == credentials
    assert state.ready
    assert state.reason is None
    assert state.bridge_online
    assert state.gateway_routes_ready
    assert state.trunk_registered
    redis.mget.side_effect = ConnectionError
    state = await voice_accounts.account_status(*ids, "101")
    assert state == voice_accounts.AccountState(reason="status_unavailable")
    settings.voice_turn_secret = settings.voice_gateway_secret
    assert await voice_accounts.account_status(*ids, "101") == voice_accounts.AccountState(
        reason="gateway_config"
    )
    settings.voice_enabled = False
    assert await voice_accounts.account_status(*ids, "101") == voice_accounts.AccountState(
        reason="disabled"
    )
    assert await voice_accounts.active_account(*ids, "101") is None
