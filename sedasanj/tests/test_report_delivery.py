"""Report delivery: what gets staged for a run, and what one send attempt does to its row.

Two properties are worth more than any coverage number here:

- **A retryable failure never stages a digest.** Otherwise a report that fails twice and then
  succeeds has told the manager it failed three times.
- **A timeout is never retried.** Telegram and Bale accept no idempotency key; a retry after a read
  timeout can deliver the same PDF twice, so that row ends `failed` and the detail says the state
  is unknown.

The send path is exercised through `deliver_one`'s seam (`_deliver_one` returns the outcome), with
the platform, the storage and the bot token faked — no network, no database.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.services import report_delivery, report_share
from app.services.messenger.base import SendResult
from app.services.report_delivery_config import DeliveryConfig

# --------------------------------------------------------------------------------- the config


def test_an_empty_delivery_column_is_off() -> None:
    config = DeliveryConfig.parse({})
    assert not config.active
    assert not config.wants_success()
    assert not config.wants_failure()


def test_an_unreadable_delivery_column_is_off_not_an_error() -> None:
    # A report saved by an older version must still generate; it simply delivers nothing.
    assert not DeliveryConfig.parse({"channels": "nonsense"}).active
    assert not DeliveryConfig.parse({"channels": [{"kind": "chat", "platform": "eitaa"}]}).active


def test_channels_are_deduped_and_formats_keep_their_order() -> None:
    link = str(uuid4())
    config = DeliveryConfig.model_validate(
        {
            "channels": [
                {"kind": "link", "link_id": link},
                {"kind": "link", "link_id": link},
                {"kind": "role", "platform": "bale", "role": "org_admin"},
            ],
            "formats": ["markdown", "pdf", "pdf"],
            "send_on": "both",
        }
    )
    assert len(config.channels) == 2
    assert config.formats == ["markdown", "pdf"]


def test_a_raw_chat_id_is_not_an_accepted_channel() -> None:
    """The panel never receives a raw chat id, so a config must never carry one either."""
    with pytest.raises(ValueError):
        DeliveryConfig.model_validate(
            {
                "channels": [{"kind": "chat", "platform": "telegram", "chat_id": "-100"}],
                "formats": ["pdf"],
            }
        )


def test_a_channel_without_a_format_is_rejected() -> None:
    with pytest.raises(ValueError, match="must also name a format"):
        DeliveryConfig.model_validate(
            {"channels": [{"kind": "role", "platform": "telegram", "role": "viewer"}]}
        )


def test_send_on_selects_which_outcome_is_delivered() -> None:
    base = {
        "channels": [{"kind": "role", "platform": "telegram", "role": "org_admin"}],
        "formats": ["pdf"],
    }
    success_only = DeliveryConfig.model_validate({**base, "send_on": "success"})
    assert success_only.wants_success() and not success_only.wants_failure()
    error_only = DeliveryConfig.model_validate({**base, "send_on": "error"})
    assert error_only.wants_failure() and not error_only.wants_success()
    digest_off = DeliveryConfig.model_validate(
        {**base, "send_on": "both", "digest_on_failure": False}
    )
    assert digest_off.wants_success() and not digest_off.wants_failure()


# ------------------------------------------------------------------------------- the backoff


def _row(**overrides):
    values = {
        "id": uuid4(),
        "tenant_id": uuid4(),
        "run_id": uuid4(),
        "attempts": 0,
        "status": "failed",
        "error_code": "messenger_send_failed",
        "next_attempt_at": None,
        # Columns the send path reads and writes back. A fake without them would hide the very
        # hand-off the Rubika retry depends on.
        "file_id": None,
        "provider_message_id": None,
        # The send path labels its metrics by platform, and health books against `target.bot.id`.
        "platform": "telegram",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.mark.asyncio
async def test_a_retryable_failure_backs_off_by_five_times_three(monkeypatch) -> None:
    staged: list[dict] = []

    async def stage(_session, **kwargs):
        staged.append(kwargs)

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    now = datetime(2026, 11, 29, 12, tzinfo=UTC)
    row = _row(attempts=1)
    assert await report_delivery.stage_retry(None, row, now=now) is True
    assert row.status == "pending"
    assert row.next_attempt_at == now + timedelta(minutes=5)
    row.attempts = 2
    assert await report_delivery.stage_retry(None, row, now=now) is True
    assert row.next_attempt_at == now + timedelta(minutes=15)
    assert len(staged) == 2


@pytest.mark.asyncio
async def test_the_last_attempt_retires_the_row(monkeypatch) -> None:
    async def stage(*_args, **_kwargs):
        raise AssertionError("a row on its last attempt must not be queued")

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    # `attempts` was incremented by the claim before the send, so MAX here means "the third try
    # just failed" — there is no fourth.
    row = _row(attempts=report_delivery.MAX_ATTEMPTS)
    assert await report_delivery.stage_retry(None, row) is False
    assert row.status == "failed"
    assert row.next_attempt_at is None


@pytest.mark.asyncio
async def test_a_timeout_is_terminal_even_on_the_first_attempt(monkeypatch) -> None:
    """The retry that would deliver the report twice is the one this forbids."""

    async def stage(*_args, **_kwargs):
        raise AssertionError("a send timeout must never be queued")

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    row = _row(error_code="messenger_send_timeout")
    assert await report_delivery.stage_retry(None, row) is False
    assert row.status == "failed"


# ------------------------------------------------------------------------------- the renderers


def test_the_xlsx_sheet_is_rtl_and_keeps_the_report_tables():
    """The accountant's copy: RTL reading order, but the markdown tables become real cells."""
    from io import BytesIO

    from openpyxl import load_workbook

    from app.services import report_export

    content = "## خلاصه\n\nسه تماس بررسی شد.\n\n| موضوع | تعداد |\n| --- | --- |\n| نارضایتی | 2 |"
    data = report_export.xlsx(title="گزارش هفتگی", window="۱ تا ۷ آذر", content=content)
    sheet = load_workbook(BytesIO(data)).active
    assert sheet.sheet_view.rightToLeft is True
    assert sheet["A1"].value == "گزارش هفتگی"
    flat = [str(cell.value or "") for row in sheet.iter_rows() for cell in row]
    assert "نارضایتی" in flat and "2" in flat


def test_markdown_text_flattens_tables_and_appends_the_report_link():
    """`markdown` is a chat message, not an attachment: no pipes, no markers, a tacked URL."""
    from app.services import report_export

    body = report_export.text(
        title="گزارش هفتگی",
        window="۱ تا ۷ آذر",
        content="## خلاصه\n\n| موضوع | تعداد |\n| --- | --- |\n| نارضایتی | 2 |",
        report_url="https://panel.test/report#r-test",
    )
    assert body.startswith("گزارش هفتگی\n۱ تا ۷ آذر")
    assert "|" not in body and "##" not in body
    assert "نارضایتی" in body
    assert body.endswith("https://panel.test/report#r-test")


def test_a_filename_has_no_character_a_platform_rejects():
    from app.services import report_export

    name = report_export.filename('گزارش/هفتگی: "نهایی"', uuid4(), "pdf")
    assert not set(name) & set('\\/:*?"<>|')
    assert name.endswith(".pdf")


# --------------------------------------------------------------------------------- the sending


def _run():
    now = datetime(2026, 11, 29, 12, tzinfo=UTC)
    return SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        report_id=uuid4(),
        name="گزارش روزانه",
        title=None,
        status="succeeded",
        from_date=now - timedelta(days=1),
        to_date=now,
        timezone="Asia/Tehran",
        content="# گزارش روزانه\n\nسه تماس پاسخ داده شد.",
        charts=[],
    )


def _target():
    return SimpleNamespace(
        link=SimpleNamespace(chat_id="1001", platform="telegram"),
        bot=SimpleNamespace(id=uuid4(), platform="telegram", external_id="42"),
        token="123:token",
        capabilities=SimpleNamespace(summary_text_chars=3800),
    )


@pytest.mark.asyncio
async def test_a_sent_markdown_report_records_its_time_and_clears_the_error(monkeypatch) -> None:
    async def open_link(control_link_id):
        assert control_link_id is not None
        return _target()

    run = _run()
    run.content = "# گزارش روزانه\n\nنویسهٔ `#` و علامت `*` حفظ می‌شوند.\n\n" + (
        "این جمله در متن اصلی گزارش آمده است. " * 300
    )

    async def deliver(_target, parts):
        assert len(parts) == 1
        assert len(parts[0]) <= 3800
        assert parts[0].startswith("گزارش روزانه")
        assert "نویسهٔ # و علامت * حفظ می‌شوند." in parts[0]
        assert parts[-1].endswith(report_share.url(run.tenant_id, run.id))
        return True, "ok"

    monkeypatch.setattr(report_delivery.messenger_ingress, "open_chat_by_link", open_link)
    monkeypatch.setattr(report_delivery.messenger_ingress, "deliver", deliver)

    row = _row(
        format="markdown",
        destination={"control_link_id": str(uuid4())},
        error_code="messenger_send_failed",
        error_detail="old",
    )
    await report_delivery._deliver_one(row, run)
    assert row.status == "sent"
    assert row.sent_at is not None
    assert row.error_code is None and row.error_detail is None
    assert row.next_attempt_at is None


@pytest.mark.asyncio
async def test_a_document_send_keeps_the_platform_file_id(monkeypatch) -> None:
    async def open_link(_control_link_id):
        return _target()

    async def render(_run, fmt):
        assert fmt == "pdf"
        return b"%PDF-1.4 fake"

    run = _run()
    seen: dict[str, str | None] = {}

    async def deliver_file(_target, file, *, file_id=None, caption=None):
        assert file.filename.endswith(".pdf")
        assert caption.endswith(report_share.url(run.tenant_id, run.id))
        seen["file_id"] = file_id
        return SendResult(True, "ok", message_id="555", file_id="rubika-file")

    monkeypatch.setattr(report_delivery.messenger_ingress, "open_chat_by_link", open_link)
    monkeypatch.setattr(report_delivery, "_render_once", render)
    monkeypatch.setattr(report_delivery.messenger_ingress, "deliver_file", deliver_file)

    row = _row(format="pdf", destination={"control_link_id": str(uuid4())})
    await report_delivery._deliver_one(row, run)
    assert row.status == "sent"
    assert row.provider_message_id == "555"
    assert row.file_id == "rubika-file"
    # A first attempt has no id to reuse; the upload happens inside the send.
    assert seen["file_id"] is None


@pytest.mark.asyncio
async def test_a_retry_hands_the_cached_file_id_back_to_the_adapter(monkeypatch) -> None:
    """The id on the row is the whole point of caching the upload: a retry must not re-upload."""

    async def open_link(_control_link_id):
        return _target()

    async def render(_run, _fmt):
        return b"%PDF-1.4 fake"

    seen: dict[str, str | None] = {}

    async def deliver_file(_target, _file, *, file_id=None, caption=None):
        seen["file_id"] = file_id
        return SendResult(True, "ok", message_id="556", file_id=file_id)

    monkeypatch.setattr(report_delivery.messenger_ingress, "open_chat_by_link", open_link)
    monkeypatch.setattr(report_delivery, "_render_once", render)
    monkeypatch.setattr(report_delivery.messenger_ingress, "deliver_file", deliver_file)

    row = _row(format="pdf", destination={"control_link_id": str(uuid4())}, file_id="F-9")
    await report_delivery._deliver_one(row, _run())
    assert seen["file_id"] == "F-9"
    assert row.status == "sent"
    assert row.file_id == "F-9"


@pytest.mark.asyncio
async def test_a_revoked_link_fails_without_retrying(monkeypatch) -> None:
    """An unlinked chat is a permanent state, not a transient one."""

    async def gone(_control_link_id):
        return None

    monkeypatch.setattr(report_delivery.messenger_ingress, "open_chat_by_link", gone)
    row = _row(format="pdf", destination={"control_link_id": str(uuid4())})
    await report_delivery._deliver_one(row, _run())
    assert row.status == "failed"
    assert row.error_code == "messenger_not_linked"
    assert row.next_attempt_at is None


@pytest.mark.asyncio
async def test_a_transient_failure_leaves_the_row_retryable(monkeypatch) -> None:
    async def open_link(_control_link_id):
        return _target()

    async def render(_run, _fmt):
        return b"bytes"

    async def deliver_file(_target, _file, *, file_id=None, caption=None):
        return SendResult(False, "provider_unreachable")

    monkeypatch.setattr(report_delivery.messenger_ingress, "open_chat_by_link", open_link)
    monkeypatch.setattr(report_delivery, "_render_once", render)
    monkeypatch.setattr(report_delivery.messenger_ingress, "deliver_file", deliver_file)

    row = _row(format="pdf", destination={"control_link_id": str(uuid4())}, status="sending")
    await report_delivery._deliver_one(row, _run())
    assert row.status == "sending"  # the caller decides: `deliver_one` turns it into pending
    assert row.error_code == "messenger_provider_unreachable"
    assert row.error_detail and "تلاش" in row.error_detail


@pytest.mark.asyncio
async def test_a_staging_error_does_not_fail_the_run(monkeypatch) -> None:
    """The report is already saved; a delivery problem belongs in the ledger, not a retry."""

    class _BrokenSession:
        async def execute(self, _statement):
            raise RuntimeError("database went away")

    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), report_id=uuid4())
    assert await report_delivery.stage_for_run(_BrokenSession(), run, "success") == 0


# ---------------------------------------------------------------------------------- staging


class _StagingSession:
    """Answers the three queries `stage_for_run` makes, and records the rows it inserts.

    `on_conflict_do_nothing` is not emulated: the insert is claimed by its `(run, platform, chat,
    format)` key here, which is what the unique index does in the database.
    """

    def __init__(self, report, chat_links=(), role_links=()):
        self.report = report
        self.chat_links = list(chat_links)
        self.role_links = list(role_links)
        self.inserted: dict[tuple, SimpleNamespace] = {}
        self.statements: list[str] = []

    async def execute(self, statement):
        sql = str(statement)
        self.statements.append(sql)
        if "FROM scheduled_reports" in sql:
            return _Result(self.report)
        if sql.startswith("INSERT INTO scheduled_report_deliveries"):
            params = statement.compile().params
            key = (params["run_id"], params["platform"], params["chat_id"], params["format"])
            if key in self.inserted:
                return _Result(None)
            row = SimpleNamespace(
                id=uuid4(),
                run_id=key[0],
                platform=key[1],
                chat_id=key[2],
                format=key[3],
                next_attempt_at=None,
            )
            self.inserted[key] = row
            return _Result(row.id)
        if "FROM messenger_chat_links" in sql:
            if "users" in sql.lower():
                return _Scalars(self.role_links)
            # Link channels are resolved by control link id, so the statement filters on
            # `control_link_id IN (...)`. The compiled params hold that list either bare or
            # postcompiled, so accept both shapes.
            named: set[UUID] = set()
            for value in statement.compile().params.values():
                candidates = value if isinstance(value, (list, tuple, set)) else [value]
                for candidate in candidates:
                    try:
                        named.add(UUID(str(candidate)))
                    except ValueError:
                        continue
            return _Scalars([row for row in self.chat_links if row.control_link_id in named])
        raise AssertionError(sql)

    async def get(self, model, key):
        if model is not report_delivery.ScheduledReportDelivery:
            return None
        return next((row for row in self.inserted.values() if row.id == key), None)


class _Result:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class _Scalars:
    def __init__(self, rows):
        self._rows = list(rows)

    def scalars(self):
        return self

    def __iter__(self):
        return iter(self._rows)

    def all(self):
        return self._rows


def _link(platform_name="telegram", chat_id="-100", chat_type="group", title="مدیران"):
    return SimpleNamespace(
        id=uuid4(),
        platform=platform_name,
        chat_id=chat_id,
        chat_type=chat_type,
        title=title,
        control_link_id=uuid4(),
        linked_at=datetime(2026, 11, 29, 10, tzinfo=UTC),
    )


def _report(delivery):
    return SimpleNamespace(id=uuid4(), delivery=delivery)


@pytest.mark.asyncio
async def test_two_formats_on_one_chat_stage_two_rows_and_one_queued_job_each(monkeypatch):
    staged: list[dict] = []

    async def stage(_session, **kwargs):
        staged.append(kwargs)

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    link = _link()
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "link", "link_id": str(link.control_link_id)}],
                "formats": ["pdf", "markdown"],
            }
        ),
        chat_links=[link],
    )
    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), report_id=uuid4())
    assert await report_delivery.stage_for_run(session, run, "success") == 2
    assert {row.format for row in session.inserted.values()} == {"pdf", "markdown"}
    assert len(staged) == 2
    assert {item["function_name"] for item in staged} == {"deliver_report_message"}


@pytest.mark.asyncio
async def test_restaging_the_same_run_is_a_no_op(monkeypatch):
    """The unique index is the claim: a worker retry must not queue a second send."""
    staged: list[dict] = []

    async def stage(_session, **kwargs):
        staged.append(kwargs)

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    link = _link()
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "link", "link_id": str(link.control_link_id)}],
                "formats": ["pdf"],
            }
        ),
        chat_links=[link],
    )
    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), report_id=uuid4())
    assert await report_delivery.stage_for_run(session, run, "success") == 1
    assert await report_delivery.stage_for_run(session, run, "success") == 0
    assert len(staged) == 1


@pytest.mark.asyncio
async def test_a_role_expands_to_every_linked_member_once_per_chat(monkeypatch):
    async def stage(*_args, **_kwargs):
        return None

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    first, second, same_chat = _link(chat_id="1"), _link(chat_id="2"), _link(chat_id="1")
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "role", "platform": "telegram", "role": "org_admin"}],
                "formats": ["pdf"],
            }
        ),
        role_links=[first, second, same_chat],
    )
    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), report_id=uuid4())
    assert await report_delivery.stage_for_run(session, run, "success") == 2


@pytest.mark.asyncio
async def test_a_retryable_failure_stages_nothing(monkeypatch) -> None:
    """Staging on a retryable failure is how a report sends three 'it failed' notices."""

    async def stage(*_args, **_kwargs):
        raise AssertionError("a queued retry must not stage a digest")

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    link = _link()
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "link", "link_id": str(link.control_link_id)}],
                "formats": ["pdf"],
            }
        ),
        chat_links=[link],
    )
    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), report_id=uuid4())
    # `stage_for_run` is only reached from the branch that gives up; this asserts that an `error`
    # staging with `send_on="success"` produces nothing at all.
    session.report.delivery["send_on"] = "success"
    assert await report_delivery.stage_for_run(session, run, "error") == 0


@pytest.mark.asyncio
async def test_a_chat_no_longer_linked_stages_nothing(monkeypatch) -> None:
    async def stage(*_args, **_kwargs):
        raise AssertionError("an unlinked chat must not be queued")

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    link = _link()  # named by the report, but the tenant no longer has it linked
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "link", "link_id": str(link.control_link_id)}],
                "formats": ["pdf"],
            }
        ),
        chat_links=[],
    )
    run = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), report_id=uuid4())
    assert await report_delivery.stage_for_run(session, run, "success") == 0


# ------------------------------------------------------------------------------------ the digest


class _DigestStorage:
    """Object storage with no backend: remembers what was written."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail = False

    async def put(self, key, body, content_type="text/plain"):
        if self.fail:
            raise RuntimeError("storage went away")
        self.objects[key] = body

    async def get(self, key):
        return self.objects[key]


@pytest.mark.asyncio
async def test_a_failed_run_stages_one_digest_row_per_chat(monkeypatch) -> None:
    """A failure is one message per recipient, not per format — and never one per channel."""
    staged: list[dict] = []
    storage = _DigestStorage()

    async def stage(_session, **kwargs):
        staged.append(kwargs)

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    monkeypatch.setattr(report_delivery, "get_storage", lambda: storage)
    link = _link()
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "link", "link_id": str(link.control_link_id)}],
                "formats": ["pdf", "markdown"],
                "send_on": "both",
                "digest_on_failure": True,
            }
        ),
        chat_links=[link],
    )
    run = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        report_id=uuid4(),
        name="فروش هفتگی",
        title=None,
        from_date=datetime(2026, 11, 20, tzinfo=UTC),
        to_date=datetime(2026, 11, 27, tzinfo=UTC),
        timezone="Asia/Tehran",
        error_code="generation_failed",
        error_detail="ساخت گزارش ناموفق بود؛ اتصال سرویس هوش مصنوعی را بررسی کنید.",
    )
    assert await report_delivery.stage_for_run(session, run, "error") == 2
    digests = [k for k in session.inserted if k[3] == "markdown"]
    assert len(digests) == 1
    # Staged through the same queue and the same job as a real delivery.
    assert {item["function_name"] for item in staged} == {"deliver_report_message"}
    body = next(iter(storage.objects.values())).decode()
    assert "generation_failed" in body and "گزارش در پنل" in body


@pytest.mark.asyncio
async def test_a_digest_names_the_channels_that_no_longer_exist(monkeypatch) -> None:
    """The one thing a recipient must not be left guessing: which destination silently vanished."""
    staged: list[dict] = []
    storage = _DigestStorage()

    async def stage(_session, **kwargs):
        staged.append(kwargs)

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    monkeypatch.setattr(report_delivery, "get_storage", lambda: storage)
    link = _link()
    gone = uuid4()
    session = _StagingSession(
        _report(
            {
                "channels": [
                    {"kind": "link", "link_id": str(link.control_link_id), "label": "مدیران"},
                    {"kind": "link", "link_id": str(gone), "label": "پشتیبانی"},
                ],
                "formats": ["markdown"],
                "send_on": "both",
                "digest_on_failure": True,
            }
        ),
        chat_links=[link],
    )
    run = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        report_id=uuid4(),
        name="فروش هفتگی",
        title=None,
        from_date=datetime(2026, 11, 20, tzinfo=UTC),
        to_date=datetime(2026, 11, 27, tzinfo=UTC),
        timezone="Asia/Tehran",
        error_code=None,
        error_detail=None,
    )
    await report_delivery.stage_for_run(session, run, "error")
    body = next(iter(storage.objects.values())).decode()
    # Labels, never ids: the admin can act on "پشتیبانی", not on a UUID.
    assert "پشتیبانی" in body and "مدیران" not in body


@pytest.mark.asyncio
async def test_a_digest_that_cannot_be_stored_does_not_fail_staging(monkeypatch) -> None:
    storage = _DigestStorage()
    storage.fail = True

    async def stage(_session, **kwargs):
        pass

    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    monkeypatch.setattr(report_delivery, "get_storage", lambda: storage)
    link = _link()
    session = _StagingSession(
        _report(
            {
                "channels": [{"kind": "link", "link_id": str(link.control_link_id)}],
                "formats": ["pdf"],
                "send_on": "both",
            }
        ),
        chat_links=[link],
    )
    run = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        report_id=uuid4(),
        name="فروش هفتگی",
        title=None,
        from_date=datetime(2026, 11, 20, tzinfo=UTC),
        to_date=datetime(2026, 11, 27, tzinfo=UTC),
        timezone="Asia/Tehran",
        error_code="generation_failed",
        error_detail="x",
    )
    assert await report_delivery.stage_for_run(session, run, "error") == 1


@pytest.mark.asyncio
async def test_a_digest_row_is_sent_as_plain_text_not_a_document(monkeypatch) -> None:
    """The digest's bytes are stored as UTF-8; they must leave the worker as a message."""

    async def open_link(_control_link_id):
        return _target()

    storage = _DigestStorage()

    sent: list[list[str]] = []

    async def deliver(_target, parts, files=None):
        sent.append(parts)
        return True, "ok"

    monkeypatch.setattr(report_delivery.messenger_ingress, "open_chat_by_link", open_link)
    monkeypatch.setattr(report_delivery.messenger_ingress, "deliver", deliver)
    monkeypatch.setattr(report_delivery, "get_storage", lambda: storage)

    run = _run()
    storage.objects[report_delivery._cache_key(run.tenant_id, run.id, "digest-telegram")] = (
        "گزارش ساخته شد، اما به بخشی از مقصدها نرسید.".encode()
    )
    row = _row(
        format="markdown",
        destination={"kind": "digest", "control_link_id": str(uuid4())},
        status="sending",
    )
    row.run_id = run.id
    await report_delivery._deliver_one(row, run)
    assert row.status == "sent"
    assert sent and "مقصد" in "".join(sent[0])


async def test_sms_only_stages_a_notify_job_on_success(monkeypatch):
    stage = AsyncMock()
    monkeypatch.setattr(report_delivery.outbox, "stage", stage)
    session = _StagingSession(_report({"sms_to_admins": True}))
    run = _run()

    await report_delivery.stage_for_run(session, run, "error")
    stage.assert_not_awaited()
    await report_delivery.stage_for_run(session, run, "success")

    stage.assert_awaited_once_with(
        session,
        tenant_id=run.tenant_id,
        queue_name=report_delivery.queue.QUEUE_NOTIFY,
        function_name=report_delivery.queue.JOB_REPORT_SMS,
        payload={"tenant_id": str(run.tenant_id), "run_id": str(run.id)},
    )


async def test_sms_worker_queues_the_run_reference_for_org_admins(monkeypatch):
    run = _run()
    query = AsyncMock(return_value=_Result(run.id))

    @asynccontextmanager
    async def tenant_session(tenant_id):
        assert tenant_id == run.tenant_id
        yield SimpleNamespace(execute=query)

    enqueue = AsyncMock(return_value=1)
    monkeypatch.setattr(report_delivery, "session_scope", tenant_session)
    monkeypatch.setattr(report_delivery.sms_notify, "enqueue_for_org_admins", enqueue)
    assert await report_delivery.queue_report_sms(run.tenant_id, run.id) == 1
    assert "succeeded" in query.call_args.args[0].compile().params.values()
    enqueue.assert_awaited_once_with(
        run.tenant_id,
        report_delivery.sms_notify.REPORT_READY,
        {"RUN_ID": run.id},
        f"scheduled-report-ready:{run.id}",
    )
