#!/bin/bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "$0")/.." && pwd)
VERSION=$(sed -n 's:.*<version>\([^<]*\)</version>.*:\1:p' "$ROOT/issabel-module/module.xml" | head -n 1)
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 1
grep -q "^## $VERSION " "$ROOT/issabel-module/changelog.md"
grep -q "Module $VERSION" "$ROOT/issabel-module/README.md"
if [ "${SEDA_SANJ_SKIP_TESTS:-0}" != 1 ]; then
  "$ROOT/scripts/test-issabel-module.sh" 5.6 7.4 8.2
fi
WORK=$(mktemp -d "${TMPDIR:-/tmp}/sedasanj-build.XXXXXXXX")
trap 'rm -rf "$WORK"' EXIT
cp -RL "$ROOT/issabel-module" "$WORK/recuploader"
rm -rf "$WORK/recuploader/tests"
# Optional signed loopback-agent runtime per OS/arch; see docs/voice-runtime-build.md.
if [ -n "${SEDA_SANJ_VOICE_RUNTIME_DIR:-}" ]; then
  mkdir -p "$WORK/recuploader/assets/voice-runtime"
  for archive in "$SEDA_SANJ_VOICE_RUNTIME_DIR"/*.tar.gz; do
    [ -f "$archive" ] || continue
    [ -f "$archive.sha256" ] || { echo "ERROR: missing $archive.sha256" >&2; exit 1; }
    cp "$archive" "$archive.sha256" "$WORK/recuploader/assets/voice-runtime/"
  done
fi
cp "$ROOT/freepbx-module/RIGHTS.md" "$WORK/recuploader/RIGHTS.md"
chmod 755 "$WORK/recuploader/"*.sh "$WORK/recuploader/bin/"*.php "$WORK/recuploader/bin/voice-control.py"
python3 - "$WORK" "$ROOT/deliverables/recuploader-$VERSION.tgz" <<'PY'
import sys,tarfile
from pathlib import Path
source, output = map(Path, sys.argv[1:])
output.parent.mkdir(parents=True, exist_ok=True)
with tarfile.open(output, 'w:gz', format=tarfile.USTAR_FORMAT) as archive:
    for path in sorted((source/'recuploader').rglob('*')):
        if '.DS_Store' in path.parts or '__pycache__' in path.parts:
            continue
        archive.add(path, arcname=str(path.relative_to(source)), recursive=False)
print(output)
PY
