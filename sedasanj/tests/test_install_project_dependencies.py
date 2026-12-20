from __future__ import annotations

import subprocess
from pathlib import Path

from scripts import install_project_dependencies as installer

REPO = Path(__file__).resolve().parents[1]


def test_index_urls_are_ordered_and_deduplicated(monkeypatch) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://primary.example/simple/")
    monkeypatch.setenv(
        "PIP_FALLBACK_INDEX_URLS",
        "https://fallback.example/simple/ https://primary.example/simple/",
    )

    assert installer._index_urls() == [
        "https://primary.example/simple/",
        "https://fallback.example/simple/",
    ]


def test_install_retries_each_index_without_extra_indexes(monkeypatch) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://primary.example/simple/")
    monkeypatch.setenv(
        "PIP_FALLBACK_INDEX_URLS",
        "https://fallback.example/simple/",
    )
    monkeypatch.setenv("PIP_EXTRA_INDEX_URL", "https://unsafe.example/simple/")
    monkeypatch.delenv("PIP_CACHE_DIR", raising=False)
    calls: list[tuple[list[str], dict[str, str]]] = []

    def run(command, *, check, env):
        calls.append((command, env))
        return subprocess.CompletedProcess(command, 1 if len(calls) == 1 else 0)

    monkeypatch.setattr(installer.subprocess, "run", run)

    installer._install(["fastapi>=0.115.0"], allow_source=False)

    assert len(calls) == 2
    assert calls[0][0][calls[0][0].index("--index-url") + 1] == ("https://primary.example/simple/")
    assert calls[1][0][calls[1][0].index("--index-url") + 1] == ("https://fallback.example/simple/")
    assert all("PIP_EXTRA_INDEX_URL" not in environment for _, environment in calls)
    assert all("--only-binary=:all:" in command for command, _ in calls)
    assert all("--no-cache-dir" in command for command, _ in calls)


def test_install_keeps_the_pip_cache_when_a_cache_directory_is_mounted(monkeypatch) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://primary.example/simple/")
    monkeypatch.setenv("PIP_FALLBACK_INDEX_URLS", "")
    monkeypatch.setenv("PIP_CACHE_DIR", "/root/.cache/pip")
    calls: list[list[str]] = []

    def run(command, *, check, env):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(installer.subprocess, "run", run)

    installer._install(["fastapi>=0.115.0"], allow_source=False)

    assert len(calls) == 1
    assert "--no-cache-dir" not in calls[0]


def test_install_fails_after_all_indexes_fail(monkeypatch, capsys) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://primary.example/simple/")
    monkeypatch.setenv("PIP_FALLBACK_INDEX_URLS", "")

    def run(command, *, check, env):
        return subprocess.CompletedProcess(command, 2)

    monkeypatch.setattr(installer.subprocess, "run", run)

    try:
        installer._install(["fastapi>=0.115.0"], allow_source=True)
    except subprocess.CalledProcessError as error:
        assert error.returncode == 2
        assert "--only-binary=:all:" not in error.cmd
    else:
        raise AssertionError("expected dependency installation to fail")

    assert "SS-DEP-0001" in capsys.readouterr().err


def test_explicit_wheel_and_build_tools_use_fallback(monkeypatch) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://primary.example/simple/")
    monkeypatch.setenv("PIP_FALLBACK_INDEX_URLS", "https://fallback.example/simple/")
    requirements = ["setuptools==77.0.3", "wheel==0.45.1", "/tmp/torch-wheel/torch.whl"]
    monkeypatch.setattr(
        installer.sys,
        "argv",
        [
            "installer",
            "--pyproject",
            "/missing/pyproject.toml",
            *[value for requirement in requirements for value in ("--requirement", requirement)],
        ],
    )
    calls = []

    def run(command, *, check, env):
        calls.append(command)
        return subprocess.CompletedProcess(command, 1 if len(calls) == 1 else 0)

    monkeypatch.setattr(installer.subprocess, "run", run)
    installer.main()

    assert len(calls) == 2
    assert all(command[-3:] == requirements for command in calls)
    assert all("--only-binary=:all:" in command for command in calls)
    assert calls[1][calls[1].index("--index-url") + 1] == "https://fallback.example/simple/"


# The defaults below are the build's only reachable package sources on an Iranian network. A
# mirror that stops serving PyPI (as mirror.novin.cloud did) must fail here instead of at build
# time, and the CPU-only torch wheel must come from a mirror that actually publishes it.
def _default_arg(dockerfile: str, name: str) -> str:
    prefix = f"ARG {name}="
    text = (REPO / dockerfile).read_text()
    lines = [line for line in text.splitlines() if line.startswith(prefix)]
    assert len(lines) == 1, f"{dockerfile} must declare {name} exactly once"
    return lines[0].removeprefix(prefix).strip().strip('"')


def test_api_dockerfile_defaults_point_at_reachable_mirrors() -> None:
    assert _default_arg("deploy/Dockerfile.api", "PIP_INDEX_URL") == (
        "https://package-mirror.liara.ir/repository/pypi/simple/"
    )
    torch_indexes = _default_arg("deploy/Dockerfile.api", "TORCH_INDEX_URLS").split()
    assert len(torch_indexes) >= 2, "keep a second torch index for when the first is unreachable"
    assert all(index.startswith("https://") for index in torch_indexes)
    # A general PyPI mirror never carries the "+cpu" build; keep one that does.
    assert any(
        "pytorch-wheels" in index or "download.pytorch.org/whl" in index for index in torch_indexes
    )


def test_emotion_stage_tries_torch_indexes_in_order() -> None:
    dockerfile = (REPO / "deploy" / "Dockerfile.api").read_text()
    emotion = dockerfile.split("AS emotion", 1)[1]
    assert "torch_downloaded=0" in emotion
    assert "for index in ${TORCH_INDEX_URLS}; do" in emotion
    # Falling through both indexes must fail the build with the documented code.
    assert "SS-DEP-0001" in emotion
