"""Validate the application object inventory and record captured components."""

from __future__ import annotations

import json
import sys
from pathlib import Path

COMPONENTS = [
    "postgres_control",
    "postgres_tenants",
    "minio",
    "redis",
    "grafana",
    "alertmanager",
    "deployment",
    "recovery_secrets",
    "model_assets",
]


def verify_objects(directory: Path) -> None:
    inventory = set()
    for line in (directory / "minio-inventory.jsonl").read_text().splitlines():
        item = json.loads(line)
        if item.get("status") != "success":
            raise ValueError("object inventory is incomplete")
        if item.get("type") == "file":
            inventory.add(item["key"])
    references = (directory / "object-references").read_text().splitlines()
    missing = sum(key not in inventory for key in references if key)
    if missing:
        raise ValueError(f"{missing} active object references are missing from MinIO")


def main() -> None:
    directory = Path(sys.argv[2])
    if sys.argv[1] == "verify-objects":
        verify_objects(directory)
    elif sys.argv[1] == "create":
        inventory = {"version": 1, "tenant_databases": int(sys.argv[3]), "components": COMPONENTS}
        (directory / "inventory.json").write_text(json.dumps(inventory), encoding="utf-8")
    else:
        raise ValueError("unknown inventory operation")


if __name__ == "__main__":
    main()
