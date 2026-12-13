#!/bin/sh
set -eu

# ponytail: embed a prebuilt, approved library; add a pinned CI build when
# distribution approval covers this target. Never fetch executable code here.
dest="$TARGET_BUILD_DIR/$FRAMEWORKS_FOLDER_PATH/libtinyasr.dylib"
source=${TINYASR_MACOS_DYLIB:-}
if [ -z "$source" ]; then
  rm -f "$dest"
  exit 0
fi

if [ ! -f "$source" ]; then
  printf '%s\n' 'error: TINYASR_MACOS_DYLIB must name a prebuilt dylib.' >&2
  exit 1
fi
for arch in ${ARCHS:?}; do
  xcrun lipo -verify_arch "$arch" "$source"
done
mkdir -p "$(dirname "$dest")"
work=$(mktemp -d "${TARGET_TEMP_DIR:?}/tinyasr.XXXXXX")
trap 'rm -f "$work/libtinyasr.dylib"; rmdir "$work"' EXIT
cp "$source" "$work/libtinyasr.dylib"
/usr/bin/codesign --force --sign "${EXPANDED_CODE_SIGN_IDENTITY:--}" "$work/libtinyasr.dylib"
mv -f "$work/libtinyasr.dylib" "$dest"
