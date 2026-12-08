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


def test_customer_checkout_requires_confirmed_unit_and_opt_in() -> None:
    from app.services import gateway_settings

    code = gateway_settings.BAZAARPAY
    credentials = {"destination": "demo", "merchant_token": "test-token"}
    assert not gateway_settings.GatewayState(code, True, False, credentials).usable
    credentials["amount_unit"] = "rial"
    assert not gateway_settings.GatewayState(code, False, False, credentials).usable
    assert gateway_settings.GatewayState(code, True, False, credentials).usable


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


@pytest.mark.parametrize(("unit", "expected"), [("rial", 50000), ("toman", 5000)])
async def test_gateway_checkout_and_commit_use_separate_provider_operations(
    unit: str, expected: int
) -> None:
    from app.services.gateways.base import AttemptRef, PaymentContext
    from app.services.gateways.bazaarpay import BazaarPayGateway

    calls = []

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/badje/v1/")
        calls.append(path)
        if path == "checkout/init/":
            assert json.loads(request.content)["amount"] == expected
            return httpx.Response(
                200,
                json={"checkout_token": "123", "payment_url": "https://app.bazaar-pay.ir/payment"},
            )
        if path == "trace/":
            return httpx.Response(200, json={"status": "paid_not_committed"})
        return httpx.Response(204)

    gateway = BazaarPayGateway(
        {"destination": "demo", "merchant_token": "test-token", "amount_unit": unit},
        transport=httpx.MockTransport(handle),
    )
    checkout = await gateway.request(
        PaymentContext(50000, 1, "ORDER", "Credit", "https://example.test/return", "", "")
    )
    assert gateway.parse_callback({"status": "success", "token": "forged"}).token is None
    attempt = AttemptRef(checkout.token, 1, 50000)
    assert (await gateway.verify(attempt)).success
    assert calls == ["checkout/init/", "trace/"]
    assert await gateway.settle(attempt)
    assert calls == ["checkout/init/", "trace/", "trace/", "commit/"]
