import io
import os
import re
import secrets
import subprocess
import tarfile
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import SecretStr

from app import voice_sync
from app.services.voice_gateway import render_gateway


def secret():
    return SecretStr(secrets.token_hex(32))


def test_gateway_isolation():
    tenant, host, user, module_key = uuid4(), uuid4(), uuid4(), uuid4()
    operators = {"101": (user, secret())}
    peers, routes = render_gateway(tenant, host, secret(), operators, module_key=module_key)
    assert "callerid=<101>" in peers and "password=" not in routes
    trunk = peers.split("]", 1)[0][1:]
    assert f"Goto(out-{trunk},${{EXTEN}},1)" in routes
    assert f"Dial(PJSIP/${{EXTEN}}@{trunk},60,i)" in routes
    assert "Dial(PJSIP/${EXTEN}@trunk," not in routes
    aors = re.findall(r"^\[([a-z0-9]+)\]\(voice-aor\)$", peers, re.M)
    assert len(aors) == 2
    for name in aors:
        block = peers.split(f"[{name}](voice-aor)", 1)[1].split("\n[", 1)[0]
        assert ("max_contacts=5" in block) == name.startswith("b")
        assert ("remove_existing=no" in block) == name.startswith("b")
        assert ("qualify_frequency=20" in block) == name.startswith("b")
        if name.startswith("b"):
            assert f"exten => 101,1,Set(VOICE_CONTACTS=${{PJSIP_DIAL_CONTACTS({name})}})" in routes
            assert "same => n,GotoIf($[${LEN(${VOICE_CONTACTS})} = 0]?offline)" in routes
            assert "same => n(offline),Hangup(20)" in routes
            assert "same => n,Dial(${VOICE_CONTACTS},45,i)" in routes
            assert f"Dial(PJSIP/{name}," not in routes
    assert peers.count("from_domain=voice.sedasanj.ir") == 1
    assert "from_domain=voice.sedasanj.ir\ncallerid=<101>" in peers
    for other in [(uuid4(), host), (tenant, uuid4())]:
        _, other_routes = render_gateway(*other, secret(), operators, module_key=module_key)
        contexts = {line for line in routes.splitlines() if line.startswith("[")}
        assert contexts.isdisjoint(other_routes.splitlines())
    for number in ["000", "110", "112", "115", "125", "911", "999", "00", "101\n[default]", "*21"]:
        with pytest.raises(ValueError):
            render_gateway(
                tenant, host, secret(), {number: (user, secret())}, module_key=module_key
            )
    with pytest.raises(ValueError):
        render_gateway(
            tenant, host, SecretStr("bad\ncontext=default"), operators, module_key=module_key
        )


def test_browser_routes_match_on_all_hops():
    engine = Path(__file__).parents[2] / "module-engine"
    _, routes = render_gateway(uuid4(), uuid4(), secret(), {}, module_key=uuid4())
    agent = (engine / "voice-agent/extensions.conf").read_text()
    local = (engine / "src/VoiceLocalPeer.php").read_text()
    guards = [line for line in routes.splitlines() if 'REGEX("' in line]
    assert len(guards) == 2
    for hop in (agent.split("[from-local]")[0], local):
        assert "exten => _[+0-9]!,1," in hop
        assert all(line.split("GotoIf(")[1] in hop for line in guards)
    assert agent.count("same => n,Hangup()\nsame => n(deny),Hangup(21)") == 2
    assert 'REGEX("^[1-9][0-9]{1,7}$" ${EXTEN})' in agent.split("[from-local]")[1]
    valid, blocked = [line.split('"')[1] for line in guards]

    def permitted(dest):
        return re.search(valid, dest) and not re.search(blocked, dest)

    for dest in ["101", "02155555555", "+982155555555", "0098"]:
        assert permitted(dest)
    for dest in [
        "0",
        "000",
        "*#",
        "++1",
        "*911#",
        "+00115",
        "125",
        "999",
        "+999",
        "123&456",
        "1@pbx",
        "1,2",
        "1" * 33,
    ]:
        assert not permitted(dest)


@pytest.mark.skipif(not os.getenv("VOICE_LAB"), reason="requires Docker Asterisk 20")
def test_gateway_asterisk():
    trunk_secret = secret()
    peers, routes = render_gateway(
        uuid4(),
        uuid4(),
        trunk_secret,
        {"101": (uuid4(), secret())},
        module_key=uuid4(),
    )
    trunk = peers.split("]", 1)[0][1:]
    source = Path(__file__).parents[2] / "module-engine/src/VoiceTrunk.php"
    php = (
        source.read_text()
        + """
    echo VoiceTrunk::render(['domain'=>'voice.sedasanj.ir','address'=>'10.203.0.2',
        'username'=>'USER','password'=>'PASSWORD']);
    """.replace("USER", trunk).replace("PASSWORD", trunk_secret.get_secret_value())
    )
    client = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--user",
            "1000:1000",
            "-i",
            "php:7.4-cli",
            "php",
        ],
        input=php,
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    ).stdout
    peers += "\n[voice-private]\ntype=transport\nprotocol=tcp\nbind=127.0.0.1:15063\n"
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        for path in (Path(__file__).parents[1] / "deploy/voice/asterisk").glob("*.conf"):
            archive.add(path, arcname=path.name)
        for name, text in [
            ("voice-peers.conf", peers + "\n" + client.replace("voice.sedasanj.ir", "127.0.0.1")),
            ("voice-routes.conf", routes),
        ]:
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            archive.addfile(info, io.BytesIO(text.encode()))
    script = """
    cd /etc/asterisk
    tar xf -
    mkdir -p keys
    openssl req -x509 -nodes -newkey rsa:2048 -subj /CN=127.0.0.1 \
      -addext subjectAltName=IP:127.0.0.1 \
      -keyout keys/voice-key.pem -out keys/voice-fullchain.pem 2>/dev/null
    sed -i 's/expiration=180/expiration=180\\nmax_random_initial_delay=1/' voice-peers.conf
    asterisk -f >/tmp/boot 2>&1 &
    sleep 2
    asterisk -rx 'core waitfullybooted'
    asterisk -rx 'pjsip show endpoints'
    asterisk -rx 'pjsip show transports'
    for id in $(sed -n 's/^aors=//p' voice-peers.conf); do
      asterisk -rx "pjsip show endpoint $id" |
        grep -E 'media_encryption |allow_transfer |direct_media |from_domain '
    done
    asterisk -rx 'core show function PJSIP_DIAL_CONTACTS' | grep -q 'PJSIP_DIAL_CONTACTS'
    asterisk -rx 'dialplan show'
    asterisk -rx 'http show status'
    sleep 2
    asterisk -rx 'pjsip qualify sedasanj-voice'
    sleep 2
    asterisk -rx 'pjsip show registrations'
    asterisk -rx 'pjsip show contacts'
    asterisk -rx 'pjsip show aor sedasanj-voice'
    asterisk -rx 'pjsip show transport sedasanj-voice-tcp' | grep -q '127.0.0.1:15062'
    """
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network",
            "none",
            "--user",
            "asterisk",
            "--entrypoint",
            "sh",
            "andrius/asterisk:20",
            "-ec",
            script,
        ],
        input=data.getvalue(),
        capture_output=True,
        timeout=30,
        check=True,
    )
    output = result.stdout.decode()
    assert "voice-wss" in output and "voice-private" in output and "/ws" in output
    # Three endpoints are listed once; later per-AOR checks validate the contacts directly.
    assert "Objects found: 3" in output
    assert "Registered" in output and f"{trunk}/sip:" in output
    assert any(
        line.strip().startswith("Contact:  sedasanj-voice/sip:127.0.0.1:15063;")
        and "Avail" in line.split()
        for line in output.splitlines()
    )
    fields = [line.split(":", 1)[-1].strip() for line in output.splitlines()]
    assert "dtls" in fields and "sdes" in fields
    for field in ("allow_transfer", "direct_media"):
        values = [line.split(":")[-1].strip() for line in output.splitlines() if field in line]
        assert values == ["false", "false", "false"]
    for line in peers.splitlines():
        if line.startswith("aors="):
            assert line[5:] in output.split("Objects found:")[0]
    assert f"Dial(PJSIP/${{EXTEN}}@{trunk}" in output and "Dial(${VOICE_CONTACTS},45,i)" in output
    assert re.search(r"from_domain\s+: voice\.sedasanj\.ir", output)
    browser = next(line[5:] for line in peers.splitlines() if line.startswith("aors=b"))
    binding = f"101:{browser}"
    state = voice_sync.gateway_state({trunk: {"account:ready": binding}}, output, output, output)
    assert state["account:ready"] == binding
