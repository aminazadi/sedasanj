"""The platform-default bot, and the boundary that keeps it away from tenants.

A tenant-less bot is the one row whose traffic is every organization's, so the properties under
test are the refusals, not the happy path:

- a tenant saving the default bot's token is refused, instead of silently taking over routing;
- an admin cannot promote a bot a tenant already owns, which would break that tenant's delivery;
- `get_default` refuses a tenant-owned id, so an admin handler cannot be aimed at one by guessing;
- no response ever carries the token, only its last four characters;
- a platform reads as disabled until someone switches it on.
"""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.services.messenger import bots as bot_service
from app.services.messenger.base import BotIdentity


class _Rows:
    def __init__(self, rows):
        self._rows = list(rows)

    def scalars(self):
        return self

    def __iter__(self):
        return iter(self._rows)

    def all(self):
        return list(self._rows)

    def scalar_one_or_none(self):
        return self._rows[0] if self._rows else None


class FakeControl:
    """Answers by statement shape; records writes so a test can assert nothing was stored."""

    def __init__(self, *, existing=None, settings=None, get_row=None):
        self.existing = existing
        self.settings = settings or []
        self.get_row = get_row
        self.added: list[object] = []

    async def execute(self, statement):
        sql = str(statement)
        if "FROM platform_settings" in sql:
            return _Rows(self.settings)
        if "FROM messenger_bots" in sql:
            return _Rows([self.existing] if self.existing else [])
        return _Rows([])

    async def get(self, model, key):
        return self.get_row

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        for row in self.added:
            if getattr(row, "id", None) is None:
                row.id = uuid4()


@pytest.fixture(autouse=True)
def _no_real_sealing(monkeypatch):
    """Sealing is exercised in `test_messenger_pairing`; here it would only need a Fernet key."""
    monkeypatch.setattr(bot_service, "seal", lambda token: f"sealed:{token}")


def _identity(external_id: str = "42") -> BotIdentity:
    return BotIdentity(external_id=external_id, username="seda_bot")


@pytest.mark.asyncio
async def test_a_tenant_cannot_claim_the_default_bot(monkeypatch) -> None:
    """The whole point of the boundary: one tenant must not inherit every tenant's traffic."""

    async def fake_validate(platform: str, token: str) -> BotIdentity:
        return _identity()

    monkeypatch.setattr(bot_service, "validate_token", fake_validate)
    control = FakeControl(existing=SimpleNamespace(id=uuid4(), tenant_id=None, platform="telegram"))
    with pytest.raises(ApiError) as caught:
        await bot_service.register(
            control,
            tenant_id=uuid4(),
            platform="telegram",
            token="123456:abcdefghijkl",
            label=None,
            created_by=None,
        )
    assert caught.value.code == "messenger_bot_token_invalid"
    assert "پیش‌فرض" in caught.value.message
    assert control.added == []


@pytest.mark.asyncio
async def test_an_admin_cannot_promote_a_tenant_owned_bot(monkeypatch) -> None:
    """Promoting it would take the bot away from a working organization without saying so."""

    async def fake_validate(platform: str, token: str) -> BotIdentity:
        return _identity()

    monkeypatch.setattr(bot_service, "validate_token", fake_validate)
    control = FakeControl(
        existing=SimpleNamespace(
            id=uuid4(), tenant_id=uuid4(), platform="telegram", status="active"
        )
    )
    with pytest.raises(ApiError) as caught:
        await bot_service.set_default(
            control, platform="telegram", token="123456:abcdefghijkl", label=None, created_by=None
        )
    assert caught.value.code == "messenger_bot_token_invalid"
    assert control.added == []


@pytest.mark.asyncio
async def test_saving_the_default_stores_the_hint_and_never_the_token(monkeypatch) -> None:
    async def fake_validate(platform: str, token: str) -> BotIdentity:
        return _identity("777")

    monkeypatch.setattr(bot_service, "validate_token", fake_validate)
    control = FakeControl()
    bot = await bot_service.set_default(
        control,
        platform="telegram",
        token="123456789:abcdefghijklmnopqrstUVWX",
        label=None,
        created_by=None,
    )
    assert bot.tenant_id is None
    assert bot.external_id == "777"
    assert bot.token_hint == "UVWX"
    assert bot.token_secret == "sealed:123456789:abcdefghijklmnopqrstUVWX"
    view = bot_service.view(bot)
    assert "token_secret" not in view
    assert view["token_hint"] == "UVWX"


@pytest.mark.asyncio
async def test_rotating_the_token_keeps_one_row(monkeypatch) -> None:
    """Re-saving the same bot replaces the secret rather than adding a second default."""

    async def fake_validate(platform: str, token: str) -> BotIdentity:
        return _identity("777")

    monkeypatch.setattr(bot_service, "validate_token", fake_validate)
    existing = SimpleNamespace(
        id=uuid4(),
        tenant_id=None,
        platform="telegram",
        external_id="777",
        token_secret="sealed:old",
        token_hint="old!",
        label="old",
        status="disabled",
    )
    control = FakeControl(existing=existing)
    bot = await bot_service.set_default(
        control, platform="telegram", token="123456:newtoken", label="new", created_by=None
    )
    assert bot is existing
    assert bot.token_secret == "sealed:123456:newtoken"
    assert bot.status == "active"
    assert control.added == []


@pytest.mark.asyncio
async def test_get_default_refuses_a_tenant_owned_row() -> None:
    """Guessing an id must not let an admin handler act on a tenant's bot."""
    control = FakeControl(get_row=SimpleNamespace(id=uuid4(), tenant_id=uuid4()))
    with pytest.raises(ApiError) as caught:
        await bot_service.get_default(control, uuid4())
    assert caught.value.code == "not_found"


@pytest.mark.asyncio
async def test_platforms_read_as_disabled_until_switched_on() -> None:
    control = FakeControl(
        settings=[SimpleNamespace(key="messenger.default.enabled.bale", value="true")]
    )
    flags = await bot_service.enabled_platforms(control)
    assert flags["bale"] is True
    # Absent is disabled: never on by accident.
    assert flags["telegram"] is False
    assert flags["rubika"] is False
    assert set(flags) == {"telegram", "bale", "rubika", "soroush"}


@pytest.mark.asyncio
async def test_the_enable_flag_is_written_through_platform_settings() -> None:
    control = FakeControl()
    await bot_service.set_platform_enabled(control, "rubika", True)
    stored = control.added[0]
    assert stored.key == "messenger.default.enabled.rubika"
    assert stored.value == "true"


@pytest.mark.asyncio
async def test_diagnose_names_a_disabled_platform_without_calling_it(monkeypatch) -> None:
    """Rubika ships off; a diagnosis must say so rather than pretending the token failed."""
    monkeypatch.setattr(bot_service.registry, "is_enabled", lambda platform: False)
    monkeypatch.setattr(bot_service, "unseal", lambda secret: "123:token")
    bot = SimpleNamespace(
        platform="rubika",
        token_secret="sealed:token",
        webhook_secret=None,
        external_id="9",
        status="active",
    )
    result = await bot_service.diagnose(
        bot, platform_enabled=False, public_base_url="https://api.test"
    )
    assert result["platform_available"] is False
    assert result["token"]["ok"] is False
    assert "123:token" not in repr(result)


@pytest.mark.asyncio
async def test_diagnose_reports_the_webhook_and_scrubs_every_secret(monkeypatch) -> None:
    """The provider's message may echo the URL; the browser must not receive the secret or token."""
    token = "123456:abcdefghijkl"
    secret = "hook-s3cret"

    class Adapter:
        async def get_me(self) -> BotIdentity:
            return _identity("42")

        async def get_webhook_info(self) -> dict:
            return {
                "url": "https://api.test/v1/messenger/webhook/bale/42?s=hook-s3cret",
                "pending_update_count": 7,
                "last_error_message": f"cannot reach ?s={secret} with {token}",
                "last_error_date": 1700000000,
            }

    monkeypatch.setattr(bot_service.registry, "build_bot", lambda platform, token: Adapter())
    monkeypatch.setattr(bot_service, "unseal", lambda sealed: token)
    bot = SimpleNamespace(
        platform="bale",
        token_secret="sealed",
        webhook_secret=secret,
        external_id="42",
        status="active",
    )
    result = await bot_service.diagnose(
        bot, platform_enabled=True, public_base_url="https://api.test"
    )
    rendered = repr(result)
    assert secret not in rendered
    assert token not in rendered
    assert result["token"]["ok"] is True
    assert result["webhook"]["ok"] is True
    assert result["webhook"]["pending_update_count"] == 7
    assert result["webhook"]["last_error_date"] == "2023-11-14T22:13:20+00:00"
    assert "***" in result["webhook"]["last_error_message"]


def test_only_platforms_that_ship_are_offerable() -> None:
    """Eitaa stays out of the admin page: a route or a toggle for a platform with no adapter is a
    promise the code cannot keep."""
    from app.services.messenger import registry

    assert "eitaa" not in registry.PLATFORM_ORDER
    assert "eitaa" not in registry.PLATFORMS
