import io
import os
import secrets
import subprocess
import tarfile
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import SecretStr

from app.services.voice_gateway import render_gateway


def secret():
    return SecretStr(secrets.token_hex(32))


def test_gateway_isolation():
    tenant, host, user, module_key = uuid4(), uuid4(), uuid4(), uuid4()
    operators = {"101": (user, secret())}
    peers, routes = render_gateway(tenant, host, secret(), operators, module_key=module_key)
    assert "callerid=<101>" in peers and "password=" not in routes
    assert "exten => 101," in routes and "_0" not in routes
    for other in [(uuid4(), host), (tenant, uuid4())]:
        _, other_routes = render_gateway(*other, secret(), operators, module_key=module_key)
        contexts = {line for line in routes.splitlines() if line.startswith("[")}
        assert contexts.isdisjoint(other_routes.splitlines())
    for number in ["110", "112", "115", "125", "911", "00", "101\n[default]", "*21"]:
        with pytest.raises(ValueError):
            render_gateway(
                tenant, host, secret(), {number: (user, secret())}, module_key=module_key
            )
    with pytest.raises(ValueError):
        render_gateway(
            tenant, host, SecretStr("bad\ncontext=default"), operators, module_key=module_key
        )


@pytest.mark.skipif(not os.getenv("VOICE_LAB"), reason="requires Docker Asterisk 20")
def test_gateway_asterisk():
    trunk_secret = secret()
    peers, routes = render_gateway(
        uuid4(),
        uuid4(),
        trunk_secret,
        {"101": (uuid4(), secret())},
        module_key=uuid4(),
        domestic=True,
    )
    trunk = peers.split("]", 1)[0][1:]
    source = Path(__file__).parents[2] / "module-engine/src/VoiceTrunk.php"
    php = (
        source.read_text()
        + """
    echo VoiceTrunk::render(['host_uuid'=>'lab','domain'=>'voice.sedasanj.ir',
        'expires_at'=>time()+120,'username'=>'USER','password'=>'PASSWORD'],
        'lab','/etc/ssl/certs/ca-certificates.crt');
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
    ).stdout.replace("/etc/ssl/certs/ca-certificates.crt", "/etc/asterisk/keys/voice-fullchain.pem")
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        for path in (Path(__file__).parents[1] / "deploy/voice/asterisk").glob("*.conf"):
            archive.add(path, arcname=path.name)
        for name, text in [
            ("voice-peers.conf", peers + "\n" + client),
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
    sed -i 's/voice\\.sedasanj\\.ir/127.0.0.1/g' voice-peers.conf
    sed -i 's/expiration=180/expiration=180\\nmax_random_initial_delay=1/' voice-peers.conf
    asterisk -f >/tmp/boot 2>&1 &
    sleep 2
    asterisk -rx 'core waitfullybooted'
    asterisk -rx 'pjsip show endpoints'
    asterisk -rx 'pjsip show transports'
    for id in $(sed -n 's/^aors=//p' voice-peers.conf); do
      asterisk -rx "pjsip show endpoint $id" |
        grep -E 'media_encryption |allow_transfer |direct_media '
    done
    asterisk -rx 'dialplan show'
    asterisk -rx 'http show status'
    sleep 2
    asterisk -rx 'pjsip qualify sedasanj-voice'
    sleep 2
    asterisk -rx 'pjsip show registrations'
    asterisk -rx 'pjsip show contacts'
    asterisk -rx 'pjsip show aor sedasanj-voice'
    grep -q "Transport 'sedasanj-voice-tls'.* - OK" /tmp/boot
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
    assert "voice-wss" in output and "voice-tls" in output and "/ws" in output
    assert output.count("Objects found: 3") >= 2
    assert "Registered" in output and f"{trunk}/sip:" in output
    assert any(
        line.strip().startswith("Contact:  sedasanj-voice/sip:127.0.0.1:5061;")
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
    assert "_0[1-9]XXXXXXXXX" in output and "Dial(PJSIP/b" in output
