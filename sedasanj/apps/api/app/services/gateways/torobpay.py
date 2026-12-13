"""TorobPay online installment checkout."""

from __future__ import annotations

from hashlib import sha256

import httpx

from app.services.gateways.base import (
    AttemptRef,
    CallbackInfo,
    Gateway,
    GatewayError,
    PaymentContext,
    PaymentStart,
    RedirectSpec,
    Verification,
    valid_mobile,
)

TOROBPAY_API = "https://cpg.torobpay.com/"
_PAYMENT = "api/online/payment/v1/"


def torobpay_url(value: str) -> httpx.URL:
    try:
        url = httpx.URL(value)
    except httpx.InvalidURL:
        raise GatewayError("torobpay_invalid_url", "check the TorobPay HTTPS address") from None
    if (
        url.scheme != "https"
        or not (url.host == "torobpay.com" or url.host.endswith(".torobpay.com"))
        or url.port is not None
        or url.userinfo
        or url.fragment
    ):
        raise GatewayError("torobpay_invalid_url", "check the TorobPay HTTPS address")
    return url


def _rial(value: object) -> int | None:
    if type(value) is int:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 19:
        return int(value)
    return None


class TorobPayGateway(Gateway):
    code = "torobpay"
    label = "ترب‌پی"
    min_rial = 10
    supports_reverse = True
    supports_checkout_inquiry = True

    def __init__(
        self,
        credentials: dict[str, str],
        *,
        sandbox: bool = False,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(credentials, sandbox=sandbox, transport=transport)
        self._token: str | None = None

    async def test_access(self) -> None:
        await self._authenticate()

    async def _authenticate(self) -> str:
        data = await self._send(
            "POST",
            "api/online/v1/oauth/token",
            auth=httpx.BasicAuth(self.credentials["client_id"], self.credentials["client_secret"]),
            data={
                "grant_type": "password",
                "scope": "online-merchant",
                "username": self.credentials["username"],
                "password": self.credentials["password"],
            },
        )
        token = data.get("access_token")
        if not isinstance(token, str) or not token or not all("!" <= c <= "~" for c in token):
            raise GatewayError("torobpay_auth_failed", "check the TorobPay merchant credentials")
        self._token = token
        return token

    async def _send(
        self,
        method: str,
        path: str,
        *,
        auth: httpx.BasicAuth | None = None,
        headers: dict[str, str] | None = None,
        data: dict[str, str] | None = None,
        params: dict[str, str | int] | None = None,
        json: dict[str, object] | None = None,
    ) -> dict[str, object]:
        base_url = torobpay_url(self.credentials.get("base_url") or TOROBPAY_API)
        try:
            async with self.client() as client:
                response = await client.request(
                    method,
                    base_url.join("/" + path),
                    auth=auth,
                    headers=headers,
                    data=data,
                    params=params,
                    json=json,
                )
        except httpx.HTTPError:
            raise GatewayError(
                "torobpay_unreachable", "TorobPay is unavailable", retryable=True
            ) from None
        if not response.is_success:
            raise GatewayError(
                f"torobpay_http_{response.status_code}",
                "check the TorobPay merchant connection or try another method",
                retryable=response.status_code >= 500 or response.status_code in {408, 429},
            )
        try:
            payload: object = response.json()
        except ValueError:
            payload = None
        if not isinstance(payload, dict):
            raise GatewayError(
                "torobpay_invalid_response", "TorobPay sent an invalid response", retryable=True
            )
        return payload

    async def _api(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        json: dict[str, object] | None = None,
    ) -> dict[str, object]:
        token = self._token or await self._authenticate()
        data = await self._send(
            method, path, headers={"Authorization": f"Bearer {token}"}, params=params, json=json
        )
        if data.get("successful") is not True:
            raise GatewayError(
                "torobpay_rejected", "check the payment status or choose another method"
            )
        result = data.get("response")
        return result if isinstance(result, dict) else {}

    async def request(self, ctx: PaymentContext) -> PaymentStart:
        if not ctx.lines:
            raise GatewayError(
                "torobpay_invalid_cart", "review the order before paying with TorobPay"
            )
        try:
            callback = httpx.URL(ctx.callback_url)
        except httpx.InvalidURL:
            raise GatewayError("torobpay_invalid_url", "configure an HTTPS return URL") from None
        if (
            callback.scheme != "https"
            or not callback.host
            or callback.userinfo
            or callback.fragment
        ):
            raise GatewayError("torobpay_invalid_url", "configure an HTTPS return URL")
        offer = await self._api(
            "GET", "api/online/offer/v1/eligible", params={"amount": ctx.amount_rial}
        )
        if offer.get("eligible") is not True:
            raise GatewayError(
                "torobpay_ineligible", "this order is ineligible; choose another method"
            )
        subtotal = sum(line.amount_rial * line.quantity for line in ctx.lines)
        if subtotal < ctx.amount_rial:
            raise GatewayError(
                "torobpay_invalid_cart", "review the order totals before using TorobPay"
            )
        mobile = valid_mobile(ctx.mobile.strip())
        body: dict[str, object] = {
            "amount": ctx.amount_rial,
            "transactionId": str(ctx.order_ref),
            "returnURL": str(callback.copy_set_param("transactionId", str(ctx.order_ref))),
            "paymentMethodTypeDto": "INSTALLMENT",
            "registration_phone_number": "",
            "discountAmount": subtotal - ctx.amount_rial,
            "cartList": [
                {
                    "cartId": ctx.order_ref,
                    "totalAmount": ctx.amount_rial,
                    "taxAmount": 0,
                    "shippingAmount": 0,
                    "isTaxIncluded": False,
                    "isShipmentIncluded": False,
                    "cartItems": [
                        {
                            "id": line.id,
                            "name": line.name,
                            "count": line.quantity,
                            "amount": line.amount_rial,
                            "category": self.credentials["category"],
                        }
                        for line in ctx.lines
                    ],
                }
            ],
        }
        if mobile:
            body["mobile"] = mobile
        result = await self._api("POST", _PAYMENT + "token", json=body)
        if _rial(result.get("amount")) != ctx.amount_rial:
            raise GatewayError("torobpay_amount_mismatch", "review the amount and retry")
        token, page = result.get("paymentToken"), result.get("paymentPageUrl")
        if not isinstance(token, str) or not 0 < len(token) <= 255 or not isinstance(page, str):
            raise GatewayError("torobpay_invalid_response", "TorobPay sent an invalid checkout")
        return PaymentStart(token, RedirectSpec("GET", str(torobpay_url(page))), {})

    def parse_callback(self, params: dict[str, str]) -> CallbackInfo:
        # The stored token and authenticated API determine the outcome.
        raw_ref = params.get("transactionId")
        order_ref = _rial(raw_ref) if raw_ref is not None else None
        return CallbackInfo(
            "ok",
            None,
            order_ref,
            None,
            None,
            {"verify_requested": "yes"} if params.get("state", "").upper() == "OK" else {},
        )

    async def _status(self, attempt: AttemptRef) -> str:
        result = await self._api(
            "GET", _PAYMENT + "status", params={"paymentToken": attempt.authority}
        )
        self._match(attempt, result)
        status = result.get("status")
        if status not in ("PENDING", "VERIFY", "SETTLE", "REVERT", "FAILED"):
            raise GatewayError(
                "torobpay_invalid_status", "recheck the TorobPay payment", retryable=True
            )
        return str(status)

    @staticmethod
    def _match(attempt: AttemptRef, result: dict[str, object]) -> None:
        if "amount" in result and _rial(result["amount"]) != attempt.amount_rial:
            raise GatewayError("torobpay_amount_mismatch", "reconcile the amount with TorobPay")
        transaction = result.get("transactionId")
        if transaction is not None and str(transaction) != str(attempt.order_ref):
            raise GatewayError(
                "torobpay_reference_mismatch", "reconcile the reference with TorobPay"
            )

    def _verified(self, attempt: AttemptRef) -> Verification:
        return Verification(True, ref_id=sha256(attempt.authority.encode()).hexdigest())

    async def inquiry(self, attempt: AttemptRef) -> Verification:
        status = await self._status(attempt)
        if status in {"VERIFY", "SETTLE"}:
            return self._verified(attempt)
        return Verification(False, code=f"torobpay_{status.lower()}")

    async def verify(self, attempt: AttemptRef) -> Verification:
        status = await self._status(attempt)
        if status in {"REVERT", "FAILED"}:
            return Verification(False, code=f"torobpay_{status.lower()}")
        if status == "SETTLE":
            return self._verified(attempt)
        body: dict[str, object] = {"paymentToken": attempt.authority}
        if status == "PENDING":
            if attempt.callback.get("verify_requested") != "yes":
                raise GatewayError(
                    "torobpay_pending", "recheck the TorobPay payment", retryable=True
                )
            self._match(attempt, await self._api("POST", _PAYMENT + "verify", json=body))
        self._match(attempt, await self._api("POST", _PAYMENT + "settle", json=body))
        return self._verified(attempt)

    async def reverse(self, attempt: AttemptRef) -> bool:
        status = await self._status(attempt)
        if status == "REVERT":
            return True
        if status not in {"VERIFY", "SETTLE"}:
            return False
        await self._api("POST", _PAYMENT + "cancel", json={"paymentToken": attempt.authority})
        return True
