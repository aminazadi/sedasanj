#!/bin/sh
# Stub harness for deploy/apt-debian-mirrors.sh: no network, no root, a fake apt-get that
# records its arguments and succeeds or fails on command.
set -u

script=${1:-$(cd "$(dirname "$0")/../.." && pwd)/deploy/apt-debian-mirrors.sh}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/bin" "$work/etc/apt" "$work/lists"
ca="$work/ca.crt"
: > "$ca"

cat > "$work/bin/apt-get" <<'EOF'
#!/bin/sh
printf 'apt-get %s\n' "$*" >> "$APT_LOG"
calls=$(( $(cat "$APT_CALLS") + 1 ))
printf '%s\n' "$calls" > "$APT_CALLS"
# A mirror attempt is update + install; failing the first N calls fails N/2 attempts.
[ "$calls" -le "${APT_FAIL_FIRST:-0}" ] && exit 1
exit 0
EOF
chmod +x "$work/bin/apt-get"
export PATH="$work/bin:$PATH" APT_LOG="$work/apt.log"
: > "$APT_LOG"; : > "$work/calls"

sources="$work/etc/apt/debian.sources"
pgdg="$work/etc/apt/pgdg.list"
write_sources() {
    cat > "$sources" <<'EOF'
Types: deb
URIs: http://deb.debian.org/debian
Suites: bookworm bookworm-updates
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg

Types: deb
URIs: http://deb.debian.org/debian-security
Suites: bookworm-security
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
EOF
    cat > "$pgdg" <<'EOF'
deb [ signed-by=/usr/share/keyrings/postgres.gpg.asc ] http://apt.postgresql.org/pub/repos/apt bookworm-pgdg main 16
EOF
}

fail=0
check() { # check <name> <expected> <actual>
    if [ "$2" = "$3" ]; then printf 'ok   %s\n' "$1"; else printf 'FAIL %s\n  want: %s\n  got:  %s\n' "$1" "$2" "$3"; fail=1; fi
}

run() { # run <fail first N apt calls> <env assignments...>; the stub fails the first N calls
    write_sources
    : > "$APT_LOG"; echo 0 > "$work/calls"
    APT_FAIL_FIRST=$1; shift
    env APT_DEBIAN_SOURCES_FILE="$sources" APT_DEBIAN_CA_BUNDLE="$ca" APT_FAIL_FIRST="$APT_FAIL_FIRST" APT_CALLS="$work/calls" "$@" \
        sh "$script" build-essential postgresql-server-dev-16 > "$work/out" 2>&1
    echo $? > "$work/status"
}

# 1. No extra list: Debian sources rewritten, pgdg untouched.
run 0 APT_DEBIAN_MIRRORS="https://mirror.example/debian" APT_EXTRA_SOURCES=
check "plain: status" 0 "$(cat "$work/status")"
check "plain: debian mirror" "URIs: https://mirror.example/debian" "$(grep '^URIs: https' "$sources" | head -1)"
check "plain: security derived" "URIs: https://mirror.example/debian-security" "$(grep '^URIs: https' "$sources" | tail -1)"
check "plain: pgdg untouched" "deb [ signed-by=/usr/share/keyrings/postgres.gpg.asc ] http://apt.postgresql.org/pub/repos/apt bookworm-pgdg main 16" "$(cat "$pgdg")"

# 2. Extra list rewritten to the matching mirror; the rest of the line survives.
run 0 APT_DEBIAN_MIRRORS="https://mirror.example/debian" \
    APT_EXTRA_SOURCES="$pgdg" APT_EXTRA_MIRRORS="https://pgdg.example/repos/apt" APT_EXTRA_ORIGIN=PGDG
check "extra: status" 0 "$(cat "$work/status")"
check "extra: pgdg rewritten" "deb [ signed-by=/usr/share/keyrings/postgres.gpg.asc ] https://pgdg.example/repos/apt bookworm-pgdg main 16" "$(cat "$pgdg")"
check "extra: message" 1 "$(grep -c 'PGDG mirror in use: https://pgdg.example/repos/apt' "$work/out")"

# 3. No CA bundle: both the Debian mirror and the extra mirror fall back to HTTP.
ca_bak="$ca.ca"
mv "$ca" "$ca_bak"
run 0 APT_DEBIAN_MIRRORS="https://mirror.example/debian" \
    APT_EXTRA_SOURCES="$pgdg" APT_EXTRA_MIRRORS="https://pgdg.example/repos/apt" APT_EXTRA_ORIGIN=PGDG
check "no CA: pgdg over http" "deb [ signed-by=/usr/share/keyrings/postgres.gpg.asc ] http://pgdg.example/repos/apt bookworm-pgdg main 16" "$(cat "$pgdg")"
mv "$ca_bak" "$ca"

# 4. First mirror fails: the second is used and both lists follow it.
run 1 APT_DEBIAN_MIRRORS="https://first.example/debian https://second.example/debian" \
    APT_EXTRA_SOURCES="$pgdg" APT_EXTRA_MIRRORS="https://pgdg1.example/apt https://pgdg2.example/apt" APT_EXTRA_ORIGIN=PGDG
check "fallback: status" 0 "$(cat "$work/status")"
check "fallback: debian second" "URIs: https://second.example/debian" "$(grep '^URIs: https' "$sources" | head -1)"
check "fallback: pgdg second" "deb [ signed-by=/usr/share/keyrings/postgres.gpg.asc ] https://pgdg2.example/apt bookworm-pgdg main 16" "$(cat "$pgdg")"

# 5. Extra list without a matching mirror entry refuses instead of guessing.
run 1 APT_DEBIAN_MIRRORS="https://first.example/debian https://second.example/debian" \
    APT_EXTRA_SOURCES="$pgdg" APT_EXTRA_MIRRORS="https://pgdg1.example/apt" APT_EXTRA_ORIGIN=PGDG
check "short list: status 2" 2 "$(cat "$work/status")"
check "short list: message" 1 "$(grep -c 'No extra apt mirror' "$work/out")"

# 6. All mirrors fail: the original pgdg line is put back, not left on a dead mirror.
run 2 APT_DEBIAN_MIRRORS="https://dead.example/debian" \
    APT_EXTRA_SOURCES="$pgdg" APT_EXTRA_MIRRORS="https://pgdg-dead.example/apt" APT_EXTRA_ORIGIN=PGDG
check "all fail: status 1" 1 "$(cat "$work/status")"
check "all fail: pgdg restored" "deb [ signed-by=/usr/share/keyrings/postgres.gpg.asc ] http://apt.postgresql.org/pub/repos/apt bookworm-pgdg main 16" "$(cat "$pgdg")"
check "all fail: hint" 1 "$(grep -c 'APT_EXTRA_MIRRORS' "$work/out")"

# 7. A missing extra file is reported and does not stop the build.
run 0 APT_DEBIAN_MIRRORS="https://mirror.example/debian" \
    APT_EXTRA_SOURCES="$work/nope.list" APT_EXTRA_MIRRORS="https://pgdg.example/apt"
check "missing extra: status" 0 "$(cat "$work/status")"
check "missing extra: message" 1 "$(grep -c 'Extra apt sources file not found' "$work/out")"

exit "$fail"
