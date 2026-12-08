"""Server-side client for the documented BazaarPay hosted checkout API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Literal, cast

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
)

_API_BASE = "https://api.bazaar-pay.ir/badje/v1/"
_CHECKOUT_HOST = "app.bazaar-pay.ir"
CheckoutStatus = Literal[
    "invalid_token",
    "unpaid",
    "paid_not_committed",
    "paid_not_committed_refunded",
    "paid_committed",
    "refunded",
    "timed_out",
]
_CHECKOUT_STATUSES = {
    "invalid_token",
    "unpaid",
    "paid_not_committed",
    "paid_not_committed_refunded",
    "paid_committed",
    "refunded",
    "timed_out",
}


@dataclass(frozen=True)
class BazaarPayCheckout:
    token: str
    payment_url: str


class BazaarPayClient:
    def __init__(
        self,
        *,
        destination: str,
        merchant_token: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._destination = destination
        self._merchant_token = merchant_token
        self._transport = transport

    async def test_access(self) -> None:
        """Check authenticated reporting access without creating a checkout."""
        until = datetime.now(UTC)
        data = await self._post(
            "get-checkouts-status/",
            {
                "start_datetime": (until - timedelta(hours=1)).isoformat(timespec="minutes"),
                "end_datetime": until.isoformat(timespec="minutes"),
                "filter_date_by": "creation_date",
            },
            expected_status=200,
        )
        if not isinstance(data.get("checkouts"), list):
            raise GatewayError("bazaarpay_invalid_response", "invalid BazaarPay report response")

    async def create_checkout(
        self, *, provider_amount: int, service_name: str, redirect_url: str
    ) -> BazaarPayCheckout:
        """Create a session using the amount unit confirmed for the merchant account."""
        try:
            callback = httpx.URL(redirect_url)
        except httpx.InvalidURL:
            raise GatewayError(
                "bazaarpay_invalid_redirect", "configure a valid HTTPS return URL"
            ) from None
        if (
            callback.scheme != "https"
            or not callback.host
            or callback.userinfo
            or callback.fragment
        ):
            raise GatewayError("bazaarpay_invalid_redirect", "configure a valid HTTPS return URL")
        data = await self._post(
            "checkout/init/",
            {
                "amount": provider_amount,
                "destination": self._destination,
                "service_name": service_name,
            },
            expected_status=200,
        )
        token, payment_url = data.get("checkout_token"), data.get("payment_url")
        if not isinstance(token, str) or not token or not isinstance(payment_url, str):
            raise GatewayError("bazaarpay_invalid_response", "invalid BazaarPay checkout response")
        try:
            url = httpx.URL(payment_url)
        except httpx.InvalidURL:
            raise GatewayError(
                "bazaarpay_invalid_response", "invalid BazaarPay checkout URL"
            ) from None
        if (
            url.scheme != "https"
            or url.host != _CHECKOUT_HOST
            or url.port is not None
            or url.userinfo
            or url.fragment
            or url.params.get_list("token") not in ([], [token])
        ):
            raise GatewayError("bazaarpay_invalid_response", "invalid BazaarPay checkout URL")
        url = url.copy_set_param("token", token).copy_set_param("redirect_url", str(callback))
        return BazaarPayCheckout(token, str(url))

    async def trace(self, token: str) -> CheckoutStatus:
        data = await self._post("trace/", {"checkout_token": token}, expected_status=200)
        status = data.get("status")
        if not isinstance(status, str) or status not in _CHECKOUT_STATUSES:
            raise GatewayError(
                "bazaarpay_invalid_response", "invalid BazaarPay checkout status", retryable=True
            )
        return cast(CheckoutStatus, status)

    async def commit(self, token: str) -> None:
        """Finalize payment after the purchased entitlement has been durably recorded."""
        await self._post("commit/", {"checkout_token": token}, expected_status=204)

    async def refund(self, token: str) -> None:
        """Request a full refund to the customer's BazaarPay wallet."""
        await self._post("refund/", {"checkout_token": token}, expected_status=204)

    async def _post(
        self, path: str, payload: dict[str, str | int], *, expected_status: int
    ) -> dict[str, object]:
        if not self._merchant_token or not all("!" <= char <= "~" for char in self._merchant_token):
            raise GatewayError(
                "bazaarpay_invalid_credentials", "check the BazaarPay merchant token"
            )
        try:
            async with httpx.AsyncClient(
                base_url=_API_BASE,
                headers={
                    "Authorization": f"Token {self._merchant_token}",
                    "User-Agent": "SedaSanj",
                },
                timeout=20.0,
                follow_redirects=False,
                transport=self._transport,
            ) as client:
                response = await client.post(path, json=payload)
        except httpx.HTTPError:
            raise GatewayError(
                "bazaarpay_unreachable", "BazaarPay is unreachable", retryable=True
            ) from None
        if response.status_code != expected_status:
            raise GatewayError(
                "bazaarpay_request_failed",
                "BazaarPay did not accept the request",
                retryable=response.status_code >= 500 or response.status_code in {408, 429},
            )
        if expected_status == 204:
            return {}
        try:
            data = response.json()
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise GatewayError("bazaarpay_invalid_response", "invalid BazaarPay response")
        return data


class BazaarPayGateway(Gateway):
    code = "bazaarpay"
    label = "بازارپی"
    min_rial = 10
    max_rial = 10_000_000_000
    needs_settle = True
    supports_reverse = True
    supports_checkout_inquiry = True

    def _provider(self) -> BazaarPayClient:
        return BazaarPayClient(
            destination=self.credentials["destination"],
            merchant_token=self.credentials["merchant_token"],
            transport=self._transport,
        )

    async def request(self, ctx: PaymentContext) -> PaymentStart:
        unit = self.credentials.get("amount_unit")
        if unit not in {"rial", "toman"}:
            raise GatewayError("bazaarpay_invalid_credentials", "confirm the BazaarPay amount unit")
        amount = ctx.amount_rial if unit == "rial" else ctx.amount_rial // 10
        if not 0 < amount <= 1_000_000_000:
            raise GatewayError("bazaarpay_amount_out_of_range", "choose another payment method")
        checkout = await self._provider().create_checkout(
            provider_amount=amount, service_name=ctx.description, redirect_url=ctx.callback_url
        )
        return PaymentStart(checkout.token, RedirectSpec("GET", checkout.payment_url), {})

    def parse_callback(self, params: dict[str, str]) -> CallbackInfo:
        # Browser fields cannot establish payment status. Trace the stored checkout token.
        return CallbackInfo("ok", None, None, None, None)

    async def inquiry(self, attempt: AttemptRef) -> Verification:
        status = await self._provider().trace(attempt.authority)
        if status in {"paid_not_committed", "paid_committed"}:
            return Verification(
                True,
                ref_id=sha256(attempt.authority.encode()).hexdigest(),
                already_verified=status == "paid_committed",
            )
        return Verification(False, code=status)

    async def verify(self, attempt: AttemptRef) -> Verification:
        result = await self.inquiry(attempt)
        if result.code == "unpaid":
            raise GatewayError(
                "bazaarpay_payment_pending", "check the payment status again", retryable=True
            )
        return result

    async def settle(self, attempt: AttemptRef) -> bool:
        provider = self._provider()
        status = await provider.trace(attempt.authority)
        if status == "paid_committed":
            return True
        if status != "paid_not_committed":
            raise GatewayError(f"bazaarpay_{status}", "reconcile the payment with BazaarPay")
        await provider.commit(attempt.authority)
        return True

    async def reverse(self, attempt: AttemptRef) -> bool:
        provider = self._provider()
        status = await provider.trace(attempt.authority)
        if status in {"refunded", "paid_not_committed_refunded"}:
            return True
        if status != "paid_committed":
            return False
        await provider.refund(attempt.authority)
        return True
