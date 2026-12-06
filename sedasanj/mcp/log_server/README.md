# sedasanj-mcp-logs

MCP server that exposes the SedaSanj admin log console (`/v1/admin/logs/*`) and the
diagnostics snapshot to AI agents (OpenCode, Claude Desktop, etc.). Read-only.

## Run

```bash
cd sedasanj/mcp/log_server
uv sync
SEDASANJ_API_BASE_URL=https://api.example.com \
SEDASANJ_ADMIN_TOKEN=<super-admin JWT> \
uv run python server.py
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

- Requires a super-admin JWT; never commit it.
- Read-only: no code changes, restarts, or DB writes are performed by this server.
- Fixing still requires human review of the proposed patch.
```