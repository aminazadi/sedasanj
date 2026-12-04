"""The deployment-wide onboarding copy: one URL, validated once and stored once.

The value is shown to strangers in every new chat, so the tests are about what is refused (a
`javascript:` link, a relative path, a link with a space or an over-long one) and about "unset"
being a real state rather than an error.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.errors import ApiError
from app.models import PlatformSetting
from app.services.messenger import onboarding


class FakeControl:
    def __init__(self, row: object | None = None) -> None:
        self.row = row
        self.added: list[object] = []
        self.flushed = False

    async def get(self, model: object, key: object) -> object | None:
        return self.row

    def add(self, row: object) -> None:
        self.added.append(row)

    async def flush(self) -> None:
        self.flushed = True


def test_an_empty_value_means_no_tutorial_line() -> None:
    assert onboarding.normalize_tutorial_url(None) is None
    assert onboarding.normalize_tutorial_url("") is None
    assert onboarding.normalize_tutorial_url("   ") is None


def test_http_and_https_links_are_accepted() -> None:
    assert (
        onboarding.normalize_tutorial_url("https://example.com/help/messenger")
        == "https://example.com/help/messenger"
    )
    assert onboarding.normalize_tutorial_url("http://example.com/x") == "http://example.com/x"


@pytest.mark.parametrize(
    "value",
    [
        "example.com/help",  # no scheme
        "/help/messenger",  # relative
        "javascript:alert(1)",
        "ftp://example.com/help",
        "https://example.com/help page",  # a space in the middle
        "https://" + "a" * onboarding.MAX_URL_LENGTH + ".com",  # too long
    ],
)
def test_every_unusable_shape_is_refused(value: str) -> None:
    with pytest.raises(ApiError) as caught:
        onboarding.normalize_tutorial_url(value)
    assert caught.value.code == "invalid_request"
    assert caught.value.message


@pytest.mark.asyncio
async def test_setting_a_link_writes_one_row() -> None:
    control = FakeControl()
    value = await onboarding.set_tutorial_url(control, "https://example.com/help")
    assert value == "https://example.com/help"
    assert control.flushed is True
    stored = control.added[0]
    assert stored.key == onboarding.TUTORIAL_URL_KEY
    assert stored.value == "https://example.com/help"


@pytest.mark.asyncio
async def test_clearing_keeps_the_row_with_no_value() -> None:
    row = SimpleNamespace(value="https://example.com/help")
    control = FakeControl(row=row)
    assert await onboarding.set_tutorial_url(control, "") is None
    assert row.value == ""
    assert control.added == []


@pytest.mark.asyncio
async def test_reading_an_empty_row_returns_none() -> None:
    assert await onboarding.tutorial_url(FakeControl(row=SimpleNamespace(value=" "))) is None
    assert await onboarding.tutorial_url(FakeControl(row=None)) is None


def test_the_key_fits_the_platform_settings_column() -> None:
    """`platform_settings.key` is varchar(64); a longer key would fail only at insert time."""
    assert PlatformSetting.__tablename__ == "platform_settings"
    assert len(onboarding.TUTORIAL_URL_KEY) <= 64
