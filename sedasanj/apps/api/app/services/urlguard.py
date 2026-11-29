from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import ParseResult, urlparse

from app.errors import ApiError

ALLOWED_SCHEMES = ("http", "https")
BLOCKED_HOSTNAMES = frozenset({"localhost", "metadata", "metadata.google.internal"})


@dataclass(frozen=True)
class PinnedTarget:
    """A callback URL rewritten to the address that was just validated."""

    url: str
    host_header: str
    sni_hostname: str | None


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    # `is_global` is false for private, loopback, link-local, reserved, unspecified AND the
    # carrier-grade NAT range 100.64.0.0/10 (which some clouds use for metadata services).
    return ip.is_global and not ip.is_multicast


def _validate(raw_url: str) -> tuple[ParseResult, list[str]]:
    parsed = urlparse(raw_url)
    if parsed.scheme not in ALLOWED_SCHEMES:
        raise ApiError("invalid_request", "webhook url must use http or https")
    if parsed.username is not None or parsed.password is not None:
        raise ApiError("invalid_request", "webhook url may not contain credentials")
    host = parsed.hostname
    if not host:
        raise ApiError("invalid_request", "webhook url must contain a hostname")
    if host.lower() in BLOCKED_HOSTNAMES or host.lower().endswith(".local"):
        raise ApiError("invalid_request", "webhook url may not point at the local network")

    try:
        port = parsed.port
    except ValueError as exc:
        raise ApiError("invalid_request", "webhook url has an invalid port") from exc
    try:
        infos = socket.getaddrinfo(host, port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ApiError("invalid_request", f"webhook host does not resolve: {host}") from exc

    addresses = sorted({str(info[4][0]) for info in infos})
    if not addresses or not all(_is_public(address) for address in addresses):
        raise ApiError("invalid_request", "webhook url resolves to a non-public address")
    return parsed, addresses


def assert_safe_webhook_url(raw_url: str) -> None:
    """§12: a tenant-supplied callback must never reach the platform's own network."""
    _validate(raw_url)


def pinned_target(raw_url: str) -> PinnedTarget:
    """Resolve once and hand the caller an address to connect to (no second lookup).

    Checking a hostname and then letting the HTTP client resolve it again leaves a DNS
    rebinding window between the two lookups. The callback keeps its original `Host`
    header and TLS SNI so virtual hosts and certificates still match.
    """
    parsed, addresses = _validate(raw_url)
    # Prefer IPv4 when the name publishes both families: the worker's egress is IPv4.
    address = next((candidate for candidate in addresses if ":" not in candidate), addresses[0])
    host_literal = f"[{address}]" if ":" in address else address
    port = parsed.port
    netloc = host_literal if port is None else f"{host_literal}:{port}"
    pinned_url = parsed._replace(netloc=netloc).geturl()
    original_host = parsed.hostname or ""
    bracketed = f"[{original_host}]" if ":" in original_host else original_host
    host_header = bracketed if port is None else f"{bracketed}:{port}"
    # TLS verification and virtual hosting still use the name, not the address.
    sni_hostname = original_host if parsed.scheme == "https" else None
    return PinnedTarget(pinned_url, host_header, sni_hostname)


async def assert_safe_webhook_url_async(raw_url: str) -> None:
    """Same checks off the event loop, since name resolution blocks."""
    await asyncio.to_thread(assert_safe_webhook_url, raw_url)


async def pinned_target_async(raw_url: str) -> PinnedTarget:
    """Resolve-and-pin off the event loop, since name resolution blocks."""
    return await asyncio.to_thread(pinned_target, raw_url)
