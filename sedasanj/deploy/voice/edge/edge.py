import base64
import json
import os
import re
import subprocess
import time
from ipaddress import IPv4Address
from pathlib import Path

SNAPSHOT = Path("/run/voice/voice-tunnels.json")
RULES = """table inet voice {
 set live { type ipv4_addr; flags timeout; timeout 15s; }
 chain forward { type filter hook forward priority filter; policy drop; }
 chain input {
  type filter hook input priority filter; policy drop;
  iifname "lo" accept
 iifname "wg0" ip saddr @live ip daddr 10.203.0.1 tcp dport 5062 accept
 iifname "wg0" ip saddr @live ip daddr 10.203.0.1 udp sport 32000-32199 udp dport 10000-11999 accept
  iifname "eth0" ip daddr 172.31.203.2 udp dport 51820 accept
  iifname "eth0" ip daddr 172.31.203.2 tcp dport 8089 accept
  iifname "eth0" ip daddr 172.31.203.2 udp sport 49160-50159 udp dport 10000-11999 accept
 }
 chain output {
  type filter hook output priority filter; policy drop;
  oifname "lo" accept
 oifname "wg0" ip daddr @live ip saddr 10.203.0.1 tcp sport 5062 ct state established accept
 oifname "wg0" ip daddr @live ip saddr 10.203.0.1 udp sport 10000-11999 udp dport 32000-32199 accept
  oifname "eth0" udp sport 51820 accept
  oifname "eth0" tcp sport 8089 ct state established accept
  oifname "eth0" udp sport 10000-11999 udp dport 49160-50159 accept
 }
}"""


def run(*args, data=None):
    return subprocess.run(
        args, input=data, text=True, check=True, capture_output=True, timeout=3
    ).stdout.strip()


def peers(path, now, server):
    with path.open() as stream:
        modified = os.fstat(stream.fileno()).st_mtime
        if not -1 <= now - modified < 15:
            return {}
        records = json.load(stream)
    if not isinstance(records, list):
        raise ValueError
    result = {}
    addresses = set()
    trunks = set()
    for record in records:
        key, address = record["public_key"], record["address"]
        trunk, expiry = record["username"], record["expires_at"]
        raw = base64.b64decode(key, validate=True)
        if (
            len(raw) != 32
            or base64.b64encode(raw).decode() != key
            or not any(raw)
            or key == server
            or key in result
            or address in addresses
            or trunk in trunks
            or not re.fullmatch("t[0-9a-f]{32}", trunk)
            or not isinstance(address, str)
            or not IPv4Address("10.203.0.2")
            <= IPv4Address(address)
            <= IPv4Address("10.203.255.254")
            or type(expiry) is not int
            or expiry > now + 90
        ):
            raise ValueError
        if expiry > now:
            addresses.add(address)
            trunks.add(trunk)
            result[key] = (address, min(expiry, modified + 15))
    return result


def reconcile(current, desired):
    current = {k: v[0] for k, v in current.items()}
    deadlines = desired
    desired = {k: v[0] for k, v in deadlines.items()}
    changes = [("peer", key, "remove") for key in current.keys() - desired.keys()]
    changes.extend(
        ("peer", key, "allowed-ips", f"{address}/32")
        for key, address in desired.items()
        if current.get(key) != address
    )
    for i in range(0, len(changes), 128):
        run("wg", "set", "wg0", *(arg for change in changes[i : i + 128] for arg in change))
    now = time.time()
    live = [
        f"{ip} timeout {int((deadline - now) * 1000)}ms"
        for ip, deadline in deadlines.values()
        if deadline - now >= 0.01
    ]
    update = "flush set inet voice live\n"
    if live:
        update += "add element inet voice live { " + ", ".join(live) + " }\n"
    run("nft", "-f", "-", data=update)


def main():
    server = os.environ["VOICE_WG_PUBLIC_KEY"]
    if set(os.listdir("/sys/class/net")) - {"eth0", "lo", "wg0"} or "172.31.203.2/29" not in run(
        "ip", "-4", "addr", "show", "eth0"
    ):
        raise ValueError
    if "wg0" in run("wg", "show", "interfaces").split():
        run("ip", "link", "delete", "wg0")
    if "table inet voice" in run("nft", "list", "tables").splitlines():
        run("nft", "delete", "table", "inet", "voice")
    run("ip", "link", "add", "wg0", "type", "wireguard")
    try:
        run("nft", "-f", "-", data=RULES)
        run("wg", "set", "wg0", "private-key", "/run/wg-private", "listen-port", "51820")
        if run("wg", "show", "wg0", "public-key") != server:
            raise ValueError
        run("ip", "address", "add", "10.203.0.1/16", "dev", "wg0")
        run("ip", "link", "set", "wg0", "mtu", "1280", "up")
        current = {}
        while True:
            try:
                desired = peers(SNAPSHOT, time.time(), server)
            except (OSError, ValueError, TypeError, KeyError):
                desired = {}
            if desired != current:
                reconcile(current, desired)
                current = desired
            time.sleep(1)
    finally:
        run("ip", "link", "delete", "wg0")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit(
            "SS-VOICE-0003: check WireGuard keys, kernel support and network isolation"
        ) from None
