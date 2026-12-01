#!/usr/bin/env python3
"""Writes release-manifest.json for a Jalase-Negar dist folder.

Usage: scripts/gen-jalase-negar-release-manifest.py <dist-version-folder> <version>
Example: scripts/gen-jalase-negar-release-manifest.py jalase-negar/dist/1.1.10+19 1.1.10+19

Records the size and SHA-256 of every artifact in the folder plus the Android verification
results, so a release can be checked later without rebuilding it. Reads files only; the one
write is release-manifest.json next to them.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
MACOS_APP = REPO / "jalase-negar/build/macos/Build/Products/Release/Jalase-Negar.app"


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_tools() -> pathlib.Path:
    sdk = pathlib.Path.home() / "Library/Android/sdk"
    versions = sorted(p for p in (sdk / "build-tools").glob("*") if p.is_dir())
    if not versions:
        raise SystemExit("No Android build-tools found under ~/Library/Android/sdk/build-tools.")
    return versions[-1]


def aapt(tools: pathlib.Path, apk: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        [str(tools / "aapt2"), "dump", *args, str(apk)],
        capture_output=True, text=True, check=True,
    ).stdout


def android_checks(tools: pathlib.Path, apk: pathlib.Path, expect_install: bool) -> dict:
    badging = aapt(tools, apk, "badging")
    version = build = abi = ""
    for line in badging.splitlines():
        if line.startswith("package:"):
            for part in line.split():
                if part.startswith("versionCode="):
                    build = part.split("'")[1]
                elif part.startswith("versionName="):
                    version = part.split("'")[1]
        elif line.startswith("native-code:"):
            abi = line.split(":", 1)[1].strip().strip("'")

    has_install = "REQUEST_INSTALL_PACKAGES" in aapt(tools, apk, "permissions")
    aligned = subprocess.run(
        [str(tools / "zipalign"), "-c", "-P", "16", "4", str(apk)], capture_output=True
    ).returncode == 0
    certs = subprocess.run(
        [str(tools / "apksigner"), "verify", "--print-certs", str(apk)],
        capture_output=True, text=True,
    ).stdout
    cert = ""
    for line in certs.splitlines():
        if "certificate SHA-256 digest:" in line:
            cert = line.rsplit("digest:", 1)[1].strip()
            break

    return {
        "version": version,
        "build": int(build) if build.isdigit() else build,
        "abi": abi,
        "signature_verified": bool(cert),
        "certificate_sha256": cert,
        "alignment_16kb": aligned,
        "install_permission": has_install,
        "install_permission_expected": expect_install,
    }


def macos_plist_checks(plist: pathlib.Path) -> dict:
    read = lambda key: subprocess.run(  # noqa: E731
        ["/usr/libexec/PlistBuddy", "-c", f"Print :{key}", str(plist)],
        capture_output=True, text=True,
    ).stdout.strip()
    return {"bundle_version": read("CFBundleShortVersionString"), "bundle_build": read("CFBundleVersion")}


def macos_checks(app: pathlib.Path | None, zip_path: pathlib.Path | None) -> dict:
    """Read the app that was actually shipped, never a leftover build in the checkout.

    A release may be built in a separate worktree (so another session's uncommitted edits do not
    reach the binary), leaving this checkout's build/ holding the previous version. Measuring that
    would report the wrong version, so prefer the zip in the dist folder and fall back to build/.
    """
    checks: dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        if zip_path is not None and zip_path.is_file():
            extract = pathlib.Path(tmp) / "app"
            extract.mkdir()
            subprocess.run(
                ["ditto", "-x", "-k", str(zip_path), str(extract)],
                check=True, capture_output=True,
            )
            apps = list(extract.glob("*.app"))
            if apps:
                app = apps[0]
                verify = subprocess.run(
                    ["codesign", "--verify", "--deep", "--strict", str(app)], capture_output=True
                )
                checks.update(macos_plist_checks(app / "Contents/Info.plist"))
                checks["ad_hoc_signed"] = verify.returncode == 0
                checks["source"] = f"zip:{zip_path.name}"
    if not checks and app is not None and app.is_dir():
        verify = subprocess.run(
            ["codesign", "--verify", "--deep", "--strict", str(app)], capture_output=True
        )
        checks.update(macos_plist_checks(app / "Contents/Info.plist"))
        checks["ad_hoc_signed"] = verify.returncode == 0
        checks["source"] = "build/"
    checks.setdefault("notarized", False)
    return checks


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    folder = pathlib.Path(sys.argv[1])
    version = sys.argv[2]
    if not folder.is_dir():
        raise SystemExit(f"Not a folder: {folder}")

    manifest: dict = {
        "version": version,
        "files": [
            {"file": p.name, "size": p.stat().st_size, "sha256": sha256(p)}
            for p in sorted(folder.iterdir())
            if p.is_file() and p.name not in {"release-manifest.json", "README.md"}
        ],
    }

    tools = build_tools()
    for store, expect in (("direct", True), ("bazaar", False), ("myket", False)):
        apk = folder / f"JalaseNegar-{store}-v{version}.apk"
        if apk.is_file():
            manifest.setdefault("android_checks", {})[store] = android_checks(tools, apk, expect)

    zip_path = folder / f"JalaseNegar-macos-v{version}.zip"
    if zip_path.is_file() or MACOS_APP.is_dir():
        manifest["macos_checks"] = macos_checks(MACOS_APP, zip_path)
        manifest["macos_signing"] = "ad-hoc"

    out = folder / "release-manifest.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
