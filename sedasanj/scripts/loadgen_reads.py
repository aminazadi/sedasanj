"""Read-path load generator: GET latency percentiles for the API.

The sibling `loadgen.py` only exercises ingest (writes). This one measures the
read path that users feel as "the API is slow": authenticated GETs. Point it at a
dev or staging API with a panel token or an integration API key:

    uv run python scripts/loadgen_reads.py --base-url http://127.0.0.1:8000 \
        --token "$PANEL_TOKEN" --requests 20 --concurrency 4

Credentials come from flags or from CBI_TOKEN / CBI_API_KEY / CBI_BASE_URL that
you export yourself; the script never reads .env. Each path is warmed up once
before measurement so first-request engine/pool creation does not pollute the
percentiles. Exit code is non-zero when any measured request was not 2xx.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import time
from collections import defaultdict

import httpx

DEFAULT_PATHS = ("/v1/calls", "/v1/kpi/dashboard", "/v1/auth/me")


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    index = min(len(values) - 1, max(0, int(round(fraction * (len(values) - 1)))))
    return values[index]


async def run(args: argparse.Namespace) -> int:
    headers: dict[str, str] = {}
    if args.api_key:
        headers["X-API-Key"] = args.api_key
    elif args.token:
        headers["Authorization"] = f"Bearer {args.token}"
    paths: list[str] = args.path or list(DEFAULT_PATHS)
    semaphore = asyncio.Semaphore(args.concurrency)
    latencies: dict[str, list[float]] = defaultdict(list)
    statuses: dict[str, dict[str, int]] = defaultdict(dict)

    async with httpx.AsyncClient(
        base_url=args.base_url, timeout=args.timeout, headers=headers
    ) as client:

        async def one(path: str) -> None:
            async with semaphore:
                started = time.perf_counter()
                try:
                    response = await client.get(path)
                    status = str(response.status_code)
                except httpx.HTTPError as exc:
                    status = type(exc).__name__
                latencies[path].append(time.perf_counter() - started)
                bucket = statuses[path]
                bucket[status] = bucket.get(status, 0) + 1

        for path in paths:
            await one(path)
        started = time.perf_counter()
        await asyncio.gather(*(one(path) for path in paths for _ in range(args.requests)))
        wall = time.perf_counter() - started

    failed = False
    for path in paths:
        values = sorted(latencies[path])
        codes = statuses[path]
        ok = sum(count for code, count in codes.items() if code.startswith("2"))
        failed = failed or ok != len(values)
        print(
            f"{path}: n={len(values)} ok={ok} statuses={codes} "
            f"p50={percentile(values, 0.50):.3f}s p95={percentile(values, 0.95):.3f}s "
            f"p99={percentile(values, 0.99):.3f}s max={values[-1] if values else 0.0:.3f}s "
            f"rps={len(values) / wall if wall else 0.0:.1f}"
        )
    return 1 if failed else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="read-path load generator")
    parser.add_argument(
        "--base-url", default=os.environ.get("CBI_BASE_URL", "http://127.0.0.1:8000")
    )
    parser.add_argument("--token", default=os.environ.get("CBI_TOKEN"))
    parser.add_argument("--api-key", default=os.environ.get("CBI_API_KEY"))
    parser.add_argument("--path", action="append", help="GET path to measure; repeatable")
    parser.add_argument("--requests", type=int, default=20, help="requests per path")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()
    if not args.token and not args.api_key:
        parser.error("pass --token or --api-key (or set CBI_TOKEN / CBI_API_KEY)")
    raise SystemExit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
