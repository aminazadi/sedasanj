#!/bin/sh
set -eu

source=${TINYASR_IOS_FRAMEWORK:-}
dest="$TARGET_BUILD_DIR/$FRAMEWORKS_FOLDER_PATH/TinyASR.framework"
[ "$PLATFORM_NAME" = iphoneos ] || exit 0
if [ -z "$source" ]; then
  if [ -d "$dest" ]; then rm -rf "$dest"; fi
  exit 0
fi

[ -f "$source/Info.plist" ] && [ -f "$source/TinyASR" ] || {
  printf '%s\n' 'error: TINYASR_IOS_FRAMEWORK must name an iOS device framework.' >&2
  exit 1
}
for arch in ${ARCHS:?}; do
  xcrun lipo -verify_arch "$arch" "$source/TinyASR"
done
mkdir -p "$(dirname "$dest")"
/usr/bin/ditto "$source" "$dest"
if [ "${CODE_SIGNING_ALLOWED:-YES}" = YES ]; then
  /usr/bin/codesign --force --sign "${EXPANDED_CODE_SIGN_IDENTITY:--}" "$dest"
fi
