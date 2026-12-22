import os
import signal
import subprocess
import time
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path

RUN = Path("/run/voice")
CONFIG = Path("/tmp/asterisk")


def configure() -> None:
    public = IPv4Address(os.environ["VOICE_PUBLIC_IP"])
    private = IPv4Address(os.environ.get("VOICE_PRIVATE_IP", "172.29.47.88"))
    network = IPv4Network(f"{private}/24", strict=False)
    for name in ("voice-fullchain.pem", "voice-key.pem"):
        if not os.access(f"/tls/{name}", os.R_OK):
            raise SystemExit(f"SS-VOICE-0003: check read access to /tls/{name}")
    CONFIG.mkdir(exist_ok=True)
    files = {
        "asterisk.conf": f"""[directories]
astetcdir => {CONFIG}
astrundir => {RUN}
astdbdir => /tmp
astcachedir => /tmp
astlogdir => /tmp
[options]
disable_remote_console_shell=yes
[files]
astctlpermissions=0600
""",
        "cli_permissions.conf": """[general]
default_perm=deny
[asterisk]
permit=dialplan reload
permit=module reload res_pjsip.so
permit=pjsip show contacts
permit=pjsip list endpoints
permit=dialplan show
permit=core waitfullybooted
permit=pjsip show transports
permit=http show status
""",
        "modules.conf": Path("modules.ini").read_text(),
        "rtp.conf": f"""[general]
rtpstart=10000
rtpend=11999
icesupport=yes
ice_deny=0.0.0.0/0
ice_permit={private}/32
[ice_host_candidates]
{private} => {public}
""",
    }
    for name in ("http.conf", "pjsip.conf", "extensions.conf"):
        text = Path(name).read_text().replace("/etc/asterisk/keys/", "/tls/")
        text = text.replace("#tryinclude voice-", f"#tryinclude {RUN}/voice-")
        text = text.replace("127.0.0.1:8089", f"{private}:8089")
        files[name] = text.replace(
            "bind=0.0.0.0:5061",
            f"bind={private}:5061\nlocal_net={network}\nexternal_media_address={public}"
            f"\nexternal_signaling_address={public}",
        )
    for name, content in files.items():
        temp = CONFIG / f".{name}"
        temp.write_text(content)
        temp.replace(CONFIG / name)


def main() -> None:
    os.umask(0o077)
    for name in ("voice-sync.enabled", "heartbeat", "voice-peers.conf", "voice-routes.conf"):
        (RUN / name).unlink(missing_ok=True)
    configure()
    command = ["asterisk", "-C", str(CONFIG / "asterisk.conf")]
    with subprocess.Popen([*command, "-fn"]) as server:
        signal.signal(signal.SIGTERM, lambda *_: server.terminate())
        try:
            while server.poll() is None and not (RUN / "asterisk.ctl").is_socket():
                time.sleep(0.1)
            subprocess.run([*command, "-rx", "core waitfullybooted"], check=True, timeout=20)
            (RUN / "voice-sync.enabled").touch()
            started = time.monotonic()
            while server.poll() is None:
                try:
                    last = float((RUN / "heartbeat").read_text())
                except FileNotFoundError:
                    last = started
                if not 0 <= time.monotonic() - last < 20:
                    raise SystemExit("SS-VOICE-0003: restart voice-sync; account lease expired")
                time.sleep(1)
            raise SystemExit(server.returncode)
        finally:
            (RUN / "voice-sync.enabled").unlink(missing_ok=True)
            server.kill()


if __name__ == "__main__":
    main()
