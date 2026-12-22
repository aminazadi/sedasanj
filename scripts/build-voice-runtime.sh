#!/bin/bash
# Run in an offline, disposable Linux builder matching the target OS and CPU.
set -euo pipefail
export LC_ALL=C
umask 022
fail() { echo "ERROR: $*" >&2; exit 1; }
[[ $# == 5 ]] || fail 'Usage: bash scripts/build-voice-runtime.sh ASTERISK.tar.gz SHA256 PJPROJECT.tar.bz2 SHA256 OUTPUT_DIR'
[[ $EUID != 0 ]] || fail 'Use an unprivileged builder, not root.'
root=$(cd "$(dirname "$0")/.." && pwd)
module=$root/freepbx-module
. /etc/os-release
arch=$(uname -m)
[[ $ID =~ ^[a-z0-9]+$ && $VERSION_ID =~ ^[0-9]+(\.[0-9]+)*$ && $arch =~ ^(x86_64|aarch64)$ ]] || fail 'Use a supported native Linux target.'
name=$ID-$VERSION_ID-$arch.tar.gz
mkdir -p -- "$5"
out=$(realpath "$5")
work=$(mktemp -d "$out/.voice.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/src" "$work/cache"
verified_copy() {
    cp -- "$1" "$3"
    [[ $2 =~ ^[0-9a-f]{64}$ && $(sha256sum < "$3") == "$2  -" ]] || fail "Verify the trusted SHA-256 for $1."
}
verified_copy "$1" "$2" "$work/source.tar.gz"
pj=$(basename -- "$3")
[[ $pj =~ ^pjproject-[0-9.]+\.tar\.bz2$ ]] || fail 'Supply the exact pjproject archive named by Asterisk.'
verified_copy "$3" "$4" "$work/cache/$pj"
tar -xzf "$work/source.tar.gz" --strip-components=1 --no-same-owner -C "$work/src"
cd "$work/src"
grep -Eq '^20\.[0-9]+\.[0-9]+$' .version || fail 'Supply an official stable Asterisk 20 release tarball.'
# Refuse network fallback if the upstream cache is incomplete.
for interface in /sys/class/net/*; do
    [[ ${interface##*/} == lo ]] || fail 'Disable networking in the builder before compiling.'
done
prefix=/opt/sedasanj-voice
export LDFLAGS="-Wl,-rpath,$prefix/lib"
./configure --prefix="$prefix" --libdir="$prefix/lib" --sysconfdir="$prefix/etc" \
    --localstatedir="$prefix/var" --with-pjproject-bundled --without-jansson-bundled \
    --with-download-cache="$work/cache"
make menuselect.makeopts
modules=$(sed -n 's/^require=\([a-z0-9_]*\)\.so$/\1/p' "$module/engine/voice-agent/modules.conf")
[[ -n $modules ]] || fail 'Check voice-agent/modules.conf requirements.'
opts=(--disable BUILD_NATIVE --disable DONT_OPTIMIZE)
for mod in $modules; do opts+=(--enable "$mod"); done
menuselect/menuselect "${opts[@]}" menuselect.makeopts
make -j"${JOBS:-2}"
# Asterisk reads its XML documentation from astdatadir/documentation and
# refuses to start when it is missing (Stasis initialization fails).
make doc/core-en_US.xml
stage=$work/runtime
mkdir -p "$stage"/{bin,documentation,sbin,lib/asterisk/modules}
install -m644 doc/core-en_US.xml "$stage/documentation/core-en_US.xml"
install -m755 main/asterisk "$stage/sbin/asterisk"
for lib in main/libasterisk*.so.*; do
    [[ -f $lib ]] || continue
    soname=$(readelf -d "$lib" | sed -n 's/.*(SONAME).*\[\(.*\)\].*/\1/p')
    [[ $soname =~ ^libasterisk[a-z0-9_]*\.so\.[0-9.]+$ ]] || fail "Check SONAME of $lib."
    install -m755 "$lib" "$stage/lib/$soname"
done
for mod in $modules; do
    install -m755 */"$mod.so" "$stage/lib/asterisk/modules/$mod.so"
done
cd "$stage"
strip --strip-unneeded sbin/asterisk lib/asterisk/modules/*.so lib/*.so.*
expected=$(awk -v target="voice-tunnel/voice-tunnel-$arch" '$1 !~ /^#/ && $2 == target {print $1}' "$module/assets/vendor-binaries.sha256")
verified_copy "${SEDA_SANJ_VENDOR_BIN:-$module/engine/bin}/voice-tunnel/voice-tunnel-$arch" "$expected" bin/voice-tunnel
chmod 755 bin/voice-tunnel
LD_LIBRARY_PATH="$stage/lib" sbin/asterisk -V | grep '^Asterisk 20\.' || fail 'Check private Asterisk libraries and version.'
tar --format=ustar --owner=0 --group=0 -czf "$work/$name" bin documentation lib sbin
cd "$work"
sha256sum "$name" > "$name.sha256"
mv "$name" "$name.sha256" "$out/"
echo "Built $out/$name"
