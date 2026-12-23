import secrets
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import SecretStr

from app import voice_sync
from app.services import voice_accounts


def test_gateway_requires_registered_trunk_and_matching_routes():
    trunk = f"t{uuid4().hex}"
    browser = f"b{uuid4().hex}"
    binding = f"101:{browser}"
    targets = {trunk: {"account:ready": binding}}
    endpoints = f" Endpoint:  {trunk}  Not in use\n Endpoint:  {browser}/101  Unavailable"
    contact = f"  Contact:  {trunk}/sip:{trunk[:8]} 40dcab1b33 "
    routes = f"""[ Context 'from-{trunk}' created by 'pbx_config' ]
  '101' =>          1. Dial(PJSIP/{browser},45,i)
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
        routes.replace("CALLERID(num)=101", "CALLERID(num)=102"),
        routes.replace("Goto", "Hangup"),
        routes.replace(f"@{trunk}", "@trunk"),
    ):
        state = voice_sync.gateway_state(targets, contact + "Avail 1.000", endpoints, broken)
        assert state["account:ready"] == "routes_pending"


@pytest.mark.asyncio
async def test_readiness_reasons_never_return_unverified_credentials(monkeypatch):
    ids = uuid4(), uuid4(), uuid4()
    settings = SimpleNamespace(
        voice_gateway_secret=SecretStr(secrets.token_hex(32)),
        voice_turn_secret=SecretStr(secrets.token_hex(32)),
    )
    redis = AsyncMock()
    monkeypatch.setattr(voice_accounts, "get_settings", lambda: settings)
    monkeypatch.setattr(voice_accounts.ratelimit, "redis_connection", lambda: redis)
    credentials = voice_accounts.account(settings.voice_gateway_secret, *ids, "generation")
    binding = f"101:{credentials[0]}"
    for online, value, reason in (
        (None, binding, "bridge_offline"),
        ("live", None, "sync_pending"),
        ("live", "trunk_unregistered", "trunk_unregistered"),
        ("live", "routes_pending", "routes_pending"),
        ("live", f"102:{credentials[0]}", "sync_pending"),
    ):
        redis.mget.return_value = [online, "generation", value]
        assert await voice_accounts.account_status(*ids, "101") == (None, reason)
        assert await voice_accounts.active_account(*ids, "101") is None
    redis.mget.return_value = ["live", "generation", binding]
    assert await voice_accounts.account_status(*ids, "101") == (credentials, None)
    redis.mget.side_effect = ConnectionError
    assert await voice_accounts.account_status(*ids, "101") == (None, "status_unavailable")
    settings.voice_turn_secret = settings.voice_gateway_secret
    assert await voice_accounts.account_status(*ids, "101") == (None, "gateway_config")
