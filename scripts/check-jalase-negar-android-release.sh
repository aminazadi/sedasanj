#!/usr/bin/env bash
# Verifies a built Jalase-Negar release APK before it is shipped.
#
# The bug this exists for: a stale Gradle cache left share_plus's ShareFileProvider class out of
# the release jar while the merged manifest still declared <provider
# android:name="dev.fluttercommunity.plus.share.ShareFileProvider">. Android instantiates that
# provider by name while binding the application, so the app died at launch with
# ClassNotFoundException in ActivityThread.installProvider — before any Flutter or Dart code ran.
# Nothing in the APK's metadata showed it: signature, manifest, permissions, ABI and 16 KB
# alignment were all identical to a working build.
#
# Usage: scripts/check-jalase-negar-android-release.sh <apk> [<apk> ...]
# Check both the offline engine and manifest-declared components.
set -euo pipefail

[ "$#" -ge 1 ] || { echo "Usage: $0 <apk> [<apk> ...]" >&2; exit 2; }

sdk="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
build_tools="$(ls -d "$sdk"/build-tools/*/ 2>/dev/null | sort -V | tail -1)"
[ -n "$build_tools" ] || { echo "No Android build-tools found under $sdk/build-tools." >&2; exit 1; }
aapt2="${build_tools}aapt2"
dexdump="${build_tools}dexdump"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

status=0
for apk in "$@"; do
  [ -f "$apk" ] || { echo "Missing APK: $apk" >&2; exit 1; }
  name="$(basename "$apk")"
  echo "== $name"
  if ! unzip -p "$apk" lib/arm64-v8a/libtinyasr.so > "$work/engine.so" 2>/dev/null ||
      [ ! -s "$work/engine.so" ]; then
    echo "   JN-ASR-0003: Missing ARM64 offline engine. Set TINYASR_ANDROID_JNI_DIR and rebuild." >&2
    status=1
    continue
  fi

  "$aapt2" dump xmltree --file AndroidManifest.xml "$apk" > "$work/manifest.txt" 2>/dev/null

  # Components Android instantiates by class name from the manifest. A missing one is fatal.
  # Only activity/service/receiver/provider elements carry a class name here; <action>,
  # <meta-data> and <uses-permission> also use android:name but name no class of this app.
  components="$(awk '
    /E: (activity|service|receiver|provider)( |$)/ { want = 1; next }
    want && /android:name\(0x01010003\)="/ {
      match($0, /android:name\(0x01010003\)="[^"]*"/)
      cls = substr($0, RSTART, RLENGTH)
      sub(/.*="/, "", cls); sub(/"$/, "", cls)
      print cls
      want = 0
      next
    }
    /^ *[A-Z]: / { if (!/android:/) want = 0 }
  ' "$work/manifest.txt" | grep -E '\.[A-Za-z_]' | sort -u)"

  rm -rf "$work/dex" && mkdir -p "$work/dex"
  unzip -q -o "$apk" 'classes*.dex' -d "$work/dex"
  # shellcheck disable=SC2086
  "$dexdump" "$work"/dex/classes*.dex 2>/dev/null \
    | sed -n 's/.*Class descriptor *: .L\(.*\);.*/\1/p' | tr '/' '.' | sort -u > "$work/classes.txt"

  missing=0
  while IFS= read -r cls; do
    [ -n "$cls" ] || continue
    # Skip framework classes: they live in the platform, not in this APK's dex.
    case "$cls" in
      android.*|androidx.*|java.*|javax.*|kotlin.*) continue ;;
    esac
    if ! grep -qxF "$cls" "$work/classes.txt"; then
      echo "   MISSING: $cls (declared in the manifest, absent from the dex)"
      missing=1
      status=1
    fi
  done <<< "$components"

  if [ "$missing" -eq 0 ]; then
    echo "   ok: every manifest component is present in the dex"
  fi
done

exit "$status"
