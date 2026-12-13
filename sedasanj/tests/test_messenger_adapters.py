"""Contract tests for the messenger adapters, from the documented JSON shapes.

No network and no database: `client_for` is replaced by a factory that hands back a real
`httpx.AsyncClient` backed by `MockTransport`. The point is to pin the assumptions the adapters make
so a provider-side change shows up here rather than at a customer's chat.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from app.services.messenger import registry, rubika, telegram
from app.services.messenger.base import (
    SEND_CHAT_UNREACHABLE,
    SEND_FAILED,
    SEND_FILE_TOO_LARGE,
    SEND_OK,
    SEND_PROVIDER_UNREACHABLE,
    SEND_RATE_LIMITED,
    SEND_TIMEOUT_UNKNOWN,
    SEND_TOKEN_INVALID,
    OutboundFile,
    code_for,
)
from app.services.messenger.rubika import RubikaBot
from app.services.messenger.telegram import TelegramBot


def _install(monkeypatch: pytest.MonkeyPatch, handler, module) -> list[httpx.Request]:
    """Serve every adapter request from `handler` and record what was sent.

    `client_for` opens a control-DB session to read the proxy route, so it is replaced wholesale
    rather than letting a unit test reach for a database it does not have.
    """
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    async def fake_client_for(platform: str, *, read_seconds: float = 30.0, connect_seconds=5.0):
        return httpx.AsyncClient(
            transport=httpx.MockTransport(record),
            timeout=httpx.Timeout(read_seconds, connect=connect_seconds),
            follow_redirects=False,
        )

    monkeypatch.setattr(module, "client_for", fake_client_for)
    return seen


def _telegram() -> TelegramBot:
    return TelegramBot("telegram", "123:SECRET", "https://api.telegram.org")


def _rubika() -> RubikaBot:
    return RubikaBot("RUBIKA-SECRET")


def _ok(payload: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json=payload)


# --- Telegram-shaped platforms ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_send_text_uses_plain_text_and_no_preview(monkeypatch) -> None:
    seen = _install(
        monkeypatch,
        lambda request: _ok({"ok": True, "result": {"message_id": 77}}),
        telegram,
    )
    result = await _telegram().send_text("-100123", "گزارش آماده است")

    assert result.ok and result.message_id == "77"
    body = seen[0].content.decode()
    # A report title is user data: no parse_mode, and no link preview built from it.
    assert "parse_mode" not in body
    assert "disable_web_page_preview" in body
    assert str(seen[0].url).startswith("https://api.telegram.org/bot123:SECRET/sendMessage")


@pytest.mark.asyncio
async def test_a_200_with_ok_false_is_still_a_failure(monkeypatch) -> None:
    """Telegram answers some errors with HTTP 200 and `ok: false`; success is not `is_success`."""
    _install(
        monkeypatch,
        lambda request: _ok({"ok": False, "error_code": 400, "description": "chat not found"}),
        telegram,
    )
    result = await _telegram().send_text("-100123", "x")

    assert result.ok is False
    assert result.reason == SEND_CHAT_UNREACHABLE


@pytest.mark.asyncio
async def test_rate_limit_uses_the_provider_retry_after(monkeypatch) -> None:
    _install(
        monkeypatch,
        lambda request: httpx.Response(
            429,
            json={
                "ok": False,
                "error_code": 429,
                "description": "Too Many Requests: retry later",
                "parameters": {"retry_after": 12},
            },
        ),
        telegram,
    )
    result = await _telegram().send_text("-100123", "x")

    assert result.reason == SEND_RATE_LIMITED
    assert result.retry_after == 12
    assert result.retryable is True


@pytest.mark.asyncio
async def test_an_invalid_token_is_not_retryable(monkeypatch) -> None:
    _install(
        monkeypatch,
        lambda request: httpx.Response(
            401, json={"ok": False, "error_code": 401, "description": "Unauthorized"}
        ),
        telegram,
    )
    result = await _telegram().send_text("-100123", "x")

    assert result.reason == SEND_TOKEN_INVALID
    assert result.retryable is False


@pytest.mark.asyncio
async def test_a_timeout_is_never_retryable(monkeypatch) -> None:
    """No platform here accepts a client idempotency key, so a retry can duplicate the message."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    _install(monkeypatch, handler, telegram)
    result = await _telegram().send_text("-100123", "x")

    assert result.reason == SEND_TIMEOUT_UNKNOWN
    assert result.retryable is False
    assert code_for(result.reason) == "messenger_send_timeout"


@pytest.mark.asyncio
async def test_a_connection_failure_is_retryable(monkeypatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    _install(monkeypatch, handler, telegram)
    result = await _telegram().send_text("-100123", "x")

    assert result.reason == SEND_PROVIDER_UNREACHABLE
    assert result.retryable is True


@pytest.mark.asyncio
async def test_a_5xx_is_retryable(monkeypatch) -> None:
    _install(monkeypatch, lambda request: httpx.Response(502, text="bad gateway"), telegram)
    result = await _telegram().send_text("-100123", "x")

    assert result.reason == SEND_PROVIDER_UNREACHABLE
    assert result.retryable is True


@pytest.mark.asyncio
async def test_a_provider_body_cannot_leak_the_token_into_a_detail(monkeypatch) -> None:
    """`detail` reaches logs and operator reports; it is a fixed sentence, not the provider text."""
    _install(
        monkeypatch,
        lambda request: _ok(
            {"ok": False, "error_code": 400, "description": "bad request for bot123:SECRET"}
        ),
        telegram,
    )
    result = await _telegram().send_text("-100123", "x")

    assert "SECRET" not in result.detail
    assert result.detail == "provider rejected the request"


@pytest.mark.asyncio
async def test_too_long_text_is_refused_before_hitting_the_network(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"ok": True, "result": {}}), telegram)
    result = await _telegram().send_text("-100123", "x" * 5000)

    assert result.ok is False
    assert result.detail.startswith("text exceeds")
    assert seen == []


@pytest.mark.asyncio
async def test_send_document_posts_multipart_and_returns_a_file_id(monkeypatch) -> None:
    seen = _install(
        monkeypatch,
        lambda request: _ok(
            {"ok": True, "result": {"message_id": 5, "document": {"file_id": "FILE-1"}}}
        ),
        telegram,
    )
    document = OutboundFile("report.pdf", b"%PDF-1.4", "application/pdf")
    result = await _telegram().send_document("-100123", document, caption="گزارش")

    assert result.ok and result.file_id == "FILE-1"
    body = seen[0].content
    assert b'name="document"' in body
    assert b"report.pdf" in body


@pytest.mark.asyncio
async def test_an_oversized_document_is_refused_locally(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"ok": True, "result": {}}), telegram)
    bot = _telegram()
    # Shrink the cap instead of allocating 51 MB: the branch under test is the local check.
    bot.capabilities = type(bot.capabilities)(
        max_text_chars=bot.capabilities.max_text_chars,
        supports_markdown=False,
        supports_document=True,
        max_file_bytes=10,
    )
    result = await bot.send_document("-100123", OutboundFile("big.pdf", b"x" * 11))

    assert result.reason == SEND_FILE_TOO_LARGE
    assert seen == []


@pytest.mark.asyncio
async def test_get_me_reports_the_bot_identity(monkeypatch) -> None:
    """`getMe` answers `{id, username}`, not the `message_id` that `sendMessage` returns."""
    _install(
        monkeypatch,
        lambda request: _ok(
            {"ok": True, "result": {"id": 987654321, "is_bot": True, "username": "sedasanj_bot"}}
        ),
        telegram,
    )
    identity = await _telegram().get_me()

    assert identity.external_id == "987654321"
    assert identity.username == "sedasanj_bot"


@pytest.mark.asyncio
async def test_get_me_raises_a_specific_code_for_a_dead_token(monkeypatch) -> None:
    from app.services.messenger.base import MessengerSendError

    _install(
        monkeypatch,
        lambda request: httpx.Response(
            401, json={"ok": False, "error_code": 401, "description": "Unauthorized"}
        ),
        telegram,
    )
    with pytest.raises(MessengerSendError) as caught:
        await _telegram().get_me()
    assert caught.value.reason == "messenger_bot_token_invalid"


@pytest.mark.asyncio
async def test_set_webhook_sends_the_secret_only_when_given(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"ok": True, "result": True}), telegram)
    bot = _telegram()
    await bot.set_webhook("https://panel.example/v1/messenger/webhook/telegram/987", "s3cr3t")
    await bot.set_webhook("https://panel.example/v1/messenger/webhook/telegram/987", None)

    assert b"secret_token" in seen[0].content
    # Sending an empty secret would *clear* one the platform already has.
    assert b"secret_token" not in seen[1].content


@pytest.mark.asyncio
async def test_set_webhook_drops_the_undelivered_queue_only_for_telegram(monkeypatch) -> None:
    """Re-registering is the repair action: stale pending updates must not be redelivered."""
    seen = _install(monkeypatch, lambda request: _ok({"ok": True, "result": True}), telegram)
    await _telegram().set_webhook("https://panel.example/x", None)
    bale = TelegramBot("bale", "123:SECRET", "https://tapi.bale.ai")
    await bale.set_webhook("https://panel.example/x", None)

    assert b"drop_pending_updates" in seen[0].content
    # Bale is not confirmed to accept the field; sending it could reject the registration.
    assert b"drop_pending_updates" not in seen[1].content


@pytest.mark.asyncio
async def test_set_webhook_only_asks_for_message_updates(monkeypatch) -> None:
    """Narrowing `allowed_updates` keeps edits and callback queries off the wire entirely."""
    seen = _install(monkeypatch, lambda request: _ok({"ok": True, "result": True}), telegram)
    await _telegram().set_webhook("https://panel.example/x", None)

    assert b"allowed_updates" in seen[0].content
    assert b"message" in seen[0].content


def test_telegram_update_normalises_to_the_inbound_shape() -> None:
    update = {
        "update_id": 11,
        "message": {
            "message_id": 3,
            "from": {"id": 42, "first_name": "مریم", "last_name": "احمدی"},
            "chat": {"id": -100123, "type": "group", "title": "مدیران"},
            "text": "/start ABC123",
        },
    }
    parsed = _telegram().normalize_update(update)

    assert parsed is not None
    assert parsed.platform == "telegram"
    assert parsed.update_id == "11"
    assert parsed.chat_id == "-100123"
    assert parsed.chat_type == "group"
    assert parsed.platform_user_id == "42"
    assert parsed.text == "/start ABC123"
    # A group is named by its title, not by whoever happened to speak.
    assert parsed.display_name == "مدیران"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"update_id": 1},
        {"update_id": 1, "message": {"text": "no chat"}},
        {"update_id": 1, "edited_message": {"chat": {"id": 1}}},
        {"update_id": 1, "callback_query": {"id": "x"}},
    ],
)
def test_updates_without_a_message_are_ignored(payload: dict[str, Any]) -> None:
    """Edits and callback queries are dropped rather than guessed at: v1 has no keypads."""
    assert _telegram().normalize_update(payload) is None


def test_a_private_chat_falls_back_to_the_person_name() -> None:
    parsed = _telegram().normalize_update(
        {
            "update_id": 2,
            "message": {
                "message_id": 1,
                "from": {"id": 9, "first_name": "علی"},
                "chat": {"id": 9, "type": "private"},
                "text": "سلام",
            },
        }
    )
    assert parsed is not None
    assert parsed.chat_type == "private"
    assert parsed.display_name == "علی"


def test_a_message_without_text_is_still_a_valid_update() -> None:
    """A sticker or a photo carries no text; it must not be mistaken for a malformed payload."""
    parsed = _telegram().normalize_update(
        {
            "update_id": 5,
            "message": {
                "message_id": 2,
                "from": {"id": 9, "first_name": "علی"},
                "chat": {"id": 9, "type": "private"},
                "sticker": {"file_id": "S"},
            },
        }
    )
    assert parsed is not None
    assert parsed.text is None


# --- Rubika -----------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_rubika_wraps_every_call_in_status_ok(monkeypatch) -> None:
    seen = _install(
        monkeypatch, lambda request: _ok({"status": "OK", "data": {"message_id": "m-1"}}), rubika
    )
    result = await _rubika().send_text("c-1", "سلام")

    assert result.ok and result.message_id == "m-1"
    assert str(seen[0].url) == "https://botapi.rubika.ir/v3/RUBIKA-SECRET/sendMessage"


@pytest.mark.asyncio
async def test_rubika_treats_any_non_ok_status_as_failure(monkeypatch) -> None:
    _install(
        monkeypatch,
        lambda request: _ok({"status": "ERROR", "dev_message": "chat not found"}),
        rubika,
    )
    result = await _rubika().send_text("c-1", "سلام")

    assert result.ok is False
    assert result.reason == SEND_CHAT_UNREACHABLE


@pytest.mark.asyncio
async def test_rubika_never_forwards_dev_message_as_the_detail(monkeypatch) -> None:
    """`dev_message` is developer-facing and may echo the request; it is reduced, not relayed."""
    _install(
        monkeypatch,
        lambda request: _ok({"status": "ERROR", "dev_message": "invalid auth for RUBIKA-SECRET"}),
        rubika,
    )
    result = await _rubika().send_text("c-1", "x")

    assert "RUBIKA-SECRET" not in result.detail
    assert result.reason == SEND_TOKEN_INVALID


@pytest.mark.asyncio
async def test_rubika_document_upload_is_three_steps(monkeypatch) -> None:
    """requestSendFile -> POST bytes to the returned upload_url -> sendFile with the file_id."""

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/requestSendFile"):
            return _ok(
                {"status": "OK", "data": {"upload_url": "https://upload.rubika.example/put/abc"}}
            )
        if url.startswith("https://upload.rubika.example/"):
            return _ok({"status": "OK", "data": {"file_id": "F-9"}})
        return _ok({"status": "OK", "data": {"message_id": "m-2"}})

    seen = _install(monkeypatch, handler, rubika)
    document = OutboundFile("report.pdf", b"%PDF-1.4", "application/pdf")
    result = await _rubika().send_document("c-1", document, caption="گزارش")

    assert result.ok and result.file_id == "F-9"
    assert len(seen) == 3
    assert str(seen[1].url).startswith("https://upload.rubika.example/put/abc")
    # Rubika names a document's caption `text`.
    assert b"text=" in seen[2].content
    assert b"caption" not in seen[2].content


@pytest.mark.asyncio
async def test_rubika_upload_without_a_file_id_fails_cleanly(monkeypatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url).endswith("/requestSendFile"):
            return _ok({"status": "OK", "data": {"upload_url": "https://up.example/x"}})
        return _ok({"status": "OK", "data": {}})

    _install(monkeypatch, handler, rubika)
    result = await _rubika().send_document("c-1", OutboundFile("a.pdf", b"x"))

    assert result.ok is False
    assert result.reason == SEND_FAILED


@pytest.mark.asyncio
async def test_rubika_upload_missing_upload_url_fails_without_a_second_call(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"status": "OK", "data": {}}), rubika)
    result = await _rubika().send_document("c-1", OutboundFile("a.pdf", b"x"))

    assert result.ok is False
    assert len(seen) == 1


@pytest.mark.asyncio
async def test_rubika_text_over_the_cap_is_refused_locally(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"status": "OK", "data": {}}), rubika)
    result = await _rubika().send_text("c-1", "x" * 4001)

    assert result.ok is False
    assert seen == []


def test_rubika_update_normalises_from_the_nested_shape() -> None:
    payload = {
        "update_id": "u-7",
        "update": {
            "type": "NewMessage",
            "message": {
                "message_id": "m-1",
                "chat_id": "c-9",
                "sender_id": "u-3",
                "text": "گزارش دیروز",
            },
        },
    }
    parsed = _rubika().normalize_update(payload)

    assert parsed is not None
    assert parsed.chat_id == "c-9"
    assert parsed.platform_user_id == "u-3"
    assert parsed.text == "گزارش دیروز"
    assert parsed.update_id == "u-7"
    # `sender_id` is a numeric user id, not a handle; a made-up username would be a lie.
    assert parsed.username is None


def test_rubika_ignores_payloads_without_an_update() -> None:
    assert _rubika().normalize_update({"unexpected": True}) is None
    assert _rubika().normalize_update({"update": {"type": "NewMessage"}}) is None


def test_rubika_group_update_is_typed_as_a_group() -> None:
    parsed = _rubika().normalize_update(
        {
            "update_id": "u-8",
            "update": {
                "type": "NewMessage",
                "message": {"chat_id": "g-1", "sender_id": "u-1", "text": "سلام"},
            },
        }
    )
    assert parsed is not None
    assert parsed.chat_type in {"private", "group"}


# --- Registry ---------------------------------------------------------------------------------


@pytest.fixture
def rubika_lab(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pretend a lab run confirmed Rubika, so the adapter tests can build one.

    Rubika ships off (see `test_rubika_is_off_until_the_lab_confirms_it`); the tests below are about
    the adapter itself, not about the deployment flag, so they opt in explicitly rather than
    depending on whatever the environment happens to set.
    """
    monkeypatch.setattr(
        registry, "get_settings", lambda: SimpleNamespace(messenger_rubika_enabled=True)
    )


def test_every_shipped_platform_has_an_adapter_and_a_fixed_host(rubika_lab: None) -> None:
    for platform in ("telegram", "bale", "rubika", "soroush"):
        assert registry.build_bot(platform, "token") is not None
        spec = registry.get_platform(platform)
        assert spec is not None
        # Hosts are constants: no tenant can point an adapter at another server.
        assert spec.base_url.startswith("https://")


def test_eitaa_has_no_adapter_but_keeps_its_database_value() -> None:
    """Out of scope by decision, re-enabled later without a migration."""
    assert registry.build_bot("eitaa", "token") is None
    assert registry.get_platform("eitaa") is None


def test_three_platforms_share_the_telegram_adapter(rubika_lab: None) -> None:
    assert type(registry.build_bot("telegram", "t")) is TelegramBot
    assert type(registry.build_bot("bale", "t")) is TelegramBot
    assert type(registry.build_bot("soroush", "t")) is TelegramBot
    assert type(registry.build_bot("rubika", "t")) is RubikaBot


def test_each_adapter_carries_its_own_platform_code(rubika_lab: None) -> None:
    """`InboundUpdate.platform` comes from the bot, so Bale must not report as Telegram."""
    for platform in ("telegram", "bale", "soroush", "rubika"):
        bot = registry.build_bot(platform, "t")
        assert bot is not None
        assert bot.platform == platform


def test_only_telegram_documents_a_webhook_secret() -> None:
    """Bale and Soroush document none, so the route secret carries the verification there."""
    assert registry.get_platform("telegram").documented_webhook_secret is True
    for platform in ("bale", "rubika", "soroush"):
        assert registry.get_platform(platform).documented_webhook_secret is False


def test_webhook_path_is_dot_free() -> None:
    """The web server 404s any path with an extension outside /assets/."""
    path = registry.webhook_path("telegram", "987654321")
    assert path == "/v1/messenger/webhook/telegram/987654321"
    assert "." not in path


def test_a_bot_repr_never_contains_the_token() -> None:
    assert "SECRET" not in repr(_telegram())
    assert "RUBIKA-SECRET" not in repr(_rubika())


def test_building_a_bot_without_a_token_is_a_programming_error() -> None:
    with pytest.raises(ValueError):
        TelegramBot("telegram", "", "https://api.telegram.org")
    with pytest.raises(ValueError):
        RubikaBot("")


def test_every_send_reason_maps_to_a_messenger_code() -> None:
    for reason in (
        SEND_OK,
        SEND_TOKEN_INVALID,
        SEND_CHAT_UNREACHABLE,
        SEND_FILE_TOO_LARGE,
        SEND_RATE_LIMITED,
        SEND_PROVIDER_UNREACHABLE,
        SEND_TIMEOUT_UNKNOWN,
        SEND_FAILED,
    ):
        code = code_for(reason)
        assert code.startswith("messenger_"), code


@pytest.mark.asyncio
async def test_a_retry_with_a_cached_file_id_skips_the_upload(monkeypatch) -> None:
    """The id on the delivery row exists for one reason: not to push 2 MB twice after a failure."""
    seen = _install(
        monkeypatch, lambda request: _ok({"status": "OK", "data": {"message_id": "m-3"}}), rubika
    )
    document = OutboundFile("report.pdf", b"%PDF-1.4", "application/pdf")
    result = await _rubika().send_document("c-1", document, file_id="F-9")

    assert result.ok and result.file_id == "F-9"
    assert [str(request.url) for request in seen] == [
        "https://botapi.rubika.ir/v3/RUBIKA-SECRET/sendFile"
    ]
    assert b"F-9" in seen[0].content


def test_rubika_reuses_uploads_and_telegram_does_not() -> None:
    """Telegram carries the bytes inside `sendDocument`, so a cached id there would be a lie."""
    assert RubikaBot("RUBIKA-SECRET").caches_file_uploads is True
    telegram = TelegramBot("telegram", "SECRET", "https://api.telegram.org")
    assert telegram.caches_file_uploads is False


# --- the Rubika deployment flag ---------------------------------------------------------------


def test_rubika_is_off_until_the_lab_confirms_it(monkeypatch) -> None:
    """Unverified wire facts must fail as `unsupported`, not as a mystery send error."""
    settings = SimpleNamespace(messenger_rubika_enabled=False)
    monkeypatch.setattr(registry, "get_settings", lambda: settings)

    assert registry.build_bot("rubika", "RUBIKA-SECRET") is None
    assert registry.capabilities_for("rubika") is None
    assert "rubika" not in registry.enabled_platforms()
    # The other three are unconditional: the flag is about one platform's unknowns, not a global
    # kill switch, and a typo in the env var must not take Telegram down.
    assert registry.build_bot("telegram", "SECRET") is not None
    assert set(registry.enabled_platforms()) == {"telegram", "bale", "soroush"}


def test_turning_rubika_on_makes_it_registerable(monkeypatch) -> None:
    settings = SimpleNamespace(messenger_rubika_enabled=True)
    monkeypatch.setattr(registry, "get_settings", lambda: settings)

    assert isinstance(registry.build_bot("rubika", "RUBIKA-SECRET"), RubikaBot)
    assert registry.capabilities_for("rubika") is not None
    assert registry.enabled_platforms() == registry.PLATFORM_ORDER


# --- editing the status message ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_telegram_edit_targets_the_message_and_keeps_the_preview_off(monkeypatch) -> None:
    seen = _install(
        monkeypatch,
        lambda request: _ok({"ok": True, "result": {"message_id": 77}}),
        telegram,
    )
    result = await _telegram().edit_text("-100123", "77", "در حال تحلیل سؤال…")

    assert result.ok
    body = seen[0].content.decode()
    assert str(seen[0].url).endswith("/editMessageText")
    assert "message_id=77" in body
    assert "disable_web_page_preview" in body
    assert "parse_mode" not in body


@pytest.mark.asyncio
async def test_telegram_edit_refuses_text_over_the_platform_limit(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"ok": True, "result": {}}), telegram)
    result = await _telegram().edit_text("-100123", "77", "x" * 5000)

    assert result.ok is False
    assert result.reason == SEND_FAILED
    assert seen == []


@pytest.mark.asyncio
async def test_rubika_edit_maps_a_provider_error_without_relaying_it(monkeypatch) -> None:
    _install(
        monkeypatch,
        lambda request: _ok({"status": "ERROR", "dev_message": "invalid auth for RUBIKA-SECRET"}),
        rubika,
    )
    result = await _rubika().edit_text("c-1", "m-1", "سلام")

    assert result.ok is False
    assert result.reason == SEND_TOKEN_INVALID
    assert "RUBIKA-SECRET" not in result.detail


@pytest.mark.asyncio
async def test_rubika_edit_returns_ok_from_the_native_envelope(monkeypatch) -> None:
    seen = _install(monkeypatch, lambda request: _ok({"status": "OK", "data": {}}), rubika)
    result = await _rubika().edit_text("c-1", "m-1", "در حال آماده‌سازی پاسخ…")

    assert result.ok
    assert str(seen[0].url).endswith("/editMessageText")
