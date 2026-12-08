"""Bot registration and pairing codes.

These tests target the rules that make the feature safe rather than the happy path:

- a token is validated by `getMe` *before* anything is sealed or stored;
- a bot already owned by another organization cannot be silently re-bound;
- the pairing code is consumed by a conditional UPDATE, so two webhook workers cannot both win;
- a code minted for one platform cannot be redeemed on another;
- a test send can only reach a chat that is already linked to this tenant.

Handlers are called directly with fake sessions, following the repo's existing router tests: the
behaviour under test is the ordering and the guards, not FastAPI's plumbing.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.engine import IteratorResult
from sqlalchemy.engine.result import SimpleResultMetaData

from app.errors import ApiError
from app.services.messenger import bots as bot_service
from app.services.messenger import links as link_service
from app.services.messenger.base import BotIdentity


class _Rows:
    """One result shape for every query: the real code asks in three different ways."""

    def __init__(self, rows):
        self._rows = list(rows)

    def scalars(self):
        return self

    def tuples(self):
        return self

    def __iter__(self):
        return iter(self._rows)

    def mappings(self):
        return self

    def all(self):
        return list(self._rows)

    def scalar_one_or_none(self):
        return self._rows[0] if self._rows else None

    def scalar_one(self):
        if not self._rows:
            raise AssertionError("expected exactly one row")
        return self._rows[0]


class FakeControl:
    """A control session that answers by statement shape and records what it was asked."""

    def __init__(self, *, existing_bot=None, codes=None):
        self.existing_bot = existing_bot
        self.codes = codes or []
        self.added: list[object] = []
        self.statements: list[str] = []
        self.claimed: object | None = None

    async def get(self, model, key):
        return self.existing_bot

    async def execute(self, statement):
        sql = str(statement)
        self.statements.append(sql)
        if sql.strip().upper().startswith("UPDATE"):
            # The claim's UPDATE ... RETURNING: report the row only when one is provided.
            return _Rows([self.claimed] if self.claimed else [])
        if "FROM messenger_bots" in sql:
            return _Rows([self.existing_bot] if self.existing_bot else [])
        if "FROM messenger_pair_codes" in sql:
            return _Rows([self.claimed] if self.claimed else [])
        return _Rows([])

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        for row in [*self.added, self.claimed]:
            if row is not None and getattr(row, "id", None) is None:
                row.id = uuid4()


def _patch_identity(monkeypatch, identity: BotIdentity | Exception) -> list[str]:
    """Replace the live `getMe` call. Returns the platforms it was asked about."""
    asked: list[str] = []

    async def fake_validate(platform: str, token: str) -> BotIdentity:
        asked.append(platform)
        if isinstance(identity, Exception):
            raise identity
        return identity

    monkeypatch.setattr(bot_service, "validate_token", fake_validate)
    return asked


@pytest.mark.asyncio
async def test_register_stores_no_row_when_the_token_is_rejected(monkeypatch) -> None:
    """Validation runs first, so a bad token leaves nothing behind that looks like a working bot."""
    _patch_identity(
        monkeypatch,
        ApiError("messenger_bot_token_invalid", "توکن ربات پذیرفته نشد"),
    )
    control = FakeControl()
    with pytest.raises(ApiError) as caught:
        await bot_service.register(
            control,
            tenant_id=uuid4(),
            platform="telegram",
            token="123456:not-a-real-token",
            label=None,
            created_by=None,
        )
    assert caught.value.code == "messenger_bot_token_invalid"
    assert control.added == []
    # The token never reached storage, so it was never sealed either.
    assert not any("INSERT" in sql.upper() for sql in control.statements)


@pytest.mark.asyncio
async def test_register_refuses_a_bot_owned_by_another_tenant(monkeypatch) -> None:
    """`getMe` reporting someone else's bot must not silently take over its chat routing."""
    identity = BotIdentity(external_id="999", username="their_bot")
    _patch_identity(monkeypatch, identity)
    other_tenant = uuid4()
    control = FakeControl(
        existing_bot=SimpleNamespace(id=uuid4(), tenant_id=other_tenant, platform="telegram")
    )
    with pytest.raises(ApiError) as caught:
        await bot_service.register(
            control,
            tenant_id=uuid4(),
            platform="telegram",
            token="123456:abc",
            label=None,
            created_by=None,
        )
    assert caught.value.code == "messenger_bot_token_invalid"
    assert control.added == []


@pytest.mark.asyncio
async def test_register_rejects_an_identity_without_an_id(monkeypatch) -> None:
    """Without `external_id` the webhook cannot route, so a bot like this is unusable."""
    _patch_identity(monkeypatch, BotIdentity(external_id="", username="nameless"))
    control = FakeControl()
    with pytest.raises(ApiError) as caught:
        await bot_service.register(
            control,
            tenant_id=uuid4(),
            platform="telegram",
            token="123456:abc",
            label=None,
            created_by=None,
        )
    assert caught.value.code == "messenger_bot_token_invalid"
    assert control.added == []


@pytest.mark.asyncio
async def test_register_stores_the_hint_and_never_the_plaintext(monkeypatch) -> None:
    from cryptography.fernet import Fernet

    from app.services import platform_secrets

    # Sealing needs a real Fernet key. A generated one keeps the test offline and deterministic in
    # what it asserts: the stored value is ciphertext, not the token.
    monkeypatch.setattr(
        platform_secrets,
        "get_settings",
        lambda: SimpleNamespace(platform_secrets_key=Fernet.generate_key().decode("ascii")),
    )
    _patch_identity(monkeypatch, BotIdentity(external_id="42", username="seda_bot"))
    control = FakeControl()
    bot, _ = await bot_service.register(
        control,
        tenant_id=uuid4(),
        platform="telegram",
        token="123456789:abcdefghijklmnopqrstUVWX",
        label=None,
        created_by=None,
    )
    assert bot.external_id == "42"
    assert bot.label == "seda_bot"
    assert bot.token_hint == "UVWX"
    # The sealed value must not contain the plaintext, and must not be the plaintext.
    assert "abcdefghijklmnop" not in bot.token_secret
    assert bot.token_secret != "123456789:abcdefghijklmnopqrstUVWX"


def test_token_hint_reveals_at_most_four_characters() -> None:
    assert bot_service.token_hint("abcdefgh") == "efgh"
    # A token too short to have four spare characters reveals nothing at all: "ab" would be the
    # whole secret.
    assert bot_service.token_hint("ab") == ""
    assert bot_service.token_hint("") == ""


@pytest.mark.asyncio
async def test_pairing_code_is_hashed_and_never_stored_plaintext() -> None:
    control = FakeControl()
    code, expires_at = await link_service.issue_code(
        control, tenant_id=uuid4(), user_id=uuid4(), platform="telegram", bot_id=None
    )
    stored = control.added[0]
    assert code not in stored.code_hash
    assert link_service.normalize_code(code) == code
    assert stored.expires_at == expires_at
    assert expires_at > datetime.now(UTC)


def test_codes_normalise_what_a_phone_keyboard_adds() -> None:
    """A user pastes `/start ab cd-12` and it must still redeem."""
    assert link_service.normalize_code(" ab cd-12 ") == "ABCD12"
    assert link_service.normalize_code("ABCD12") == link_service.normalize_code("abcd-12")


def test_codes_exclude_lookalike_characters() -> None:
    """0/O and 1/I are retyped wrongly; neither is in the alphabet."""
    assert not set("01OI") & set(link_service.PAIRING_ALPHABET)
    # And the code is long enough that guessing is not the cheap path.
    assert link_service.PAIRING_CODE_LENGTH >= 8


@pytest.mark.asyncio
async def test_redeeming_an_unknown_code_raises_pairing_invalid() -> None:
    control = FakeControl()
    with pytest.raises(ApiError) as caught:
        await link_service.redeem(
            control,
            raw_code="ZZZZZZZZ",
            platform="telegram",
            bot_id=uuid4(),
            chat_id="1",
            chat_type="private",
        )
    assert caught.value.code == "messenger_pairing_invalid"


@pytest.mark.asyncio
async def test_a_code_minted_for_telegram_is_refused_on_bale() -> None:
    """The code is burned, which is correct: a code tried on the wrong platform is not left live."""
    tenant_id, user_id = uuid4(), uuid4()
    row = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        user_id=user_id,
        platform="telegram",
        bot_id=None,
        chat_id=None,
        used_at=datetime.now(UTC),
    )
    control = FakeControl()
    control.claimed = row
    with pytest.raises(ApiError) as caught:
        await link_service.redeem(
            control,
            raw_code="ABCD2345",
            platform="bale",
            bot_id=uuid4(),
            chat_id="77",
            chat_type="private",
        )
    assert caught.value.code == "messenger_pairing_invalid"


@pytest.mark.asyncio
async def test_redeeming_on_the_right_platform_creates_the_link() -> None:
    tenant_id, user_id = uuid4(), uuid4()
    row = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        user_id=user_id,
        platform="telegram",
        bot_id=None,
        chat_id=None,
        used_at=datetime.now(UTC),
    )
    control = FakeControl()
    control.claimed = row
    await link_service.redeem(
        control,
        raw_code="ABCD2345",
        platform="telegram",
        bot_id=uuid4(),
        chat_id="77",
        chat_type="private",
    )
    created = [r for r in control.added if type(r).__name__ == "MessengerLink"]
    assert len(created) == 1
    assert created[0].tenant_id == tenant_id
    assert created[0].user_id == user_id
    assert created[0].chat_id == "77"
    assert created[0].status == "linked"
    # The chat id the bot will write to is recorded on the code row too.
    assert row.chat_id == "77"


def test_chat_ids_are_masked_to_their_last_four_characters() -> None:
    assert link_service.masked_chat_id("-100123456789") == "…6789"
    assert link_service.masked_chat_id("12") == "12"


async def test_list_links_includes_tenant_user_names_and_chat_titles(monkeypatch) -> None:
    from app.routers import messenger as routes

    tenant_id = uuid4()
    bot = SimpleNamespace(id=uuid4(), label="صداسنج")
    rows = [
        SimpleNamespace(
            id=uuid4(),
            user_id=uuid4(),
            bot_id=bot.id,
            platform="bale",
            chat_id=chat_id,
            chat_type="private",
            status="linked",
            linked_at=None,
        )
        for chat_id in ("112345", "226789", "339876", "443210")
    ]
    monkeypatch.setattr(routes.link_service, "list_links", AsyncMock(return_value=rows))
    control = FakeControl(existing_bot=bot)
    monkeypatch.setattr(routes, "control_session_scope", _canned_scope(control))

    async def execute(statement):
        parameters = statement.compile().params
        assert parameters["tenant_id_1"] == tenant_id
        if "FROM users" in str(statement):
            assert set(parameters["id_1"]) == {row.user_id for row in rows}
            return _Rows(
                [
                    (rows[0].user_id, "  سارا احمدی  "),
                    (rows[1].user_id, "علی رضایی"),
                    (rows[2].user_id, "  "),
                ]
            )
        assert parameters["control_link_id_1"] == [row.id for row in rows]
        assert parameters["status_1"] == "linked"
        return IteratorResult(
            SimpleResultMetaData(["control_link_id", "title"]),
            iter([(rows[0].id, "گفتگوی گزارش روزانه"), (rows[2].id, "علی")]),
        )

    tenant = SimpleNamespace(execute=execute)

    def tenant_scope(requested_tenant_id):
        assert requested_tenant_id == tenant_id
        return _canned_scope(tenant)()

    monkeypatch.setattr(routes, "session_scope", tenant_scope)
    links = await routes.list_links(SimpleNamespace(tenant_id=tenant_id))

    assert [link["id"] for link in links] == [str(row.id) for row in rows]
    assert [link["title"] for link in links] == ["گفتگوی گزارش روزانه", None, "علی", None]
    assert [link["user_display_name"] for link in links] == ["سارا احمدی", "علی رضایی", None, None]
    assert [link["chat_id_masked"] for link in links] == ["…2345", "…6789", "…9876", "…3210"]
    assert links[0]["bot_label"] == bot.label
    assert all(not {"chat_id", "user_id", "email"}.intersection(link) for link in links)


@pytest.mark.asyncio
async def test_a_test_send_only_reaches_a_linked_chat(monkeypatch) -> None:
    """The guard that stops this endpoint becoming an authenticated spam relay."""
    from app.routers import messenger as routes

    sent = []

    class _Adapter:
        async def send_text(self, chat_id, text):
            sent.append((chat_id, text))
            return SimpleNamespace(ok=True, reason="ok", message_id="1")

    bot = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        platform="telegram",
        status="active",
        token_secret="fernet:v1:x",
    )

    async def fake_owned(control, tenant_id, bot_id):
        return bot

    async def fake_find_link(control, **kwargs):
        return None  # not linked

    monkeypatch.setattr(routes, "_owned_bot", fake_owned)
    monkeypatch.setattr(routes.link_service, "find_link", fake_find_link)
    monkeypatch.setattr(routes.bot_service, "unseal", lambda secret: "token")
    monkeypatch.setattr(routes.bot_service, "adapter_for", lambda p, t: _Adapter())

    control_ctx = _canned_scope(FakeControl())
    monkeypatch.setattr(routes, "control_session_scope", control_ctx)

    principal = SimpleNamespace(id=uuid4(), tenant_id=bot.tenant_id)
    payload = SimpleNamespace(bot_id=bot.id, chat_id="-100999", text="hello")
    with pytest.raises(ApiError) as caught:
        await routes.send_test(payload, _request(), principal)
    assert caught.value.code == "messenger_not_linked"
    assert sent == []


def _canned_scope(session):
    """A stand-in for an `async with` scope manager that yields one session."""

    class _Scope:
        async def __aenter__(self):
            return session

        async def __aexit__(self, *exc):
            return False

    def factory(*args, **kwargs):
        return _Scope()

    return factory


def _request():
    return SimpleNamespace(headers={}, client=SimpleNamespace(host="10.0.0.3"))


@pytest.mark.asyncio
async def test_deleting_a_bot_revokes_its_links_and_clears_the_webhook(monkeypatch) -> None:
    """A disabled bot must stop routing, not merely stop being listed."""
    from app.routers import messenger as routes

    tenant_id = uuid4()
    bot = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        platform="telegram",
        status="active",
        webhook_secret="live-secret",
        label="x",
        token_hint="1234",
        external_id="42",
    )
    revoked_ids = [uuid4(), uuid4()]
    called: dict[str, object] = {}

    async def fake_delete_webhook(b):
        called["delete_webhook"] = b.id

    async def fake_revoke_control(control, tid, bot_id):
        called["revoke_control"] = (tid, bot_id)
        return revoked_ids

    async def fake_revoke_tenant(tenant, ids):
        called["revoke_tenant"] = ids
        return len(ids)

    async def fake_mirror(tenant, b):
        return None

    async def fake_owned(control, tid, bot_id):
        return bot

    monkeypatch.setattr(routes.bot_service, "delete_webhook", fake_delete_webhook)
    monkeypatch.setattr(routes, "_owned_bot", fake_owned)
    monkeypatch.setattr(routes, "revoke_bot_links", fake_revoke_control)
    monkeypatch.setattr(routes, "revoke_tenant_links", fake_revoke_tenant)
    monkeypatch.setattr(routes.bot_service, "mirror", fake_mirror)
    monkeypatch.setattr(routes, "control_session_scope", _canned_scope(FakeControl()))
    monkeypatch.setattr(routes, "session_scope", _canned_scope(FakeControl()))

    principal = SimpleNamespace(id=uuid4(), tenant_id=tenant_id)
    await routes.delete_bot(bot.id, _request(), principal)

    assert called["delete_webhook"] == bot.id
    assert called["revoke_control"] == (tenant_id, bot.id)
    assert called["revoke_tenant"] == revoked_ids
    assert bot.status == "disabled"
    assert bot.webhook_secret is None


def test_pairing_codes_expire_inside_the_documented_window() -> None:
    expires = datetime.now(UTC) + timedelta(minutes=link_service.PAIRING_TTL_MINUTES)
    assert 10 <= link_service.PAIRING_TTL_MINUTES <= 30
    assert expires > datetime.now(UTC)
