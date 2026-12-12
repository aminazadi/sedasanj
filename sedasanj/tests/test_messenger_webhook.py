"""The inbound webhook: who may be answered, and what a stranger gets.

The interesting properties here are all refusals, because the route is the only place in the
platform an unauthenticated stranger can reach. What the tests pin down:

- a bad secret is 401, the one non-2xx the contract allows;
- an unknown or disabled bot is 200, never 404, so the route does not confirm which bots exist;
- a duplicate `update_id` is 200 and stages nothing a second time;
- an unlinked chat gets the pairing instruction and never reaches the assistant queue;
- `/start <code>` redeems in a conditional update and the confirmation lands after the commit;
- a group chat is refused a link, because one person per chat is what keeps history isolated;
- the secret is never written to a log record.

Sessions are fakes, as in `test_messenger_pairing`: the behaviour under test is the ordering and
the guards, not SQLAlchemy's plumbing.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.logging import JsonFormatter
from app.services.messenger import bots as bot_service
from app.services.messenger import ingress, onboarding
from app.services.messenger import links as link_service


class _Rows:
    def __init__(self, rows):
        self._rows = list(rows)

    def scalars(self):
        return self

    def all(self):
        return list(self._rows)

    def scalar_one_or_none(self):
        return self._rows[0] if self._rows else None

    def one_or_none(self):
        return self._rows[0] if self._rows else None

    def __iter__(self):
        return iter(self._rows)


class FakeControl:
    """Answers by statement shape, and remembers what was staged.

    `messenger_bots` and `messenger_links` reads are the two lookups the ingress makes before any
    handler runs; `messenger_updates` reads answer the ledger lookup after a claim.
    """

    def __init__(self, *, bot=None, link=None, claim=None, pair=None, settings_row=None):
        self.bot = bot
        self.link = link
        self.claim = claim
        self.pair = pair
        # The onboarding helper reads one `platform_settings` row by primary key.
        self.settings_row = settings_row
        self.added: list[object] = []
        self.staged: list[dict] = []
        self.updates: list[object] = []
        self.claimed_rows: list[object] = []

    async def get(self, model, key):
        if model is ingress.MessengerBot:
            return self.bot
        if getattr(model, "__tablename__", "") == "platform_settings":
            return self.settings_row
        return None

    async def execute(self, statement):
        sql = str(statement)
        if "INSERT INTO messenger_updates" in sql:
            self.claimed_rows.append(object())
            row = SimpleNamespace(id=uuid4(), received_at=datetime.now(UTC))
            return _Rows([row] if self.claim is not False else [])
        if "UPDATE messenger_updates" in sql:
            return _Rows([])
        if "FROM messenger_bots" in sql:
            return _Rows([self.bot] if self.bot else [])
        if "FROM messenger_links" in sql:
            return _Rows([self.link] if self.link else [])
        if "FROM messenger_pair_codes" in sql:
            return _Rows([self.pair] if self.pair else [])
        if "FROM platform_settings" in sql:
            return _Rows([])
        return _Rows([])

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        for row in self.added:
            if getattr(row, "id", None) is None:
                row.id = uuid4()


def _bot(**overrides):
    values = {
        "id": uuid4(),
        "tenant_id": uuid4(),
        "platform": "telegram",
        "external_id": "42",
        "status": "active",
        "webhook_secret": "correct-secret",
        "token_secret": "sealed:token",
        "label": "seda_bot",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _link(**overrides):
    values = {
        "id": uuid4(),
        "tenant_id": uuid4(),
        "user_id": uuid4(),
        "platform": "telegram",
        "chat_id": "1001",
        "chat_type": "private",
        "status": "linked",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _telegram_payload(text: str, *, chat_type: str = "private") -> dict:
    return {
        "update_id": 777,
        "message": {
            "message_id": 9,
            "from": {"id": 5, "first_name": "Manager"},
            "chat": {"id": 1001, "type": chat_type},
            "text": text,
        },
    }


@pytest.fixture(autouse=True)
def _patches(monkeypatch):
    """Sealing, the outbox and the send call, replaced — the adapter itself is real.

    Keeping the real `TelegramBot` is what makes these tests worth having: `normalize_update` is
    exercised against the documented wire shape, so a fixture that drifts from Telegram's real
    `Update` fails here instead of in the lab. Only `send_text` is stubbed, because that is the
    one method that would reach the network.
    """
    monkeypatch.setattr(ingress.bot_service, "unseal", lambda secret: "123:token")

    sent: list[tuple[str, str]] = []
    real_build = ingress.registry.build_bot

    def build(platform, token):
        adapter = real_build(platform, token)
        if adapter is None:
            return None

        async def send_text(chat_id, text):
            sent.append((chat_id, text))
            return SimpleNamespace(ok=True, reason="ok", message_id="1")

        adapter.send_text = send_text  # type: ignore[method-assign]
        return adapter

    monkeypatch.setattr(ingress.registry, "build_bot", build)
    monkeypatch.setattr(ingress.outbox, "stage", _fake_stage)
    return sent


async def _fake_stage(session, *, tenant_id, queue_name, function_name, payload, **kwargs):
    session.staged.append(
        {"tenant_id": tenant_id, "queue": queue_name, "function": function_name, "payload": payload}
    )
    return uuid4()


def _scope(session):
    class _Ctx:
        async def __aenter__(self):
            return session

        async def __aexit__(self, *exc):
            return False

    return lambda *a, **k: _Ctx()


@pytest.fixture
def sent(_patches):
    return _patches


def _use(monkeypatch, control, *, blobs=None):
    monkeypatch.setattr(ingress, "control_session_scope", _scope(control))

    class _Tenant:
        # The assistant job is staged in the tenant's own database after the commit, so the
        # tenant session records it. It shares the control fake's list so every existing
        # "nothing was staged" assertion keeps meaning what it says.
        staged = control.staged

        async def get(self, model, key):
            return SimpleNamespace(name="شرکت نمونه")

    monkeypatch.setattr(ingress, "session_scope", _scope(_Tenant()))
    if blobs is not None:
        blobs["control"] = control


@pytest.mark.asyncio
async def test_a_bad_secret_is_the_one_401(monkeypatch) -> None:
    """Everything else answers 200; this one must be loud so a misconfiguration is visible."""
    control = FakeControl(bot=_bot())
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="wrong",
        payload=_telegram_payload("hi"),
    )
    assert outcome.status_code == 401
    assert outcome.content["code"] == "messenger_webhook_secret_invalid"
    # Nothing was claimed, so a forged request cannot occupy an update id.
    assert control.claimed_rows == []


@pytest.mark.asyncio
async def test_an_unknown_bot_is_200_and_claims_nothing(monkeypatch) -> None:
    """A 404 would tell a stranger which bots exist, and the platform would retry it forever."""
    control = FakeControl(bot=None)
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram", bot_key="999", presented_secret="x", payload=_telegram_payload("hi")
    )
    assert outcome.status_code == 200
    assert outcome.status == "ignored"
    assert control.claimed_rows == []


@pytest.mark.asyncio
async def test_a_disabled_bot_is_ignored_without_a_write(monkeypatch) -> None:
    control = FakeControl(bot=_bot(status="disabled"))
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("hi"),
    )
    assert outcome.status_code == 200
    assert outcome.status == "ignored"
    assert control.claimed_rows == []


@pytest.mark.asyncio
async def test_a_bot_with_no_registered_webhook_refuses_everything(monkeypatch) -> None:
    """No stored secret means no verified registration, so no caller can be the platform."""
    control = FakeControl(bot=_bot(webhook_secret=None))
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="anything",
        payload=_telegram_payload("hi"),
    )
    assert outcome.status_code == 401


@pytest.mark.asyncio
async def test_a_duplicate_update_is_answered_and_stages_nothing(monkeypatch) -> None:
    """The platform redelivers until it sees 200; the second copy must not run a second turn."""
    control = FakeControl(bot=_bot(), link=_link(), claim=False)
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("سؤال تکراری"),
    )
    assert outcome.status_code == 200
    assert outcome.status == "duplicate"
    assert control.staged == []


@pytest.mark.asyncio
async def test_a_linked_chat_is_queued_for_the_assistant(monkeypatch) -> None:
    link = _link()
    control = FakeControl(bot=_bot(), link=link)
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("چند تماس امروز داشتیم؟"),
    )
    assert outcome.status == "queued"
    assert len(control.staged) == 1
    staged = control.staged[0]
    assert staged["function"] == "run_messenger_assistant"
    assert staged["tenant_id"] == link.tenant_id
    # The job carries the link's user, never the sender id the message claims.
    assert staged["payload"]["user_id"] == str(link.user_id)
    assert staged["payload"]["text"] == "چند تماس امروز داشتیم؟"


@pytest.mark.asyncio
async def test_the_assistant_job_is_staged_in_the_tenant_database(monkeypatch) -> None:
    """A tenant job's outbox row must live where the dispatcher scans for that tenant.

    With `TENANT_DATABASES_ENABLED` the control-plane sweep skips rows of tenants that have their
    own database, so staging this in the webhook's control session would strand it forever.
    """
    seen: list[object] = []
    tenant_session = SimpleNamespace()

    class _Scope:
        def __init__(self, tenant_id):
            self._tenant_id = tenant_id

        async def __aenter__(self):
            seen.append(self._tenant_id)
            return tenant_session

        async def __aexit__(self, *exc):
            return False

    async def stage(session, **kwargs):
        seen.append(session)
        return uuid4()

    monkeypatch.setattr(ingress, "session_scope", lambda tenant_id, **k: _Scope(tenant_id))
    monkeypatch.setattr(ingress.outbox, "stage", stage)
    tenant_id = uuid4()
    job = ingress._PendingJob(
        tenant_id=tenant_id,
        queue_name="q:llm",
        function_name="run_messenger_assistant",
        payload={"text": "سلام"},
    )

    assert await ingress._stage_after_commit(job) is True
    assert seen == [tenant_id, tenant_session]


@pytest.mark.asyncio
async def test_a_staging_failure_is_told_to_the_chat_and_settles_the_ledger(
    monkeypatch, sent
) -> None:
    """The webhook already answered 200; the chat is the only place that can hear about this."""
    control = FakeControl(bot=_bot(), link=_link())
    _use(monkeypatch, control)

    async def broken_stage(session, **kwargs):
        raise RuntimeError("tenant database unavailable")

    monkeypatch.setattr(ingress.outbox, "stage", broken_stage)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("چند تماس امروز داشتیم؟"),
    )

    assert outcome.status == "failed"
    assert len(sent) == 1
    assert "دوباره بفرستید" in sent[0][1]


@pytest.mark.asyncio
async def test_an_unlinked_chat_is_told_how_to_pair_and_never_queued(monkeypatch, sent) -> None:
    control = FakeControl(bot=_bot(), link=None)
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("سلام"),
    )
    assert outcome.status == "ignored"
    assert control.staged == []
    assert len(sent) == 1
    assert "کد اتصال" in sent[0][1]
    assert "هوشیار" not in sent[0][1]


@pytest.mark.asyncio
async def test_start_redeems_the_code_and_confirms_after_the_commit(monkeypatch, sent) -> None:
    """The reply goes out after the commit, so a slow platform cannot hold a DB transaction."""
    tenant_id = uuid4()
    pair = SimpleNamespace(tenant_id=tenant_id, user_id=uuid4(), platform="telegram", bot_id=None)
    control = FakeControl(bot=_bot(), link=None, pair=pair)
    _use(monkeypatch, control)
    redeemed: list[dict] = []

    async def fake_redeem(session, **kwargs):
        redeemed.append(kwargs)
        return pair

    monkeypatch.setattr(link_service, "redeem", fake_redeem)
    monkeypatch.setattr(link_service, "find_link", _no_link)

    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("/start ABCDEFGH"),
    )
    assert outcome.status == "answered"
    assert redeemed[0]["raw_code"] == "ABCDEFGH"
    assert redeemed[0]["chat_type"] == "private"
    assert sent and "شرکت نمونه" in sent[0][1]


@pytest.mark.asyncio
async def test_start_in_a_group_is_refused(monkeypatch, sent) -> None:
    """One chat serves one person: a group would leak one member's history to the others."""
    control = FakeControl(bot=_bot(), link=None)
    _use(monkeypatch, control)
    redeemed: list[dict] = []

    async def fake_redeem(session, **kwargs):
        redeemed.append(kwargs)
        raise AssertionError("a group must not reach redemption")

    monkeypatch.setattr(link_service, "redeem", fake_redeem)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("/start ABCDEFGH", chat_type="group"),
    )
    assert outcome.status == "ignored"
    assert redeemed == []
    assert sent and "خصوصی" in sent[0][1]


@pytest.mark.asyncio
async def test_start_without_a_code_greets_and_asks_for_the_code(monkeypatch, sent) -> None:
    """The welcome is the whole instruction: say who answers, ask for the code, stop."""
    control = FakeControl(bot=_bot(), link=None)
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("/start"),
    )
    assert outcome.status == "ignored"
    text = sent[0][1]
    assert "هوشیار" in text
    assert "کد اتصال" in text
    # The welcome no longer repeats the "not linked" paragraph underneath it.
    assert "به هیچ سازمانی" not in text
    assert "راهنمای اتصال" not in text


@pytest.mark.asyncio
async def test_the_tutorial_link_appears_only_when_the_admin_set_one(monkeypatch, sent) -> None:
    row = SimpleNamespace(
        key=onboarding.TUTORIAL_URL_KEY, value="https://example.com/help/messenger"
    )
    control = FakeControl(bot=_bot(), link=None, settings_row=row)
    _use(monkeypatch, control)
    await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("/start"),
    )
    assert "https://example.com/help/messenger" in sent[0][1]


@pytest.mark.asyncio
async def test_a_bare_code_from_an_unlinked_chat_is_redeemed(monkeypatch, sent) -> None:
    """The panel says "send the code"; most users send exactly that, without `/start`."""
    tenant_id = uuid4()
    pair = SimpleNamespace(tenant_id=tenant_id, user_id=uuid4(), platform="telegram", bot_id=None)
    control = FakeControl(bot=_bot(), link=None, pair=pair)
    _use(monkeypatch, control)
    redeemed: list[dict] = []

    async def fake_redeem(session, **kwargs):
        redeemed.append(kwargs)
        return pair

    monkeypatch.setattr(link_service, "redeem", fake_redeem)
    monkeypatch.setattr(link_service, "find_link", _no_link)

    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("  abcd-efgh "),
    )
    assert outcome.status == "answered"
    assert redeemed[0]["raw_code"] == "ABCDEFGH"
    assert sent and "شرکت نمونه" in sent[0][1]


@pytest.mark.asyncio
async def test_a_wrong_code_is_answered_not_raised(monkeypatch, sent) -> None:
    from app.errors import ApiError

    control = FakeControl(bot=_bot(), link=None)
    _use(monkeypatch, control)

    async def fake_redeem(session, **kwargs):
        raise ApiError("messenger_pairing_invalid", "invalid")

    monkeypatch.setattr(link_service, "redeem", fake_redeem)
    monkeypatch.setattr(link_service, "find_link", _no_link)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("/start ZZZZZZZZ"),
    )
    assert outcome.status_code == 200
    assert outcome.status == "ignored"
    assert sent and "کد اتصال" in sent[0][1]


@pytest.mark.asyncio
async def test_a_default_bot_is_silent_until_its_platform_is_switched_on(monkeypatch) -> None:
    """The admin's platform flag is a deployment-wide off switch, and inbound traffic obeys it."""
    control = FakeControl(bot=_bot(tenant_id=None), link=_link())
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload=_telegram_payload("hi"),
    )
    assert outcome.status == "ignored"
    assert control.staged == []


@pytest.mark.asyncio
async def test_a_malformed_update_is_200_and_claims_nothing(monkeypatch) -> None:
    control = FakeControl(bot=_bot(), link=_link())
    _use(monkeypatch, control)
    outcome = await ingress.receive(
        platform="telegram",
        bot_key="42",
        presented_secret="correct-secret",
        payload={"not": "an update"},
    )
    assert outcome.status_code == 200
    assert outcome.status == "ignored"
    assert control.claimed_rows == []


def test_telegram_ignores_the_query_secret() -> None:
    """The header is required where it exists; a query value is a fallback only for the others."""
    presented = ingress.presented_secret("telegram", header=None, query="correct-secret")
    assert presented is None
    for platform in ("bale", "rubika", "soroush"):
        assert (
            ingress.presented_secret(platform, header=None, query="correct-secret")
            == "correct-secret"
        )
    # And the header always wins when both arrive.
    assert (
        ingress.presented_secret("rubika", header="from-header", query="from-query")
        == "from-header"
    )


class _RecordingAdapter:
    def __init__(self) -> None:
        self.url: str | None = None
        self.secret: str | None = None

    async def set_webhook(self, url: str, secret: str | None) -> None:
        self.url = url
        self.secret = secret


@pytest.mark.asyncio
async def test_telegram_webhook_keeps_the_secret_out_of_the_url(monkeypatch) -> None:
    adapter = _RecordingAdapter()
    monkeypatch.setattr(bot_service, "adapter_for", lambda *_: adapter)
    monkeypatch.setattr(bot_service, "unseal", lambda _: "token")
    bot = SimpleNamespace(platform="telegram", external_id="42", token_secret="sealed")

    path = await bot_service.set_webhook(bot, "https://panel.example/", "s3cr3t")

    assert path == "/v1/messenger/webhook/telegram/42"
    assert adapter.url == "https://panel.example/v1/messenger/webhook/telegram/42"
    assert adapter.secret == "s3cr3t"


@pytest.mark.asyncio
@pytest.mark.parametrize("platform", ["bale", "rubika", "soroush"])
async def test_header_free_webhooks_carry_the_secret_in_the_url(monkeypatch, platform: str) -> None:
    adapter = _RecordingAdapter()
    monkeypatch.setattr(bot_service, "adapter_for", lambda *_: adapter)
    monkeypatch.setattr(bot_service, "unseal", lambda _: "token")
    bot = SimpleNamespace(platform=platform, external_id="42", token_secret="sealed")

    path = await bot_service.set_webhook(bot, "https://panel.example/", "s3cr3t+/=")

    assert path == f"/v1/messenger/webhook/{platform}/42"
    assert adapter.url == (
        f"https://panel.example/v1/messenger/webhook/{platform}/42?s=s3cr3t%2B%2F%3D"
    )
    # The platform documents no secret_token; sending one would be an unsupported field.
    assert adapter.secret is None


def test_the_secret_never_reaches_a_log_record(monkeypatch, caplog) -> None:
    """`verify_secret` must not log the compared value; access-line redaction is tested below."""
    bot = _bot()
    with caplog.at_level(logging.DEBUG):
        assert ingress.verify_secret(bot, "correct-secret") is True
        assert ingress.verify_secret(bot, "wrong-secret") is False
    assert "correct-secret" not in caplog.text
    assert "wrong-secret" not in caplog.text


def test_an_access_log_line_redacts_the_query_secret() -> None:
    """Uvicorn logs the full request line, including the query string used by Bale/Rubika."""
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s - "%s %s HTTP/%s" %s',
        args=(
            "1.2.3.4",
            "POST",
            "/v1/messenger/webhook/bale/1970650508?s=correct-secret",
            "1.1",
            401,
        ),
        exc_info=None,
    )

    rendered = JsonFormatter("api").format(record)

    assert "correct-secret" not in rendered
    assert "?[redacted]" in rendered


def test_commands_are_parsed_without_burning_a_guess() -> None:
    assert ingress.parse_command("/start ABCDEFGH") == ("/start", "ABCDEFGH")
    assert ingress.parse_command("/start\nABCDEFGH") == ("/start", "ABCDEFGH")
    # A hyphen from a copy-paste is normalized the same way redemption normalizes it.
    assert ingress.parse_command("/start abcd-efgh") == ("/start", "ABCDEFGH")
    assert ingress.parse_command("کد ABCDEFGH") == ("/start", "ABCDEFGH")
    assert ingress.parse_command("/HELP") == ("/help", None)
    assert ingress.parse_command("سلام") == ("", None)
    assert ingress.parse_command(None) == ("", None)


def test_the_command_may_come_after_the_code() -> None:
    """A user copying a code from the panel often pastes it first and types the command after."""
    assert ingress.parse_command("ABCDEFGH /start") == ("/start", "ABCDEFGH")
    assert ingress.parse_command("ABCDEFGH کد") == ("/start", "ABCDEFGH")


def test_telegram_bot_suffix_and_invisible_marks_do_not_hide_the_command() -> None:
    """Telegram sends `/start@BotName`; Bale wraps mixed-direction text in direction controls."""
    assert ingress.parse_command("/start@SedaSanjBot ABCDEFGH") == ("/start", "ABCDEFGH")
    assert ingress.parse_command("‏/start\nABCDEFGH") == ("/start", "ABCDEFGH")
    assert ingress.parse_command("‏/start") == ("/start", None)


def test_persian_digits_in_a_code_are_read_as_latin() -> None:
    """A code retyped on a Persian keyboard carries ۲-۹, which is not the pairing alphabet."""
    assert ingress.parse_command("/start AB۲CDE۳۴") == ("/start", "AB2CDE34")
    assert ingress.bare_pairing_code("AB۲CDE۳۴") == "AB2CDE34"


def test_a_bare_code_is_only_a_pairing_attempt_when_it_is_the_whole_message() -> None:
    assert ingress.bare_pairing_code("ABCDEFGH") == "ABCDEFGH"
    assert ingress.bare_pairing_code("  ABCDEFGH  ") == "ABCDEFGH"
    assert ingress.bare_pairing_code("ABCDEFGH /start") is None
    assert ingress.bare_pairing_code("سلام ABCDEFGH") is None
    assert ingress.bare_pairing_code("hello there") is None


async def _no_link(*args, **kwargs):
    return None
