from __future__ import annotations

import pytest

from app.errors import ApiError
from app.services import urlguard


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/hook",
        "https://",
        "http://localhost:8000/hook",
        "http://api.local/hook",
    ],
)
def test_rejects_unusable_targets(url: str) -> None:
    with pytest.raises(ApiError):
        urlguard.assert_safe_webhook_url(url)


def test_rejects_private_resolution(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        urlguard.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(2, 1, 6, "", ("10.0.0.5", 443))],
    )
    with pytest.raises(ApiError):
        urlguard.assert_safe_webhook_url("https://internal.example.com/hook")


def test_accepts_public_resolution(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        urlguard.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(2, 1, 6, "", ("93.184.216.34", 443))],
    )
    urlguard.assert_safe_webhook_url("https://example.com/hook")


async def test_async_wrapper_shares_the_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        urlguard.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(2, 1, 6, "", ("127.0.0.1", 80))],
    )
    with pytest.raises(ApiError):
        await urlguard.assert_safe_webhook_url_async("http://example.com/hook")


def _resolves(*addresses: str) -> object:
    infos = []
    for address in addresses:
        family = 10 if ":" in address else 2
        infos.append((family, 1, 6, "", (address, 443)))
    return lambda *args, **kwargs: infos


def test_pinned_target_connects_to_the_address_but_keeps_the_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(urlguard.socket, "getaddrinfo", _resolves("93.184.216.34"))
    target = urlguard.pinned_target("https://hooks.example.com:8443/cb?x=1")
    assert target.url == "https://93.184.216.34:8443/cb?x=1"
    assert target.host_header == "hooks.example.com:8443"
    assert target.sni_hostname == "hooks.example.com"


def test_pinned_target_prefers_ipv4(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        urlguard.socket,
        "getaddrinfo",
        _resolves("2606:2800:220:1:248:1893:25c8:1946", "93.184.216.34"),
    )
    target = urlguard.pinned_target("http://hooks.example.com/in")
    assert target.url == "http://93.184.216.34/in"
    assert target.sni_hostname is None


def test_pinned_target_rejects_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(urlguard.socket, "getaddrinfo", _resolves("93.184.216.34"))
    with pytest.raises(ApiError):
        urlguard.pinned_target("https://user:pass@hooks.example.com/in")


async def test_pinned_target_async_resolves_off_the_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(urlguard.socket, "getaddrinfo", _resolves("93.184.216.34"))
    target = await urlguard.pinned_target_async("https://hooks.example.com/in")
    assert target.url == "https://93.184.216.34/in"
