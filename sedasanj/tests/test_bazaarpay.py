import json

import httpx
import pytest

from app.services.gateways.base import GatewayError
from app.services.gateways.bazaarpay import BazaarPayClient


def client(handler: httpx.MockTransport) -> BazaarPayClient:
    return BazaarPayClient(destination="demo", merchant_token="test-token", transport=handler)


async def test_checkout_trace_commit_and_refund() -> None:
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/badje/v1/")
        seen.append(path)
        assert request.url.host == "api.bazaar-pay.ir"
        assert request.headers["Authorization"] == "Token test-token"
        body = json.loads(request.content)
        if path == "checkout/init/":
            assert body == {"destination": "demo", "amount": 50000, "service_name": "Credit"}
            return httpx.Response(
                200,
                json={
                    "checkout_token": "123",
                    "payment_url": "https://app.bazaar-pay.ir/payment?token=123",
                },
            )
        assert body == {"checkout_token": "123"}
        if path == "trace/":
            return httpx.Response(200, json={"status": "paid_not_committed"})
        return httpx.Response(204)

    gateway = client(httpx.MockTransport(handle))
    callback = "https://example.test/return?order=1&attempt=2"
    checkout = await gateway.create_checkout(
        provider_amount=50000, service_name="Credit", redirect_url=callback
    )
    assert httpx.URL(checkout.payment_url).params["redirect_url"] == callback
    assert await gateway.trace(checkout.token) == "paid_not_committed"
    await gateway.commit(checkout.token)
    await gateway.refund(checkout.token)
    assert seen == ["checkout/init/", "trace/", "commit/", "refund/"]


@pytest.mark.parametrize(
    "url",
    [
        "https://app.bazaar-pay.ir.evil.test/payment?token=123",
        "http://app.bazaar-pay.ir/payment?token=123",
        "https://app.bazaar-pay.ir/payment?token=123&token=456",
    ],
)
async def test_rejects_untrusted_checkout_url(url: str) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"checkout_token": "123", "payment_url": url})

    with pytest.raises(GatewayError, match="invalid BazaarPay checkout URL"):
        await client(httpx.MockTransport(handle)).create_checkout(
            provider_amount=50000, service_name="Credit", redirect_url="https://example.test/return"
        )


async def test_unavailable_commit_does_not_expose_provider_response() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="provider-sensitive-response")

    with pytest.raises(GatewayError, match="did not accept the request") as exc:
        await client(httpx.MockTransport(handle)).commit("123")
    assert exc.value.retryable


async def test_access_checks_reports_without_creating_checkout() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/badje/v1/get-checkouts-status/"
        assert request.headers["Authorization"] == "Token test-token"
        assert json.loads(request.content)["filter_date_by"] == "creation_date"
        return httpx.Response(200, json={"checkouts": []})

    await client(httpx.MockTransport(handle)).test_access()


async def test_admin_configuration_cannot_enable_customer_checkout() -> None:
    from unittest.mock import AsyncMock

    from app.errors import ApiError
    from app.services import gateway_settings
    from app.services.gateways.registry import GATEWAY_ORDER

    code = gateway_settings.BAZAARPAY
    assert code in gateway_settings.ADMIN_GATEWAY_ORDER
    assert code not in GATEWAY_ORDER
    assert not gateway_settings.GatewayState(
        code, True, False, {"destination": "demo", "merchant_token": "test-token"}
    ).usable

    session = AsyncMock()
    with pytest.raises(ApiError, match="ابتدا اتصال پرداخت مشتری"):
        await gateway_settings.save(session, code, enabled=True, sandbox=None, credentials={})
    session.flush.assert_not_awaited()


async def test_checkout_accepts_token_separately_from_payment_url() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "checkout_token": "123",
                "payment_url": "https://app.bazaar-pay.ir/payment",
            },
        )

    result = await client(httpx.MockTransport(handle)).create_checkout(
        provider_amount=50000, service_name="Credit", redirect_url="https://example.test/return"
    )
    assert httpx.URL(result.payment_url).params["token"] == "123"


@pytest.mark.parametrize("callback", ["/return", "http://example.test", "https://x.test/#result"])
async def test_checkout_rejects_invalid_callback_before_provider_request(callback: str) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        pytest.fail("invalid callback should not create a checkout")

    with pytest.raises(GatewayError, match="configure a valid HTTPS return URL"):
        await client(httpx.MockTransport(handle)).create_checkout(
            provider_amount=50000, service_name="Credit", redirect_url=callback
        )
