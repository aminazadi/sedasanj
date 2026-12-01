"""A store build may not be sent to the bank payment page.

Bazaar and Myket reject apps that offer another payment channel, so the app hides every bank
button in those builds and the server refuses the route outright when the build says which store
it came from. The header is a signal, not authentication: no header (older builds) and `direct`
keep working, and a store build is turned away before the account or the order is even read —
which the `_personal` sentinel below proves, because it is never reached for a store.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app import deps
from app.errors import ERROR_STATUS, ApiError
from app.routers import jalase_negar_app

ORDER_ID = UUID("00000000-0000-4000-8000-000000000001")


def _request(channel: str | None) -> SimpleNamespace:
    headers = {} if channel is None else {"x-client-channel": channel}
    return SimpleNamespace(headers=headers)


def _principal() -> deps.Principal:
    return deps.Principal(
        "mobile",
        uuid4(),
        uuid4(),
        "member",
        scopes=frozenset({"meetings:write"}),
        user_id=uuid4(),
        key_kind="mobile",
    )


@pytest.fixture
def reached_personal(monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """Replace the account lookup with a sentinel, so 'got past the guard' is observable."""
    calls: list[bool] = []

    async def fake_personal(principal: deps.Principal) -> tuple[UUID, UUID]:
        calls.append(True)
        raise ApiError("not_found", "sentinel")

    monkeypatch.setattr(jalase_negar_app, "_personal", fake_personal)
    return calls


@pytest.mark.parametrize("channel", ["bazaar", "myket", "BAZAAR", " Myket "])
async def test_a_store_build_cannot_open_the_bank_page(
    channel: str, reached_personal: list[bool]
) -> None:
    with pytest.raises(ApiError) as raised:
        await jalase_negar_app.pay_order(ORDER_ID, _request(channel), _principal())
    assert raised.value.code == "payment_store_only"
    assert raised.value.message.startswith("در این نسخه پرداخت فقط از طریق")
    assert reached_personal == []


@pytest.mark.parametrize("channel", [None, "direct", "desktop", "sibapp"])
async def test_other_channels_reach_the_normal_payment_path(
    channel: str | None, reached_personal: list[bool]
) -> None:
    with pytest.raises(ApiError) as raised:
        await jalase_negar_app.pay_order(ORDER_ID, _request(channel), _principal())
    assert raised.value.code != "payment_store_only"
    assert reached_personal == [True]


def test_the_refusal_is_registered_with_a_status() -> None:
    assert ERROR_STATUS["payment_store_only"] == 422
