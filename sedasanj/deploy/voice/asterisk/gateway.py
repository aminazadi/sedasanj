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
    tls = Path("/certs/current") if os.getenv("VOICE_AUTO_TLS") else Path("/tls")
    prefix = "" if os.getenv("VOICE_AUTO_TLS") else "voice-"
    for name in ("fullchain.pem", "key.pem"):
        if not os.access(tls / (prefix + name), os.R_OK):
            raise SystemExit("SS-VOICE-0003: check read access to gateway TLS files")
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
permit=core stop when convenient
permit=pjsip show transports
permit=http show status
""",
        "modules.conf": Path("modules.ini").read_text(),
        "rtp.conf": f"""[general]
rtpstart=10000
rtpend=11999
icesupport=yes
strictrtp=no
ice_deny=0.0.0.0/0
ice_permit={private}/32
[ice_host_candidates]
{private} => {public}
""",
    }
    tunnel = os.getenv("VOICE_TUNNEL") == "1"
    if tunnel:
        files["rtp.conf"] = files["rtp.conf"].split("[ice_host_candidates]")[0]
    for name in ("http.conf", "pjsip.conf", "extensions.conf"):
        text = Path(name).read_text().replace("/etc/asterisk/keys/voice-", f"{tls}/{prefix}")
        text = text.replace("#tryinclude voice-", f"#tryinclude {RUN}/voice-")
        text = text.replace("127.0.0.1:8089", f"{private}:8089")
        if tunnel and name == "pjsip.conf":
            start = text.index("[voice-tls]")
            end = text.index("[voice-aor]")
            text = (
                text[:start]
                + """[voice-private]
type=transport
protocol=tcp
bind=10.203.0.1:5062
symmetric_transport=yes

"""
                + text[end:]
            )
            text = text.replace(
                "transport=voice-tls",
                "transport=voice-private\nmedia_address=10.203.0.1\nbind_rtp_to_media_address=yes\nice_support=no",
            )
            text = text.replace(
                "webrtc=yes", f"webrtc=yes\nmedia_address={private}\nbind_rtp_to_media_address=yes"
            )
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
    for name in (
        "voice-sync.enabled",
        "heartbeat",
        "voice-peers.conf",
        "voice-routes.conf",
        # A killed Asterisk leaves its console socket and pid file behind, and the
        # next start refuses to boot without this cleanup.
        "asterisk.ctl",
        "asterisk.pid",
    ):
        (RUN / name).unlink(missing_ok=True)
    current = Path("/certs/current")
    generation = current.resolve() if os.getenv("VOICE_AUTO_TLS") else None
    configure()
    command = ["asterisk", "-C", str(CONFIG / "asterisk.conf")]
    with subprocess.Popen(
        [*command, "-fn"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    ) as server:
        signal.signal(signal.SIGTERM, lambda *_: server.terminate())
        try:
            while server.poll() is None and not (RUN / "asterisk.ctl").is_socket():
                time.sleep(0.1)
            subprocess.run(
                [*command, "-rx", "core waitfullybooted"],
                check=True,
                timeout=20,
                capture_output=True,
            )
            print(
                '{"service":"voice-gateway","level":"info","message":"Gateway booted"}', flush=True
            )
            (RUN / "voice-sync.enabled").touch()
            started = time.monotonic()
            seen = False
            while server.poll() is None:
                try:
                    last = float((RUN / "heartbeat").read_text())
                except (FileNotFoundError, ValueError):
                    last = None
                fresh = last is not None and 0 <= time.monotonic() - last < 20
                seen = seen or fresh
                # voice-sync starts only after this container is healthy, so the
                # first heartbeat needs a startup grace period; later gaps mean it died.
                if seen and not fresh:
                    raise SystemExit("SS-VOICE-0003: restart voice-sync; account lease expired")
                if not seen and time.monotonic() - started >= 180:
                    raise SystemExit("SS-VOICE-0003: restart voice-sync; no heartbeat")
                if generation and current.resolve() != generation:
                    subprocess.run(
                        [*command, "-rx", "core stop when convenient"],
                        timeout=5,
                        capture_output=True,
                    )
                    generation = None
                time.sleep(1)
            if server.returncode:
                raise SystemExit("SS-VOICE-0003: check gateway configuration and TLS mounts")
        finally:
            (RUN / "voice-sync.enabled").unlink(missing_ok=True)
            server.kill()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(
            "SS-VOICE-0003: check gateway configuration and TLS mounts"
            f" ({type(error).__name__})"
        ) from None
