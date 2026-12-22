"""Run as the Asterisk service user on a dedicated gateway only."""

import asyncio
import json
import logging
import os
import re
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from app.config import get_settings
from app.services import ratelimit, voice_accounts

ROOT = Path(os.environ.get("VOICE_SYNC_DIR", "/etc/asterisk"))


def replace(name: str, content: str) -> None:
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False, mode="w") as stream:
        try:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(stream.name, ROOT / name)
        finally:
            Path(stream.name).unlink(missing_ok=True)


def cli(command: str) -> str:
    if os.environ.get("VOICE_SYNC_DIR"):
        # Asterisk 20 remote console protocol used by asterisk -rx.
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(5)
            client.connect(str(ROOT / "asterisk.ctl"))
            with client.makefile("rb") as stream:
                if not stream.readline(512).endswith(b"\n"):
                    raise ConnectionError("Check Asterisk console greeting")
                client.sendall(f"cli quit after {command}\0".encode())
                output = stream.read().decode()
        expected = {
            "dialplan reload": "Dialplan reloaded.",
            "module reload res_pjsip.so": "reloaded successfully",
        }
        if not output or expected.get(command, "") not in output or "Permission denied" in output:
            raise RuntimeError("Check Asterisk console permissions and modules")
        return output
    return subprocess.run(
        ["asterisk", "-rx", command], capture_output=True, text=True, timeout=5, check=True
    ).stdout


def apply(peers: str, routes: str) -> None:
    # Publish only complete contexts. New endpoints cannot route until explicitly loaded.
    replace("voice-routes.conf", routes)
    cli("dialplan reload")
    replace("voice-peers.conf", peers)
    cli("module reload res_pjsip.so")


async def main() -> None:
    marker = ROOT / "voice-sync.enabled"
    if not marker.is_file():
        raise RuntimeError("Enable sync only on a dedicated gateway")
    settings = get_settings()
    key = settings.voice_gateway_secret
    server = settings.voice_wg_public_key
    if server or (ROOT / "voice-tunnels.json").exists():
        replace("voice-tunnels.json", "[]")
    previous = None
    known: set[str] = set()
    try:
        while True:
            generation = marker.stat().st_mtime_ns
            if not (ROOT / "voice-peers.conf").exists():
                previous = None
            try:
                redis = ratelimit.redis_connection()
                if not redis or not key:
                    raise RuntimeError("Gateway settings unavailable")
                peers, routes, targets, tunnels = await voice_accounts.inventory(redis, key, server)
                current = {name for group in targets.values() for name in group}
                if known - current:
                    await redis.delete(*(known - current))
                    await redis.delete(*(name.removesuffix(":ready") for name in known - current))
                known = current
                if previous != (peers, routes):
                    await asyncio.to_thread(apply, peers, routes)
                    if previous is None:
                        print(
                            '{"service":"voice-sync","level":"info","message":"Sync applied"}',
                            flush=True,
                        )
                    previous = (peers, routes)
                if server:
                    replace("voice-tunnels.json", json.dumps(tunnels))
                contacts = await asyncio.to_thread(cli, "pjsip show contacts")
                registered_trunks = set(
                    re.findall(r"(?m)^\s*Contact:\s+(t[0-9a-f]{32})/sips?:", contacts)
                )
                endpoints = await asyncio.to_thread(cli, "pjsip list endpoints")
                dialplan = await asyncio.to_thread(cli, "dialplan show")
                async with redis.pipeline() as pipe:
                    for trunk, accounts in targets.items():
                        if trunk in endpoints and f"from-{trunk}" in dialplan:
                            pipe.set(f"voice:trunk:{trunk}", "1", ex=20)
                        registered = trunk in registered_trunks and trunk in endpoints
                        for name, binding in accounts.items():
                            username = binding.split(":")[1]
                            if registered and username in endpoints and username in dialplan:
                                pipe.set(name, binding, ex=20)
                            else:
                                pipe.delete(name)
                    await pipe.execute()
                if os.environ.get("VOICE_SYNC_DIR") and marker.stat().st_mtime_ns == generation:
                    replace("heartbeat", str(time.monotonic()))
            except Exception:
                print(
                    '{"service":"voice-sync","level":"error","message":"SS-VOICE-0003: '
                    'check gateway configuration and connections"}',
                    flush=True,
                )
                previous = None
                if server:
                    replace("voice-tunnels.json", "[]")
                await asyncio.to_thread(apply, "", "")
            await asyncio.sleep(5)
    finally:
        if server:
            replace("voice-tunnels.json", "[]")
        await asyncio.to_thread(apply, "", "")


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(main())
    except Exception:
        raise SystemExit("SS-VOICE-0003: check gateway configuration and connections") from None
