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
from contextlib import suppress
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
    else:
        output = subprocess.run(
            ["asterisk", "-rx", command], capture_output=True, text=True, timeout=5, check=True
        ).stdout
    expected = {
        "dialplan reload": "Dialplan reloaded.",
        "module reload res_pjsip.so": "reloaded successfully",
    }
    if not output or expected.get(command, "") not in output or "Permission denied" in output:
        raise RuntimeError("Check Asterisk console permissions and modules")
    return output


def apply(peers: str, routes: str) -> None:
    # Publish only complete contexts. New endpoints cannot route until explicitly loaded.
    replace("voice-routes.conf", routes)
    cli("dialplan reload")
    replace("voice-peers.conf", peers)
    cli("module reload res_pjsip.so")


def registered_trunks(contacts: str) -> set[str]:
    # Asterisk 20 truncates the URI, not the AOR. NonQual is normal without OPTIONS.
    return set(
        re.findall(
            r"(?m)^[ \t]*Contact:[ \t]+(t[0-9a-f]{32})/sips?:\S+[ \t]+[0-9a-f]{10}"
            r"[ \t]+(?:Avail[ \t]+[0-9]+\.[0-9]+|NonQual[ \t]+-?nan)[ \t]*\r?$",
            contacts,
        )
    )


def gateway_state(
    targets: dict[str, dict[str, str]], contacts: str, endpoints: str, dialplan: str
) -> dict[str, str | None]:
    registered = registered_trunks(contacts)
    loaded = set(re.findall(r"(?m)^[ \t]*Endpoint:[ \t]+([tb][0-9a-f]{32})(?=/|\s|$)", endpoints))
    sections = re.split(r"(?m)^\[ Context '([^']+)'[^\n]*\n", dialplan)
    contexts = dict(zip(sections[1::2], sections[2::2], strict=True))
    state: dict[str, str | None] = {}
    for trunk, accounts in targets.items():
        incoming = contexts.get(f"from-{trunk}", "")
        outgoing = contexts.get(f"out-{trunk}", "")
        provisioned = bool(trunk in loaded and incoming and outgoing)
        # Provisioning must precede registration: the module needs its credentials first.
        state[f"voice:trunk:{trunk}"] = "1" if provisioned else None
        for name, binding in accounts.items():
            extension, username = binding.split(":")
            browser = contexts.get(f"from-{username}", "")
            contacts_for_user = re.escape(
                f"Set(VOICE_CONTACTS=${{PJSIP_DIAL_CONTACTS({username})}})"
            )
            ring = re.escape("Dial(${VOICE_CONTACTS},45,i)")
            route = (
                rf"'{extension}'\s+=>\s+1\. {contacts_for_user}[^\n]*\n"
                rf"\s+2\. GotoIf\([^\n]*\n\s+3\. {ring}"
            )
            if (
                not provisioned
                or username not in loaded
                or not re.search(route, incoming)
                or f"Set(CALLERID(num)={extension})" not in browser
                or f"Goto(out-{trunk},${{EXTEN}},1)" not in browser
                or f"Dial(PJSIP/${{EXTEN}}@{trunk}," not in outgoing
            ):
                state[name] = "routes_pending"
            else:
                state[name] = binding if trunk in registered else "trunk_unregistered"
    return state


async def main() -> None:
    marker = ROOT / "voice-sync.enabled"
    if not marker.is_file():
        raise RuntimeError("Enable sync only on a dedicated gateway")
    settings = get_settings()
    key = settings.voice_gateway_secret
    server = settings.voice_wg_public_key
    if server or (ROOT / "voice-tunnels.json").exists():
        replace("voice-tunnels.json", "[]")
    if not settings.voice_enabled:
        await asyncio.to_thread(apply, "", "")
        # Stay healthy with an empty gateway: exiting would make restart=unless-stopped
        # reload Asterisk forever, while a missing heartbeat would restart the gateway.
        while True:
            if os.environ.get("VOICE_SYNC_DIR"):
                replace("heartbeat", str(time.monotonic()))
            await asyncio.sleep(5)
    previous = None
    known: set[str] = set()
    redis = None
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
                current.update(f"voice:trunk:{trunk}" for trunk in targets)
                removed = known - current
                if removed:
                    generations = {k.removesuffix(":ready") for k in removed}
                    await redis.delete(*(removed | generations))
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
                endpoints = await asyncio.to_thread(cli, "pjsip list endpoints")
                dialplan = await asyncio.to_thread(cli, "dialplan show")
                state = gateway_state(targets, contacts, endpoints, dialplan)
                async with redis.pipeline() as pipe:
                    for name, value in state.items():
                        if value is None:
                            pipe.delete(name)
                        else:
                            pipe.set(name, value, ex=20)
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
                if redis and known:
                    with suppress(Exception):
                        await redis.delete(*known)
                if server:
                    replace("voice-tunnels.json", "[]")
                await asyncio.to_thread(apply, "", "")
            await asyncio.sleep(5)
    finally:
        if redis and known:
            with suppress(Exception):
                await redis.delete(*known)
        if server:
            replace("voice-tunnels.json", "[]")
        await asyncio.to_thread(apply, "", "")


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(main())
    except Exception:
        raise SystemExit("SS-VOICE-0003: check gateway configuration and connections") from None
