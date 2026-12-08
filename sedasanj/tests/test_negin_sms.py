from __future__ import annotations

import json
from unittest.mock import AsyncMock

import httpx
import pytest

from app.errors import ApiError
from app.models import SmsTemplate
from app.services import negin_sms, sms_notify, smsir
from app.services.demo_settings import DemoSettings, public_view

SETTINGS = DemoSettings(
    negin_username="sample", negin_password="test-secret", negin_line="9830003300"
)


def mock_send(monkeypatch, response: httpx.Response) -> list[dict]:  # type: ignore[no-untyped-def]
    bodies = []
    real_client = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == negin_sms.SEND_URL
        bodies.append(json.loads(request.content))
        return response

    monkeypatch.setattr(negin_sms, "_reserve_slot", AsyncMock())
    monkeypatch.setattr(
        negin_sms.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    return bodies


@pytest.mark.parametrize(
    ("template", "expected"),
    [
        (
            SmsTemplate(
                mode="negin_template",
                negin_template_index=0,
                parameters={"1": "MESSAGE", "0": "NAME"},
            ),
            {"type": 2, "message": "name|message", "template": 0},
        ),
        (
            SmsTemplate(mode="negin_text", message_text="{NAME}: {MESSAGE}"),
            {"type": 0, "message": "name: message", "line": "9830003300"},
        ),
    ],
)
async def test_event_send(monkeypatch, template, expected) -> None:  # type: ignore[no-untyped-def]
    bodies = mock_send(
        monkeypatch, httpx.Response(200, json={"status": -1, "data": {"message_id": "66110"}})
    )
    assert sms_notify.configured(template)
    await sms_notify.send_event(
        "09120000000", template, {"NAME": "name", "MESSAGE": "message"}, SETTINGS
    )
    assert bodies == [
        {
            "username": "sample",
            "password": "test-secret",
            "mobile": "09120000000",
            **expected,
        }
    ]


@pytest.mark.parametrize(
    ("response", "retryable", "unknown"),
    [
        (httpx.Response(409), True, False),
        (httpx.Response(503), False, True),
        (httpx.Response(200, json={"relogin": "1"}), False, False),
        (httpx.Response(200, json={"status": -1, "data": {"message_id": "9"}}), False, False),
        (httpx.Response(200, text="invalid JSON"), False, True),
    ],
)
async def test_provider_failure(monkeypatch, response, retryable, unknown) -> None:  # type: ignore[no-untyped-def]
    mock_send(monkeypatch, response)
    with pytest.raises(negin_sms.NeginSmsError) as caught:
        await negin_sms.send("09120000000", SETTINGS, message="test")
    assert (caught.value.retryable, caught.value.unknown) == (retryable, unknown)
    assert "test-secret" not in str(caught.value)


async def test_verification_error_and_public_settings(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    bodies = mock_send(monkeypatch, httpx.Response(401))
    settings = DemoSettings(
        otp_sms_mode="negin_text",
        negin_username="sample",
        negin_password="test-secret",
        negin_line="9830003300",
        negin_otp_text="Code: {CODE}",
    )
    with pytest.raises(ApiError) as caught:
        await smsir.send_verification("09120000000", "012345", settings)
    assert caught.value.code == "negin_sms_provider_error"
    assert bodies[0]["message"] == "Code: 012345"
    assert public_view(settings)["negin_password_configured"] is True
    assert "negin_password" not in public_view(settings)


async def test_invalid_saved_template_mapping_is_rejected(monkeypatch) -> None:
    send = AsyncMock()
    monkeypatch.setattr(negin_sms, "send", send)
    template = SmsTemplate(mode="negin_template", negin_template_index=0, parameters={"1": "ORG"})
    with pytest.raises(negin_sms.NeginSmsError, match="invalid saved template"):
        await sms_notify.send_event("09120000000", template, {"ORG": "sample"}, SETTINGS)
    send.assert_not_awaited()


def test_invalid_queued_report_reference_is_detected():
    from uuid import uuid4

    with pytest.raises(sms_notify.InvalidReportReference):
        sms_notify.delivery_parameters(sms_notify.REPORT_READY, uuid4(), {"RUN_ID": "invalid"})


async def test_verification_template_sends_zero_index_and_preserves_leading_zero(monkeypatch):
    bodies = mock_send(
        monkeypatch, httpx.Response(200, json={"status": -1, "data": {"message_id": "66110"}})
    )
    settings = DemoSettings(
        otp_sms_mode="negin_template",
        negin_username="sample",
        negin_password="test-secret",
        negin_otp_template=0,
    )
    await smsir.send_verification("09120000000", "012345", settings)
    assert bodies == [
        {
            "username": "sample",
            "password": "test-secret",
            "mobile": "09120000000",
            "type": 2,
            "template": 0,
            "message": "012345",
        }
    ]
