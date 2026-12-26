from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEPLOY = REPO / "scripts" / "deploy.sh"

_TREE = (
    "pyproject.toml",
    "README.md",
    "apps/api/app/main.py",
    "scripts/seed.py",
    "deploy/Dockerfile.api",
    "deploy/Dockerfile.web",
    "deploy/Dockerfile.postgres",
    "deploy/apt-debian-mirrors.sh",
    "deploy/postgres/healthcheck.sh",
    "deploy/web-server.mjs",
    "web/shared/package.json",
    "web/client/index.html",
    "web/admin/index.html",
    "mcp/log_server/main.py",
)


def _fake_tree(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for name in _TREE:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {name}\n")
    scripts = root / "scripts"
    scripts.mkdir(exist_ok=True)
    (scripts / "deploy.sh").write_text(DEPLOY.read_text())
    return root


def _stub(bin_dir: Path, name: str, body: str) -> None:
    path = bin_dir / name
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o755)


def _deploy(root: Path, tmp_path: Path, *args: str, env: dict[str, str] | None = None) -> list[str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    log = tmp_path / "docker.log"
    _stub(
        bin_dir,
        "docker",
        'printf "%s\\n" "$*" >> "$DOCKER_LOG"\n'
        'printf "%s\\n" "$COMPOSE_FILE" >> "$DOCKER_LOG.files"\n'
        'case "$*" in\n'
        '  "image inspect "*) exit 1 ;;\n'
        '  "compose --profile platform-backup config --format json") echo \'{"services": {}}\' ;;\n'
        "esac\n"
        "exit 0\n",
    )
    # The database budget checker is fed by the config stub above; skip the real one.
    _stub(bin_dir, "python3", "cat >/dev/null\n")

    environment = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "DOCKER_LOG": str(log),
        "VOICE_ENABLED": "false",
        "VOICE_ACME_EMAIL": "",
        "COMPOSE_FILE": "compose.yml",
        "PLATFORM_BACKUP_SPOOL": str(tmp_path / "backup"),
    }
    environment.pop("DEPLOY_PULL_POLICY", None)
    environment.pop("COMPOSE_BAKE", None)
    environment.update(env or {})

    result = subprocess.run(
        ["bash", str(root / "scripts" / "deploy.sh"), *args],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert result.returncode == 0, result.stderr
    return log.read_text().splitlines()


def test_deploy_builds_missing_images_and_never_pulls(tmp_path) -> None:
    root = _fake_tree(tmp_path)

    calls = _deploy(root, tmp_path)

    assert any(call.startswith("compose build ") for call in calls)
    assert calls[-1] == "compose up -d --no-build --pull never --remove-orphans"


def test_deploy_honours_the_pull_policy_override(tmp_path) -> None:
    root = _fake_tree(tmp_path)

    calls = _deploy(root, tmp_path, env={"DEPLOY_PULL_POLICY": "missing"})

    assert calls[-1] == "compose up -d --no-build --pull missing --remove-orphans"


def test_voice_tunnel_overlay(tmp_path: Path) -> None:
    root = _fake_tree(tmp_path)
    calls = _deploy(root, tmp_path, env={"VOICE_ENABLED": "true", "VOICE_WG_PUBLIC_KEY": "test"})
    assert any(c.startswith("compose build ") and "voice-edge" in c for c in calls)
    assert all(
        c.endswith(":voice/tunnel.yml")
        for c in (tmp_path / "docker.log.files").read_text().splitlines()
    )


def test_voice_deploy_uses_both_overlays_for_build_budget_and_up(tmp_path: Path) -> None:
    root = _fake_tree(tmp_path)
    calls = _deploy(root, tmp_path, env={"VOICE_ENABLED": "true"})
    assert any(c.startswith("compose build ") and "voice-gateway" in c for c in calls)
    assert calls[-1].startswith("compose up -d")
    assert set((tmp_path / "docker.log.files").read_text().splitlines()) == {
        "compose.yml:voice/gateway.yml:voice/turn.yml"
    }


def test_coturn_retains_only_bind_capability() -> None:
    turn = (REPO / "deploy" / "voice" / "turn.yml").read_text()
    assert "cap_drop: [ALL]" in turn
    assert "cap_add: [NET_BIND_SERVICE]" in turn
    assert "no-new-privileges:true" in turn


def test_voice_logs_exclude_raw_requests_and_daemon_output() -> None:
    voice = REPO / "deploy" / "voice"
    challenge = (voice / "challenge.conf").read_text()
    assert "error_log /dev/null;" in challenge
    fields = challenge.split("log_format challenge", 1)[1].split(";", 1)[0]
    assert set(re.findall(r"\$\w+", fields)) == {"$level", "$domain", "$status"}
    assert (
        "exec turnserver -c /tmp/turnserver.conf >/dev/null 2>&1" in (voice / "turn.sh").read_text()
    )
    gateway = (voice / "asterisk" / "gateway.py").read_text()
    assert "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL" in gateway


def test_voice_acme_overlay_is_last(tmp_path: Path) -> None:
    root = _fake_tree(tmp_path)
    _deploy(root, tmp_path, env={"VOICE_ENABLED": "true", "VOICE_ACME_EMAIL": "ops@example.org"})
    assert set((tmp_path / "docker.log.files").read_text().splitlines()) == {
        "compose.yml:voice/gateway.yml:voice/turn.yml:voice/acme.yml"
    }


def test_build_only_does_not_start(tmp_path) -> None:
    root = _fake_tree(tmp_path)

    calls = _deploy(root, tmp_path, "--build-only")

    assert any(call.startswith("compose build ") for call in calls)
    assert not any(call.startswith("compose up") for call in calls)


def test_asr_image_tracks_sibling_service_and_provisioner(tmp_path: Path) -> None:
    root = _fake_tree(tmp_path)
    for name in ("asr_service/services/tinyasr.py", "docker/provision-tinyasr-en-fa.py"):
        source = root.parent / "aiservice" / name
        source.parent.mkdir(parents=True)
        source.write_text("# changed\n")
        calls = _deploy(root, tmp_path, "--build-only")
        assert any(c.startswith("compose build ") and "worker-asr" in c.split() for c in calls)
    assert len({c for c in calls if c.startswith("image inspect sedasanj/asr:")}) == 2
    assert len({c for c in calls if c.startswith("image inspect sedasanj/api-base:")}) == 1


def test_tinyasr_check_rejects_missing_package(monkeypatch) -> None:
    import runpy

    import pytest

    from worker_asr import engine

    def missing() -> None:
        raise ImportError("missing package")

    monkeypatch.setattr(engine, "_import_asr_service", missing)
    with pytest.raises(RuntimeError, match="ASR-TINYASR-0001"):
        runpy.run_path(str(REPO / "scripts" / "check_tinyasr.py"), run_name="__main__")
