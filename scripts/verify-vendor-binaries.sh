#!/bin/sh
# Verify every vendored engine binary against freepbx-module/assets/vendor-binaries.sha256.
# The release build calls this after copying the binaries, so an upstream re-download or a
# tampered file cannot slip into the artifact without a reviewed manifest change.
# Usage: scripts/verify-vendor-binaries.sh <engine/bin directory>
set -eu

BIN_DIR=${1:?usage: verify-vendor-binaries.sh <engine/bin directory>}
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
MANIFEST="$ROOT/freepbx-module/assets/vendor-binaries.sha256"

if [ ! -d "$BIN_DIR" ]; then
  echo "ERROR: $BIN_DIR is not a directory" >&2
  exit 1
fi
if [ ! -f "$MANIFEST" ]; then
  echo "ERROR: $MANIFEST is missing; vendored binaries cannot be verified" >&2
  exit 1
fi

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    openssl dgst -sha256 "$1" | awk '{print $NF}'
  fi
}

failed=0
checked=0
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    '' | '#'*) continue ;;
  esac
  optional=0
  case "$line" in
    '?'*)
      optional=1
      line=${line#\?}
      ;;
  esac
  expected=$(printf '%s' "$line" | awk '{print $1}')
  relative=$(printf '%s' "$line" | awk '{print $2}')
  case "$expected" in
    [0-9a-f]*) ;;
    *)
      echo "ERROR: malformed line in $MANIFEST: $line" >&2
      failed=1
      continue
      ;;
  esac
  file="$BIN_DIR/$relative"
  if [ ! -f "$file" ]; then
    if [ "$optional" -eq 1 ]; then
      continue
    fi
    echo "ERROR: vendored binary engine/bin/$relative is missing" >&2
    failed=1
    continue
  fi
  actual=$(hash_file "$file")
  checked=$((checked + 1))
  if [ "$actual" != "$expected" ]; then
    echo "ERROR: engine/bin/$relative has sha256 $actual, expected $expected" >&2
    failed=1
  fi
done < "$MANIFEST"

if [ "$failed" -ne 0 ]; then
  echo "ERROR: vendored binaries do not match assets/vendor-binaries.sha256; review the upstream change, then update the manifest" >&2
  exit 1
fi
if [ "$checked" -eq 0 ]; then
  echo "ERROR: no vendored binaries were checked; the manifest is empty" >&2
  exit 1
fi
echo "Verified $checked vendored binaries against assets/vendor-binaries.sha256"
