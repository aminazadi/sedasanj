"""MCP server exposing SedaSanj admin log console + diagnostics to AI agents.

Read-only by design: it wraps the existing `/v1/admin/logs/*` endpoints and never mutates
state. The agent uses these tools to *investigate* errors; fixes still go through the
normal code-review / deploy flow.

Configuration (environment):
  SEDASANJ_API_BASE_URL   base URL of the SedaSanj API (default http://localhost:8000)
  SEDASANJ_ADMIN_TOKEN    super-admin JWT (actor=staff, role=super_admin)
  SEDASANJ_HTTP_TIMEOUT   request timeout seconds (default 30)
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import hmac
import os
import socket
import ssl
from datetime import datetime
from typing import Any

import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

mcp = FastMCP("sedasanj-logs")


def _config() -> tuple[str, str, float]:
    base = (os.environ.get("SEDASANJ_API_BASE_URL") or "http://localhost:8000").rstrip("/")
    token = os.environ.get("SEDASANJ_ADMIN_TOKEN") or ""
    timeout = float(os.environ.get("SEDASANJ_HTTP_TIMEOUT") or "30")
    return base, token, timeout


def _internal_token() -> str:
    return (os.environ.get("MCP_INTERNAL_TOKEN") or "").strip()


def _headers() -> dict[str, str]:
    internal = _internal_token()
    if internal:
        return {"X-Internal-Token": internal, "Accept": "application/json"}
    _, token, _ = _config()
    if not token:
        raise RuntimeError(
            "Set MCP_INTERNAL_TOKEN or SEDASANJ_ADMIN_TOKEN"
        )
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def _prefix() -> str:
    return "/internal/logs" if _internal_token() else "/v1/admin/logs"


async def _request(method: str, path: str, params: dict[str, Any] | None = None) -> Any:
    base, _, timeout = _config()
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.request(
            method, f"{base}{path}", params=params, headers=_headers()
        )
    if response.status_code >= 400:
        # Surface the API's error body verbatim so the agent can react to error codes.
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise RuntimeError(f"HTTP {response.status_code}: {detail}")
    return response.json()


@mcp.tool()
async def logs_meta() -> dict[str, Any]:
    """Describe which log sources/containers this deployment can read (Loki + AI service)."""
    return await _request("GET", f"{_prefix()}/meta")


@mcp.tool()
async def query_logs(
    source: str = "platform",
    container: list[str] | None = None,
    level: list[str] | None = None,
    q: str | None = None,
    minutes: int = 15,
    limit: int = 200,
    direction: str = "backward",
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    """Read a bounded slice of container logs.

    source: platform | aiservice | aiservice_loki
    level: trace/debug/info/notice/warn/error/fatal (or empty for all)
    q: free-text search (max 500 chars)
    minutes: window size when start/end not given (1..1440)
    direction: backward (newest first) | forward
    """
    params: dict[str, Any] = {
        "source": source,
        "minutes": minutes,
        "limit": limit,
        "direction": direction,
    }
    if container:
        params["container"] = container
    if level:
        params["level"] = level
    if q:
        params["q"] = q
    if start:
        params["start"] = start
    if end:
        params["end"] = end
    return await _request("GET", f"{_prefix()}/query", params=params)


@mcp.tool()
async def diagnostics(source: str = "platform", minutes: int = 15) -> dict[str, Any]:
    """Queue/DB snapshot + suspicious log findings + a copyable report.

    Use this first when investigating "something is broken": it correlates stuck jobs/calls
    with recent error lines.
    """
    return await _request(
        "GET", f"{_prefix()}/diagnostics", params={"source": source, "minutes": minutes}
    )


@mcp.tool()
async def recent_errors(
    source: str = "platform",
    minutes: int = 15,
    limit: int = 100,
) -> dict[str, Any]:
    """Convenience: only error/fatal lines from the last window."""
    return await _request(
        "GET",
        f"{_prefix()}/query",
        params={
            "source": source,
            "minutes": minutes,
            "limit": limit,
            "level": ["error", "fatal"],
            "direction": "backward",
        },
    )


@mcp.tool()
async def ssl_certificates(domains: list[str] | None = None) -> dict[str, Any]:
    """Check TLS certificate status for the given domains (or MCP_SSL_DOMAINS env).

    Returns subject, issuer, validity window, days remaining and any error.
    """
    if not domains:
        raw = os.environ.get("MCP_SSL_DOMAINS", "")
        domains = [d.strip() for d in raw.split(",") if d.strip()]
    if not domains:
        return {"error": "no domains configured (pass domains or set MCP_SSL_DOMAINS)"}

    def _check(domain: str) -> dict[str, Any]:
        result: dict[str, Any] = {"domain": domain}
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=10) as sock:
                with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()
            not_before = datetime.strptime(cert["notBefore"], "%b %d %H:%M:%S %Y %Z")
            not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
            now = datetime.utcnow()
            result.update(
                {
                    "ok": now <= not_after and now >= not_before,
                    "subject": dict(x[0] for x in cert.get("subject", [])),
                    "issuer": dict(x[0] for x in cert.get("issuer", [])),
                    "not_before": not_before.isoformat() + "Z",
                    "not_after": not_after.isoformat() + "Z",
                    "days_remaining": (not_after - now).days,
                }
            )
        except Exception as exc:  # noqa: BLE001
            result.update({"ok": False, "error": str(exc)})
        return result

    results = await asyncio.gather(*[asyncio.to_thread(_check, d) for d in domains])
    return {"domains": list(results)}


class _MCPAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        configured_hash = (os.environ.get("MCP_PASSWORD_HASH") or "").strip().lower()
        configured_token = os.environ.get("MCP_ACCESS_TOKEN") or ""
        supplied = None
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            supplied = auth.split(" ", 1)[1].strip()
        if supplied is None:
            supplied = request.headers.get("x-mcp-password")
        if configured_hash:
            if not supplied:
                return JSONResponse({"error": "unauthorized"}, status_code=401)
            if not hmac.compare_digest(
                hashlib.sha256(supplied.encode("utf-8")).hexdigest(), configured_hash
            ):
                return JSONResponse({"error": "unauthorized"}, status_code=401)
        elif configured_token:
            if not supplied or not hmac.compare_digest(supplied, configured_token):
                return JSONResponse({"error": "unauthorized"}, status_code=401)
        else:
            return JSONResponse(
                {"error": "server not configured: set MCP_PASSWORD_HASH or MCP_ACCESS_TOKEN"},
                status_code=503,
            )
        return await call_next(request)


def _run_http() -> None:
    host = os.environ.get("MCP_HOST", "0.0.0.0")
    port = int(os.environ.get("MCP_PORT", "8765"))
    app = mcp.streamable_http_app()
    app.add_middleware(_MCPAuthMiddleware)
    uvicorn.run(app, host=host, port=port, log_level="info")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--http", action="store_true", help="run streamable HTTP transport")
    args = parser.parse_args()
    if args.http or os.environ.get("MCP_TRANSPORT", "").lower() == "http":
        _run_http()
    else:
        mcp.run()


if __name__ == "__main__":
    main()