"""Check the configured PostgreSQL connection budget for a Compose project."""

from __future__ import annotations

import json
import sys
from typing import Any

RESERVE = 10


def demand(config: dict[str, Any]) -> tuple[int, int]:
    services = config["services"]
    args = services["postgres"]["command"]
    maximum = next(
        (int(value.split("=", 1)[1]) for value in args if value.startswith("max_connections=")),
        100,
    )
    connections = 0
    for service in services.values():
        environment = service.get("environment", {})
        if not environment.get("DATABASE_URL") or "CONTROL_DATABASE_POOL_SIZE" not in environment:
            continue
        profiles = service.get("profiles")
        scale = service.get("scale", service.get("deploy", {}).get("replicas", 1))
        if profiles and profiles != ["platform-backup"]:
            continue
        pool = int(environment["CONTROL_DATABASE_POOL_SIZE"])
        overflow = int(environment.get("CONTROL_DATABASE_POOL_OVERFLOW", "0"))
        dedicated = int(environment.get("TENANT_DATABASE_POOL_SIZE", "0"))
        connections += scale * (pool + overflow + dedicated)
    return connections, maximum


def main() -> None:
    connections, maximum = demand(json.load(sys.stdin))
    if connections + RESERVE > maximum:
        sys.exit(
            f"Database connection budget needs {connections + RESERVE} slots; "
            f"PostgreSQL allows {maximum}. Reduce worker pools or increase PG_MAX_CONNECTIONS."
        )


if __name__ == "__main__":
    main()
