"""Check the MCP deployment wiring and panel proxy."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml
from test_web_server_headers import _start

ROOT = Path(__file__).resolve().parents[1]


def test_compose_shares_internal_token_and_network() -> None:
    compose = yaml.safe_load((ROOT / "deploy/compose.yml").read_text())
    services = compose["services"]
    assert (
        services["api"]["environment"]["MCP_INTERNAL_TOKEN"]
        == services["mcp"]["environment"]["MCP_INTERNAL_TOKEN"]
    )
    assert "proxy" in services["mcp"]["networks"]
    for name in ("admin", "client"):
        assert (
            services[name]["environment"]["MCP_PORT"] == services["mcp"]["environment"]["MCP_PORT"]
        )


@pytest.mark.parametrize("panel", ["client", "admin"])
def test_panel_proxies_mcp_requests(tmp_path: Path, panel: str) -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            size = int(self.headers["Content-Length"])
            payload = json.dumps(
                {
                    "path": self.path,
                    "host": self.headers["Host"],
                    "authorization": self.headers["Authorization"],
                    "session": self.headers["Mcp-Session-Id"],
                    "body": self.rfile.read(size).decode(),
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args: object) -> None:
            pass

    upstream = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=upstream.serve_forever, daemon=True)
    thread.start()
    port = upstream.server_port
    panel_server = _start(tmp_path, panel, MCP_UPSTREAM_HOST="127.0.0.1", MCP_PORT=str(port))
    panel_port = next(panel_server)
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{panel_port}/mcp?test=1",
            data=b"payload",
            headers={"Authorization": "Bearer test", "Mcp-Session-Id": "session"},
        )
        with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310
            assert json.load(response) == {
                "path": "/mcp?test=1",
                "host": f"localhost:{port}",
                "authorization": "Bearer test",
                "session": "session",
                "body": "payload",
            }
    finally:
        panel_server.close()
        upstream.shutdown()
        upstream.server_close()
        thread.join()


def test_unavailable_mcp_has_actionable_error(tmp_path: Path) -> None:
    panel_server = _start(tmp_path, "client", MCP_UPSTREAM_HOST="127.0.0.1", MCP_PORT="1")
    panel_port = next(panel_server)
    try:
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(f"http://127.0.0.1:{panel_port}/mcp", timeout=5)  # noqa: S310
        assert caught.value.code == 502
        assert json.load(caught.value)["error"]["code"] == "mcp_unavailable"
    finally:
        panel_server.close()
