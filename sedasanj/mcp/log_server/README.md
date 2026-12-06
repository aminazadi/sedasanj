# sedasanj-mcp-logs

MCP server that exposes the SedaSanj admin log console (`/v1/admin/logs/*`) and the
diagnostics snapshot to AI agents (OpenCode, Claude Desktop, etc.). Read-only.

## Run (stdio, default)

```bash
cd sedasanj/mcp/log_server
uv sync
SEDASANJ_API_BASE_URL=https://api.example.com \
SEDASANJ_ADMIN_TOKEN=<super-admin JWT> \
uv run python server.py
```

## Run (HTTP on a domain)

```bash
cd sedasanj/mcp/log_server
MCP_TRANSPORT=http \
MCP_PORT=8765 \
MCP_PASSWORD_HASH=$(printf '%s' 'your-password' | sha256sum | cut -d' ' -f1) \
SEDASANJ_API_BASE_URL=http://127.0.0.1:8000 \
SEDASANJ_ADMIN_TOKEN=<super-admin JWT> \
uv run python server.py --http
```

In the Compose deployment, use `https://<APP_DOMAIN>/mcp` or
`https://<ADMIN_DOMAIN>/mcp`. The existing panel proxy forwards this path to MCP;
no Nginx Proxy Manager custom location is needed. See `sedasanj/docs/deployment.md`
for setup and troubleshooting. Standalone deployments still need an HTTPS proxy.
Clients send `Authorization: Bearer your-password`.

## OpenCode config (HTTP)

```json
{
  "mcp": {
    "sedasanj-logs": {
      "type": "remote",
      "url": "https://mcp.yourdomain/mcp",
      "headers": { "Authorization": "Bearer your-password" }
    }
  }
}
```

## OpenCode config example

```json
{
  "mcp": {
    "sedasanj-logs": {
      "type": "local",
      "command": ["uv", "run", "--directory", "/path/to/sedasanj/mcp/log_server", "python", "server.py"],
      "environment": {
        "SEDASANJ_API_BASE_URL": "https://api.example.com",
        "SEDASANJ_ADMIN_TOKEN": "..."
      }
    }
  }
}
```

## Tools

- `logs_meta` — available sources/containers.
- `query_logs` — bounded log slice (source, container, level, search, window).
- `recent_errors` — error/fatal only.
- `diagnostics` — queue/DB snapshot + suspicious findings + report.

## Safety notes

- Uses the shared internal token in Compose, or a super-admin JWT for standalone use; never commit either.
- Read-only: no code changes, restarts, or DB writes are performed by this server.
- Fixing still requires human review of the proposed patch.
```
