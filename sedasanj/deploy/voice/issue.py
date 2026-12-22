import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OWNERS = {"voice": (1000, 999), "turn": (65534, 65534)}
EXPORT = Path("/export")


def validate(directory: Path, domain: str) -> None:
    chain = directory / "fullchain.pem"
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(chain, directory / "key.pem")
    subprocess.run(
        ["openssl", "x509", "-in", str(chain), "-checkend", "3600", "-noout"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["openssl", "verify", "-verify_hostname", domain, "-untrusted", str(chain), str(chain)],
        check=True,
        capture_output=True,
    )


def publish(name: str, source: Path) -> None:
    root = EXPORT / name
    current = root / "current"
    version = f"bundle-{(source / 'fullchain.pem').stat().st_mtime_ns}"
    if current.is_symlink() and os.readlink(current) == version:
        validate(current, f"{name}.sedasanj.ir")
        return
    with tempfile.TemporaryDirectory(dir=root) as stage:
        directory = Path(stage)
        for src, dst in (("fullchain.pem", "fullchain.pem"), ("privkey.pem", "key.pem")):
            shutil.copyfile(source / src, directory / dst)
        validate(directory, f"{name}.sedasanj.ir")
        for file in directory.iterdir():
            file.chmod(0o400)
            os.chown(file, *OWNERS[name])
        os.chown(directory, *OWNERS[name])
        target = root / version
        if not target.exists():
            directory.rename(target)
        else:
            validate(target, f"{name}.sedasanj.ir")
        link = root / ".next"
        link.unlink(missing_ok=True)
        link.symlink_to(version)
        link.replace(current)


def log(level: str, message: str) -> None:
    print(json.dumps({"service": "voice-certbot", "level": level, "message": message}), flush=True)


def main() -> None:
    if sys.argv[1:] == ["check"]:
        try:
            for name in OWNERS:
                validate(EXPORT / name / "current", f"{name}.sedasanj.ir")
        except Exception:
            raise SystemExit("SS-VOICE-0003: check TLS issuance and mounts") from None
        return
    while True:
        failed = False
        for name in OWNERS:
            domain = f"{name}.sedasanj.ir"
            try:
                subprocess.run(
                    [
                        "certbot", "certonly", "--non-interactive", "--agree-tos",
                        "--email", os.environ["VOICE_ACME_EMAIL"], "--webroot", "-w", "/webroot",
                        "--cert-name", domain, "-d", domain, "--keep-until-expiring",
                        "--key-type", "rsa", "--quiet", "--logs-dir", "/tmp/acme-logs",
                        "--max-log-backups", "0",
                    ],
                    check=True,
                    timeout=600,
                    capture_output=True,
                )
                publish(name, Path("/etc/letsencrypt/live") / domain)
                log("info", f"TLS certificate valid for {domain}")
            except Exception:
                failed = True
                log("error", f"SS-VOICE-0003: check DNS, HTTP-01 and TLS mounts for {domain}")
        time.sleep(3600 if failed else 43200)


if __name__ == "__main__":
    main()
