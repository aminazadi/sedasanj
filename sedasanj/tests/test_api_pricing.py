from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.services import api_pricing as pricing


async def test_default_and_override():
    tenant = uuid4()
    session = AsyncMock()
    session.get.return_value = None
    assert (await pricing.rate(session, tenant)).price == 0
    session.get.side_effect = [None, SimpleNamespace(value='{"mode":"custom","price":23}')]
    assert (await pricing.rate(session, tenant)).price == 23
    for mode in ("paid", "free"):
        session.get.side_effect = [SimpleNamespace(value=pricing.Rate(mode=mode).model_dump_json())]
        assert (await pricing.rate(session, tenant)).price == 0


async def test_paid_charge_and_change(monkeypatch):
    cache = SimpleNamespace(seconds=60, toman=1000, api_change=0)
    grant = SimpleNamespace(remaining_seconds=60, total_seconds=60)
    session = AsyncMock()
    session.execute.return_value = [(grant, 1000)]
    monkeypatch.setattr(pricing.billing, "_lock_cache", AsyncMock(return_value=cache))
    apply = AsyncMock()
    monkeypatch.setattr(pricing.billing, "_apply", apply)
    tenant, key = uuid4(), uuid4()
    for price in (10, 6):
        await pricing.charge(session, tenant, pricing.Rate(mode="custom", price=price), key)
        assert apply.await_args.kwargs["toman_delta"] == -price
    assert grant.remaining_seconds == 59
    assert cache.api_change == 1
    assert session.execute.await_count == 1
    with pytest.raises(ApiError) as error:
        await pricing.charge(session, tenant, pricing.Rate(mode="custom", price=999), key)
    assert error.value.code == "insufficient_credit"
    assert apply.await_count == 2


def test_rounding_preserves_prepaid_value():
    for amount in (1, 30, 61, 799, 10000):
        for need in range(1, amount + 1):
            used, value = pricing.consume(60, 60, amount, need)
            assert 0 < used <= 60
            assert value >= need
            assert value + (60 - used) * amount // 60 == amount


async def test_failed_endpoint_skips_charge(monkeypatch):
    from contextlib import asynccontextmanager

    from app import deps

    @asynccontextmanager
    async def scope(*args, **kwargs):
        yield AsyncMock()

    monkeypatch.setattr(deps, "session_scope", scope)
    monkeypatch.setattr(pricing, "rate", AsyncMock(return_value=pricing.Rate()))
    charge = AsyncMock()
    monkeypatch.setattr(pricing, "charge", charge)
    principal = deps.Principal("api_key", uuid4(), uuid4(), "agent")
    with pytest.raises(ApiError):
        async with asynccontextmanager(deps.metered_session)(principal):
            raise ApiError("not_found", "missing")
    charge.assert_not_awaited()
    async with asynccontextmanager(deps.metered_session)(principal):
        pass
    charge.assert_awaited_once()


async def test_credit_denial_precedes_http_success(monkeypatch):
    from contextlib import asynccontextmanager

    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient

    from app import deps
    from app.errors import install_error_handlers

    app = FastAPI()
    install_error_handlers(app)
    principal = deps.Principal("api_key", uuid4(), uuid4(), "agent")
    app.dependency_overrides[deps.current_api_key] = lambda: principal
    events = []

    @asynccontextmanager
    async def scope(tenant, **kwargs):
        try:
            yield AsyncMock()
        except ApiError:
            events.append("rollback")
            raise

    @app.get("/")
    async def example(session: deps.MeteredSession):
        events.append("result")
        return {"result": True}

    monkeypatch.setattr(deps, "session_scope", scope)
    monkeypatch.setattr(
        pricing, "rate", AsyncMock(return_value=pricing.Rate(mode="custom", price=1))
    )
    monkeypatch.setattr(
        pricing.billing,
        "_lock_cache",
        AsyncMock(return_value=SimpleNamespace(toman=0, seconds=0, api_change=0)),
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/")
    assert response.status_code == 402
    assert "insufficient_credit" in response.text
    assert events == ["result", "rollback"]
