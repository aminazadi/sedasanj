#!/bin/sh
# Builds asterisk-module-<version>.zip (root directory recuploader/) from
# freepbx-module/, with the version read from freepbx-module/module.xml.
#
# The vendored engine binaries (7zip, ffmpeg, gsm) are gitignored, so they
# come from, in order:
#   1. $SEDA_SANJ_VENDOR_BIN - a directory laid out like engine/bin/, or
#      a release zip containing recuploader/engine/bin/
#   2. the newest existing asterisk-module-*.zip in the repository root
#   3. whatever is already present in freepbx-module/engine/bin/
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
MODULE="$ROOT/freepbx-module"
VERSION=$(sed -n 's:.*<version>\([^<]*\)</version>.*:\1:p' "$MODULE/module.xml" | head -n 1)
case "$VERSION" in
  [0-9]*.[0-9]*.[0-9]*) ;;
  *) echo "ERROR: cannot read a version from $MODULE/module.xml" >&2; exit 1 ;;
esac
OUT="$ROOT/asterisk-module-$VERSION.zip"

# A release must carry its own notes: module.xml, changelog.md and README.md have to agree.
grep -q "^## $VERSION " "$MODULE/changelog.md" || { echo "ERROR: freepbx-module/changelog.md has no '## $VERSION' entry" >&2; exit 1; }
grep -q "Module $VERSION" "$MODULE/README.md" || { echo "ERROR: freepbx-module/README.md title does not mention $VERSION" >&2; exit 1; }

# Never ship a release that fails its tests (PHP 7.4 = FreePBX 16, 8.2 = FreePBX 17).
if [ "${SEDA_SANJ_SKIP_TESTS:-0}" != 1 ]; then
  "$ROOT/scripts/test-freepbx-module.sh" 7.4 8.2 || { echo "ERROR: module tests failed; fix them or set SEDA_SANJ_SKIP_TESTS=1 knowingly" >&2; exit 1; }
fi

# A release is signed by the API when it is uploaded, which replaces this file with the real
# public key; the build only ships whatever is checked in. Refuse to build when that file carries
# no usable Ed25519 key (the REPLACE_WITH_ sentinel, or a malformed line), because every server
# running the artifact then refuses automatic updates. Set SEDA_SANJ_ALLOW_UNSIGNED=1 only for a
# local preview build that must not be published.
if ! PYTHONPATH= python3 - "$MODULE/assets/release-signing.pub" <<'PY'
import base64, sys
try:
    lines = [l.strip() for l in open(sys.argv[1], encoding='utf-8') if l.strip() and l.strip()[0] != '#']
    keys = [base64.b64decode(l, validate=True) for l in lines]
except (OSError, ValueError):
    sys.exit(1)
sys.exit(0 if 1 <= len(keys) <= 3 and all(len(k) == 32 for k in keys) else 1)
PY
then
  if [ "${SEDA_SANJ_ALLOW_UNSIGNED:-0}" = 1 ]; then
    echo "WARNING: assets/release-signing.pub has no valid Ed25519 public key; building an" >&2
    echo "         unsigned preview because SEDA_SANJ_ALLOW_UNSIGNED=1." >&2
  else
    echo "ERROR: assets/release-signing.pub has no valid Ed25519 public key; every server" >&2
    echo "       running this build would refuse automatic updates. Put the real public key" >&2
    echo "       there, or set SEDA_SANJ_ALLOW_UNSIGNED=1 for an unpublished preview." >&2
    exit 1
  fi
fi

WORK=$(mktemp -d "${TMPDIR:-/tmp}/sedasanj-build.XXXXXXXX")
trap 'rm -rf "$WORK"' EXIT HUP INT TERM

cp -RL "$MODULE" "$WORK/recuploader"

VENDOR_PATTERNS="recuploader/engine/bin/7zip/7zzs-* recuploader/engine/bin/ffmpeg/ffmpeg-* recuploader/engine/bin/gsm/gsm-encode-x86_64 recuploader/engine/bin/gsm/gsm-encode-aarch64"
extract_vendor_zip() {
  mkdir -p "$WORK/vendor"
  # gsm-encode-aarch64 is absent from some older releases; unzip exits 11
  # when a pattern matches nothing, which is fine here.
  # shellcheck disable=SC2086
  unzip -oq "$1" $VENDOR_PATTERNS -d "$WORK/vendor" || [ $? -eq 11 ]
  cp -R "$WORK/vendor/recuploader/engine/bin/." "$WORK/recuploader/engine/bin/"
  echo "Vendored binaries taken from $1"
}

VENDOR="${SEDA_SANJ_VENDOR_BIN:-}"
if [ -n "$VENDOR" ]; then
  if [ -d "$VENDOR" ]; then
    cp -R "$VENDOR/." "$WORK/recuploader/engine/bin/"
    echo "Vendored binaries taken from $VENDOR"
  elif [ -f "$VENDOR" ]; then
    extract_vendor_zip "$VENDOR"
  else
    echo "ERROR: SEDA_SANJ_VENDOR_BIN=$VENDOR does not exist" >&2
    exit 1
  fi
else
  LATEST=$(ls "$ROOT"/asterisk-module-*.zip 2>/dev/null | sed 's:.*/asterisk-module-\(.*\)\.zip$:\1:' | sort -t . -k1,1n -k2,2n -k3,3n | tail -n 1)
  if [ -n "$LATEST" ]; then
    extract_vendor_zip "$ROOT/asterisk-module-$LATEST.zip"
  fi
fi

for required in 7zip/7zzs-x86_64 7zip/7zzs-aarch64 ffmpeg/ffmpeg-x86_64 ffmpeg/ffmpeg-aarch64 gsm/gsm-encode-x86_64; do
  if [ ! -f "$WORK/recuploader/engine/bin/$required" ]; then
    echo "ERROR: vendored binary engine/bin/$required is missing; set SEDA_SANJ_VENDOR_BIN" >&2
    exit 1
  fi
done
# Pin the exact binaries that go into the artifact. Replacing a binary is a manifest
# change and must be reviewed like any other code change.
sh "$ROOT/scripts/verify-vendor-binaries.sh" "$WORK/recuploader/engine/bin" || exit 1
# Never inherit a runtime from a previous release. Validate the staged bytes before signing.
RUNTIME="$WORK/recuploader/assets/voice-runtime"
if [ -n "${SEDA_SANJ_VOICE_RUNTIME_DIR:-}" ]; then
  mkdir "$RUNTIME"
  cp "$SEDA_SANJ_VOICE_RUNTIME_DIR"/*.tar.gz "$SEDA_SANJ_VOICE_RUNTIME_DIR"/*.tar.gz.sha256 "$RUNTIME/"
fi
if [ "$VERSION" = 1.5.16 ] || [ "$VERSION" = 1.5.17 ] || [ "$VERSION" = 1.5.18 ] || [ -d "$RUNTIME" ]; then
  python3 -I - "$WORK/recuploader" "$VERSION" <<'PY'
import hashlib, pathlib, re, sys, tarfile

module = pathlib.Path(sys.argv[1])
runtime = module / 'assets/voice-runtime'
archives = sorted(runtime.glob('*.tar.gz'))
if not archives or (sys.argv[2] in ('1.5.16', '1.5.17', '1.5.18') and runtime / 'debian-12-x86_64.tar.gz' not in archives):
    sys.exit('ERROR: set SEDA_SANJ_VOICE_RUNTIME_DIR; see docs/voice-runtime-build.md')
expected = {p.name + suffix for p in archives for suffix in ('', '.sha256')}
if {p.name for p in runtime.iterdir()} != expected:
    sys.exit('ERROR: supply only paired runtime archives and SHA-256 files.')
required = {'sbin/asterisk', 'bin/voice-tunnel', 'documentation/core-en_US.xml'}
for line in (module / 'engine/voice-agent/modules.conf').read_text().splitlines():
    if line.startswith('require='):
        required.add('lib/asterisk/modules/' + line.split('=', 1)[1].strip())
for archive in archives:
    target = re.fullmatch(r'[a-z0-9]+-[0-9]+(?:\.[0-9]+)*-(x86_64|aarch64)\.tar\.gz', archive.name)
    if not target:
        sys.exit(f'ERROR: rebuild invalid runtime target {archive.name}.')
    arch = target[1]
    tunnel = (module / 'engine/bin/voice-tunnel' / ('voice-tunnel-' + arch)).read_bytes()
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = (runtime / (archive.name + '.sha256')).read_text()
    if checksum.split() not in ([digest], [digest, archive.name]):
        sys.exit(f'ERROR: rebuild {archive.name}; SHA-256 mismatch.')
    seen = set()
    files = set()
    with tarfile.open(archive, 'r:gz') as tar:
        for entry in tar:
            name = entry.name
            if name in seen or entry.mode & 0o7022:
                sys.exit(f'ERROR: rebuild {archive.name}; duplicate or unsafe permissions.')
            seen.add(name)
            if entry.isdir() and name in {'bin', 'sbin', 'lib', 'lib/asterisk', 'lib/asterisk/modules', 'documentation'}:
                continue
            if not entry.isfile() or not (name in required or re.fullmatch(r'lib/libasterisk[a-z0-9_]*\.so\.[0-9.]+', name)):
                sys.exit(f'ERROR: rebuild {archive.name}; unexpected runtime member {name!r}.')
            if name == 'documentation/core-en_US.xml':
                if entry.size < 100000:
                    sys.exit(f'ERROR: rebuild {archive.name}; truncated Asterisk documentation.')
                files.add(name)
                continue
            stream = tar.extractfile(entry)
            header = stream.read(20)
            if header[:6] != b'\x7fELF\x02\x01' or int.from_bytes(header[18:20], 'little') != {'x86_64': 62, 'aarch64': 183}[arch]:
                sys.exit(f'ERROR: rebuild {archive.name}; wrong ELF target for {name}.')
            if name in ('bin/voice-tunnel', 'sbin/asterisk') and not entry.mode & 0o001:
                sys.exit(f'ERROR: restore executable permissions for {name}.')
            if name == 'bin/voice-tunnel' and header + stream.read() != tunnel:
                sys.exit(f'ERROR: rebuild {archive.name} with the pinned voice-tunnel.')
            files.add(name)
    if required - files:
        sys.exit(f'ERROR: rebuild {archive.name}; missing {sorted(required - files)}.')
PY
fi
# Tests and VCS files are not needed on a PBX.
rm -rf "$WORK/recuploader/tests" "$WORK/recuploader/.gitignore"
chmod 755 "$WORK/recuploader/bin/sedasanj-recuploader-update.sh" "$WORK/recuploader"/*.sh

rm -f "$OUT"
(cd "$WORK" && zip -qr "$OUT" recuploader -x '*.DS_Store')
unzip -t "$OUT" >/dev/null
echo "Built $OUT"
