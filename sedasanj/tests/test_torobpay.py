from __future__ import annotations

import json
from urllib.parse import parse_qs

import httpx
import pytest

from app.services.gateways.base import AttemptRef, GatewayError, PaymentContext, PaymentLine
from app.services.gateways.torobpay import TorobPayGateway, torobpay_url

_CREDENTIALS = {
    "client_id": "id",
    "client_secret": "secret",
    "username": "demo",
    "password": "test",
    "category": "خدمات نرم‌افزاری",
}
_CONTEXT = PaymentContext(
    45000,
    50,
    "ORDER",
    "Credit",
    "https://merchant.example/callback?token=state",
    "09123456789",
    "",
    (PaymentLine("line", "Credit", 2, 25000),),
)


def _result(**response: object) -> httpx.Response:
    return httpx.Response(200, json={"successful": True, "response": response})


async def test_torobpay_checkout_settles_before_verification_succeeds_and_refunds() -> None:
    status = "PENDING"
    calls = []

    def provider(request: httpx.Request) -> httpx.Response:
        nonlocal status
        path = request.url.path
        calls.append(path.rsplit("/", 1)[-1])
        assert request.url.host == "cpg.torobpay.com"
        if path.endswith("/oauth/token"):
            assert request.headers["Authorization"].startswith("Basic ")
            assert parse_qs(request.content.decode()) == {
                "grant_type": ["password"],
                "scope": ["online-merchant"],
                "username": ["demo"],
                "password": ["test"],
            }
            return httpx.Response(200, json={"access_token": "test-access"})
        assert request.headers["Authorization"] == "Bearer test-access"
        if path.endswith("/eligible"):
            assert request.method == "GET" and request.url.params["amount"] == "45000"
            return _result(eligible=True)
        if path.endswith("/token"):
            body = json.loads(request.content)
            assert body["amount"] == 45000 and body["discountAmount"] == 5000
            assert body["paymentMethodTypeDto"] == "INSTALLMENT"
            assert httpx.URL(body["returnURL"]).params["transactionId"] == "50"
            assert body["cartList"][0]["cartItems"][0]["amount"] == 25000
            assert body["cartList"][0]["cartItems"][0]["count"] == 2
            return _result(
                amount="45000",
                paymentToken="stored-token",
                paymentPageUrl="https://pay.torobpay.com/installment",
            )
        if path.endswith("/status"):
            assert request.method == "GET" and request.url.params["paymentToken"] == "stored-token"
            return _result(status=status, transactionId="50")
        assert json.loads(request.content) == {"paymentToken": "stored-token"}
        status = {"verify": "VERIFY", "settle": "SETTLE", "cancel": "REVERT"}[calls[-1]]
        return _result(transactionId="50")

    gateway = TorobPayGateway(_CREDENTIALS, transport=httpx.MockTransport(provider))
    checkout = await gateway.request(_CONTEXT)
    assert checkout.redirect.method == "GET"
    callback = gateway.parse_callback({"state": "OK", "paymentToken": "forged"})
    assert callback.token is None
    attempt = AttemptRef(checkout.token, 50, 45000, callback.reference)
    assert not (await gateway.inquiry(attempt)).success
    assert (await gateway.verify(attempt)).success
    assert calls[-3:] == ["status", "verify", "settle"]
    assert (await gateway.verify(attempt)).success
    assert calls.count("settle") == 1
    assert await gateway.reverse(attempt)
    assert await gateway.reverse(attempt)
    assert calls.count("cancel") == 1


@pytest.mark.parametrize(("eligible", "amount"), [(False, 45000), (True, 450000)])
async def test_torobpay_rejects_ineligible_or_mismatched_checkout(
    eligible: bool, amount: int
) -> None:
    def provider(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/oauth/token"):
            return httpx.Response(200, json={"access_token": "test-access"})
        if request.url.path.endswith("/eligible"):
            return _result(eligible=eligible)
        assert eligible
        return _result(amount=amount)

    gateway = TorobPayGateway(_CREDENTIALS, transport=httpx.MockTransport(provider))
    with pytest.raises(GatewayError) as error:
        await gateway.request(_CONTEXT)
    assert error.value.code == ("torobpay_amount_mismatch" if eligible else "torobpay_ineligible")


@pytest.mark.parametrize("url", ["http://cpg.torobpay.com", "https://torobpay.com.example.org"])
def test_torobpay_rejects_untrusted_origins(url: str) -> None:
    with pytest.raises(GatewayError, match="check the TorobPay HTTPS address"):
        torobpay_url(url)
