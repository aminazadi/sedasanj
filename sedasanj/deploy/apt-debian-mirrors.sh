#!/bin/sh
# Point a Debian 12+ image at a configurable apt mirror, then install the given packages.
# Lists are space separated and tried in order; the first mirror that updates and installs wins.
set -eu

sources_file=${APT_DEBIAN_SOURCES_FILE:-/etc/apt/sources.list.d/debian.sources}
mirrors=${APT_DEBIAN_MIRRORS:-https://mirror.arvancloud.ir/debian https://deb.debian.org/debian}
security_mirrors=${APT_DEBIAN_SECURITY_MIRRORS:-}
ca_bundle=${APT_DEBIAN_CA_BUNDLE:-/etc/ssl/certs/ca-certificates.crt}
# Extra apt sources files (e.g. the PGDG list the Postgres image ships), rewritten with a
# space-separated list of base URLs, tried in order. They are restored between attempts, so a
# failed attempt never leaves a file pointing at the mirror it failed on.
extra_sources=${APT_EXTRA_SOURCES:-}
extra_mirrors=${APT_EXTRA_MIRRORS:-}
extra_origin=${APT_EXTRA_ORIGIN:-}

# Images such as pgvector/Postgres ship no ca-certificates, so HTTPS fails before it can install
# them. Debian's own sources are HTTP and apt still verifies package signatures.
mirror_for_image() {
    case "$1" in
        https://*)
            if [ ! -f "$ca_bundle" ]; then
                echo "No CA bundle at $ca_bundle; using HTTP for $1" >&2
                printf 'http://%s' "${1#https://}"
                return 0
            fi
            ;;
    esac
    printf '%s' "$1"
}

# rewrite_extra <file> <mirror>: point every line of an apt sources file at <mirror>, whatever
# host it names today, so a mirror list can be handed to a repository the image hard-codes.
# "&" is replaced literally; in a sed replacement it would otherwise repeat the match.
rewrite_extra() {
    replacement=$(printf '%s' "$2" | sed -e 's/[\\&#]/\\&/g')
    sed -E "s#[a-z]+://[^[:space:]]+#${replacement}#g" "$1"
}

# extra_mirror_for <index>: the index-th mirror of the list (1-based), empty past the end.
extra_mirror_for() {
    printf '%s\n' "$extra_mirrors" | awk -v want="$1" '{ if (NF >= want) { print $want; exit } }'
}

if [ ! -f "$sources_file" ]; then
    echo "Debian apt sources file not found: $sources_file. Set APT_DEBIAN_SOURCES_FILE to the image's deb822 source file." >&2
    exit 2
fi

original=$(mktemp)
trap 'rm -f "$original"' EXIT
cp "$sources_file" "$original"

# Every extra sources file is rewritten in place, so its current content is kept to put back
# before each attempt. They are rewritten again after the install succeeds (a copy that only
# lives until exit would undo the rewrite), and put back when the script gives up.
extras=
for file in $extra_sources; do
    if [ -f "$file" ]; then
        backup=$(mktemp)
        cp "$file" "$backup"
        extras="$extras $file|$backup"
    else
        echo "Extra apt sources file not found, skipped: $file" >&2
    fi
done
extra_files() {
    for entry in $extras; do printf '%s\n' "${entry%|*}"; done
}
backup_files() {
    for entry in $extras; do printf '%s\n' "${entry#*|}"; done
}
restore_extras() {
    for entry in $extras; do cp "${entry#*|}" "${entry%|*}"; done
}
cleanup() {
    # Only the temp files go on a successful run: that is the state the build uses.
    if [ "$succeeded" -eq 0 ]; then restore_extras; fi
    rm -f "$original"
    for backup in $(backup_files); do rm -f "$backup"; done
}
succeeded=0
trap cleanup EXIT
# A signal (e.g. a build cancelled with Ctrl-C) is not a success: the extras are put back.
trap 'succeeded=0; exit 2' INT TERM HUP

index=0
remaining_security=$security_mirrors
for mirror in $mirrors; do
    index=$((index + 1))
    security=
    if [ -n "$remaining_security" ]; then
        security=${remaining_security%% *}
        case "$remaining_security" in
            *" "*) remaining_security=${remaining_security#* } ;;
            *) remaining_security= ;;
        esac
    fi
    if [ -z "$security" ]; then
        base=${mirror%/}
        case "$base" in
            */debian) security="${base%debian}debian-security" ;;
            *) echo "No security mirror for $mirror. Set APT_DEBIAN_SECURITY_MIRRORS in .env (space-separated, same order as APT_DEBIAN_MIRRORS)." >&2; exit 2 ;;
        esac
    fi

    mirror=$(mirror_for_image "$mirror")
    security=$(mirror_for_image "$security")
    extra=$(extra_mirror_for "$index")
    if [ -n "$extra_sources" ] && [ -z "$extra" ]; then
        echo "No extra apt mirror for $mirror. Set APT_EXTRA_MIRRORS in .env (space-separated, same order as APT_DEBIAN_MIRRORS)." >&2
        exit 2
    fi
    extra=$(mirror_for_image "$extra")

    sed -E \
        -e "s#^(URIs:[[:space:]]*).*/debian-security/?\$#\1${security}#" \
        -e "s#^(URIs:[[:space:]]*).*/debian/?\$#\1${mirror}#" \
        "$original" > "$sources_file"
    restore_extras
    for file in $(extra_files); do
        rewrite_extra "$file" "$extra" > "$file.tmp"
        mv "$file.tmp" "$file"
    done

    rm -rf /var/lib/apt/lists/*
    if apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 update \
        && { [ "$#" -eq 0 ] || apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y --no-install-recommends "$@"; }; then
        rm -rf /var/lib/apt/lists/*
        echo "Debian mirror in use: $mirror"
        [ -n "$extra" ] && echo "$extra_origin mirror in use: $extra"
        succeeded=1
        exit 0
    fi
    echo "Debian mirror failed: $mirror" >&2
done

echo "All configured Debian mirrors failed. Set APT_DEBIAN_MIRRORS and APT_DEBIAN_SECURITY_MIRRORS in .env to reachable mirrors and rebuild." >&2
[ -n "$extra_sources" ] && echo "The $extra_origin mirror list comes from APT_EXTRA_MIRRORS in .env." >&2
exit 1
