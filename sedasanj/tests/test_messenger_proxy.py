from __future__ import annotations

import httpx
import pytest

from app.errors import ERROR_STATUS, RETRYABLE_CODES
from app.services import messenger_proxy
from app.services.messenger_proxy import ProxyState


def test_socks5_is_the_default_scheme_for_a_route() -> None:
    """Socks5 resolves the name at the proxy, which is what a censored egress needs."""
    assert messenger_proxy.DEFAULT_SCHEME == "socks5"
    state = messenger_proxy._state("telegram", {})
    assert state.scheme == "socks5"
    assert state.enabled is False
    assert state.configured is False
    assert state.usable is False


def test_a_route_is_usable_only_when_enabled_and_configured() -> None:
    configured = ProxyState(route="telegram", enabled=True, host="p.example", port=1080)
    assert configured.usable is True
    assert ProxyState(route="telegram", enabled=False, host="p.example", port=1080).usable is False
    # Enabled but half-filled must never be dialled: it would raise at connect time instead.
    assert ProxyState(route="telegram", enabled=True, host="p.example").usable is False


def test_proxy_url_carries_credentials_and_the_hint_never_does() -> None:
    state = ProxyState(
        route="telegram",
        enabled=True,
        host="p.example",
        port=1080,
        username="user name",
        password="s3cr3t",
    )
    assert state.url == "socks5://user%20name:s3cr3t@p.example:1080"
    assert "s3cr3t" not in state.hint()
    assert "user" not in state.hint()
    assert state.hint() == "socks5://p.example:1080"


def test_a_password_never_appears_in_the_dataclass_repr() -> None:
    """The state object ends up in log payloads and tracebacks; the secret must not ride along."""
    state = ProxyState(
        route="telegram", enabled=True, host="p.example", port=1080, password="s3cr3t"
    )
    assert "s3cr3t" not in repr(state)


def test_proxy_url_without_credentials_has_no_at_sign() -> None:
    state = ProxyState(route="telegram", enabled=True, host="p.example", port=1080)
    assert state.url == "socks5://p.example:1080"


def test_client_options_is_empty_for_a_direct_connection() -> None:
    assert messenger_proxy.client_options(None) == {}
    assert messenger_proxy.client_options(ProxyState(route="telegram", enabled=False)) == {}
    usable = ProxyState(route="telegram", enabled=True, host="p.example", port=1080)
    assert messenger_proxy.client_options(usable) == {"proxy": "socks5://p.example:1080"}


def test_on_persian_platforms_share_one_route() -> None:
    """One hop covers Bale, Rubika and Soroush because that is how these are deployed."""
    assert messenger_proxy.PLATFORM_ROUTE["telegram"] == "telegram"
    assert {
        messenger_proxy.PLATFORM_ROUTE[platform] for platform in ("bale", "rubika", "soroush")
    } == {"iran"}
    # Every route key in use must have a label, or the admin form cannot render it.
    assert set(messenger_proxy.PLATFORM_ROUTE.values()) <= set(messenger_proxy.ROUTES)


@pytest.mark.parametrize(
    ("scheme", "host", "port"),
    [
        ("socks4", "p.example", 1080),
        ("socks5", "localhost", 1080),
        ("socks5", "127.0.0.1", 1080),
        ("socks5", "http://p.example", 1080),
        ("socks5", "p.example", 0),
        ("socks5", "p.example", 70000),
        ("socks5", "p.example", None),
    ],
)
def test_invalid_proxy_settings_are_rejected(scheme: str, host: str, port: int | None) -> None:
    with pytest.raises(Exception) as caught:
        messenger_proxy._validate(scheme, host, port)
    assert getattr(caught.value, "code", None) == "messenger_proxy_invalid"


def test_valid_proxy_settings_are_accepted() -> None:
    messenger_proxy._validate("socks5h", "proxy.example.com", 1080)
    messenger_proxy._validate("http", "10.0.0.9", 3128)


def test_proxy_error_codes_are_registered_and_not_retried_blindly() -> None:
    """A bad proxy setting is a configuration error: retrying it just wastes attempts."""
    for code in ("messenger_proxy_invalid", "messenger_proxy_unreachable"):
        assert code in ERROR_STATUS
    assert "messenger_proxy_invalid" not in RETRYABLE_CODES
    assert ERROR_STATUS["messenger_proxy_invalid"] == 422
    assert ERROR_STATUS["messenger_proxy_unreachable"] == 502


def test_every_probed_platform_has_a_fixed_probe_url() -> None:
    """Probe targets are constants, never derived from anything a tenant can set."""
    for platform in ("telegram", "bale", "rubika", "soroush"):
        assert messenger_proxy.PROBE_URLS[platform].startswith("https://")
    assert "eitaa" not in messenger_proxy.PROBE_URLS


@pytest.mark.asyncio
async def test_probe_reports_success_when_the_host_answers_through_the_proxy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append({"url": str(request.url), "host": request.url.host})
        return httpx.Response(404, json={"ok": False})

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def fake_client(**kwargs: object) -> httpx.AsyncClient:
        kwargs.pop("proxy", None)
        return real_client(transport=transport, **kwargs)  # type: ignore[arg-type]

    async def fake_load_all(namespace: str = "messenger") -> dict[str, ProxyState]:
        return {
            "telegram": ProxyState(route="telegram", enabled=True, host="p.example", port=1080),
            "iran": ProxyState(route="iran", enabled=False),
        }

    monkeypatch.setattr(messenger_proxy.httpx, "AsyncClient", fake_client)
    monkeypatch.setattr(messenger_proxy, "load_all", fake_load_all)

    result = await messenger_proxy.probe("telegram", "telegram")

    # A 404 from the API root still proves the route works: only the *transport* matters here.
    assert result.ok is True
    assert result.latency_ms >= 0
    assert seen and seen[0]["host"] == "api.telegram.org"
    assert "s3cr3t" not in result.detail


@pytest.mark.asyncio
async def test_probe_reports_failure_when_the_proxy_cannot_be_dialled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("proxy refused", request=request)

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def fake_client(**kwargs: object) -> httpx.AsyncClient:
        kwargs.pop("proxy", None)
        return real_client(transport=transport, **kwargs)  # type: ignore[arg-type]

    async def fake_load_all(namespace: str = "messenger") -> dict[str, ProxyState]:
        return {
            "telegram": ProxyState(route="telegram", enabled=True, host="p.example", port=1080),
            "iran": ProxyState(route="iran", enabled=False),
        }

    monkeypatch.setattr(messenger_proxy.httpx, "AsyncClient", fake_client)
    monkeypatch.setattr(messenger_proxy, "load_all", fake_load_all)

    result = await messenger_proxy.probe("telegram", "telegram")

    assert result.ok is False
    assert "پروکسی" in result.detail


@pytest.mark.asyncio
async def test_probe_refuses_a_route_that_is_not_usable(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_load_all(namespace: str = "messenger") -> dict[str, ProxyState]:
        return {
            "telegram": ProxyState(route="telegram", enabled=False),
            "iran": ProxyState(route="iran", enabled=False),
        }

    monkeypatch.setattr(messenger_proxy, "load_all", fake_load_all)

    with pytest.raises(Exception) as caught:
        await messenger_proxy.probe("telegram", "telegram")
    assert getattr(caught.value, "code", None) == "messenger_proxy_invalid"


def test_social_login_has_its_own_proxy_namespace() -> None:
    """Social sign-in must never share the messenger route: one edit would re-route both."""
    assert messenger_proxy.NAMESPACES["messenger"] == messenger_proxy.PREFIX
    assert messenger_proxy.NAMESPACES["social"] == "social.proxy."
    assert messenger_proxy.NAMESPACES["social"] != messenger_proxy.NAMESPACES["messenger"]


def test_proxy_rows_are_scoped_to_their_namespace() -> None:
    rows = {
        "messenger.proxy.telegram.host": "messenger.example",
        "social.proxy.telegram.host": "social.example",
        "social.proxy.telegram.port": "1080",
    }
    messenger = messenger_proxy._state("telegram", rows, messenger_proxy.NAMESPACES["messenger"])
    social = messenger_proxy._state("telegram", rows, messenger_proxy.NAMESPACES["social"])
    assert messenger.host == "messenger.example"
    assert messenger.port is None
    assert social.host == "social.example"
    assert social.port == 1080


def test_social_probe_dials_the_oauth_host() -> None:
    """A proxy can reach the bot API and still fail OAuth, so social probes the OAuth host."""
    assert (
        messenger_proxy.PROBE_URLS_BY_NAMESPACE["social"]["telegram"]
        == "https://oauth.telegram.org"
    )
    assert messenger_proxy.PROBE_URLS_BY_NAMESPACE["messenger"] is messenger_proxy.PROBE_URLS


@pytest.mark.asyncio
async def test_client_for_uses_the_requested_namespace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[tuple[str, str]] = []

    async def fake_state(platform: str, namespace: str = "messenger") -> ProxyState | None:
        seen.append((platform, namespace))
        return None

    monkeypatch.setattr(messenger_proxy, "state_for_platform", fake_state)
    client = await messenger_proxy.client_for("telegram", namespace="social")
    await client.aclose()
    assert seen == [("telegram", "social")]
