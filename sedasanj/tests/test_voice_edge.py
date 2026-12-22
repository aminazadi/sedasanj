import base64
import json
import os
import runpy
from pathlib import Path
from unittest.mock import Mock

import pytest

VOICE = Path(__file__).resolve().parents[1] / "deploy/voice"
EDGE = runpy.run_path(str(VOICE / "edge/edge.py"))


def test_edge_lease_expiry_and_revocation(tmp_path, monkeypatch):
    path = tmp_path / "snapshot"
    key = base64.b64encode(b"x" * 32).decode()
    record = {
        "username": "t" + "a" * 32,
        "address": "10.203.1.4",
        "public_key": key,
        "expires_at": 110,
    }
    path.write_text(json.dumps([record]))
    os.utime(path, (100, 100))
    read = EDGE["peers"]
    live = read(path, 101, "server")
    assert live == {key: ("10.203.1.4", 110)}
    assert read(path, 110, "server") == {}
    assert read(path, 116, "server") == {}
    reconcile = EDGE["reconcile"]
    run = Mock()
    monkeypatch.setitem(reconcile.__globals__, "run", run)
    monkeypatch.setattr(EDGE["time"], "time", lambda: 101)
    reconcile({}, live)
    assert run.call_args_list[0].args[-1] == "10.203.1.4/32"
    assert "9000ms" in run.call_args.kwargs["data"]
    run.reset_mock()
    reconcile(live, {key: ("10.203.1.4", 115)})
    assert run.call_count == 1 and run.call_args.args[0] == "nft"
    reconcile(live, {})
    assert run.call_args_list[-2].args[-1] == "remove"
    assert run.call_args.kwargs["data"] == "flush set inet voice live\n"
    for address in ("10.203.0.1", "172.29.47.88", "10.203.1.4"):
        path.write_text(json.dumps([record, dict(record, address=address)]))
        os.utime(path, (100, 100))
        with pytest.raises(ValueError):
            read(path, 101, "server")


def test_private_gateway(tmp_path, monkeypatch):
    configure = runpy.run_path(str(VOICE / "asterisk/gateway.py"))["configure"]
    monkeypatch.chdir(VOICE / "asterisk")
    monkeypatch.setitem(configure.__globals__, "CONFIG", tmp_path)
    monkeypatch.setenv("VOICE_TUNNEL", "1")
    monkeypatch.setenv("VOICE_PRIVATE_IP", "172.31.203.2")
    monkeypatch.setenv("VOICE_PUBLIC_IP", "192.0.2.1")
    monkeypatch.setattr(os, "access", lambda *args: True)
    configure()
    sip = (tmp_path / "pjsip.conf").read_text()
    assert "5061" not in sip and "voice-tls" not in sip
    assert "bind=10.203.0.1:5062" in sip and "media_encryption=sdes" in sip
    assert "transport=voice-private\nmedia_address=10.203.0.1" in sip
    assert "192.0.2.1" not in (tmp_path / "rtp.conf").read_text()
    assert "policy drop" in EDGE["RULES"] and "@live" in EDGE["RULES"]
