#!/bin/sh
set -eu
umask 077
fail() {
  echo 'SS-VOICE-0003: check NAT addresses, TURN secret and TLS mounts' >&2
  exit 1
}
for ip in "$VOICE_PRIVATE_IP" "$VOICE_PUBLIC_IP"; do
  printf '%s\n' "$ip" | awk -F. 'NR != 1 || NF != 4 {exit 1}
    {for (i=1;i<=4;i++) if ($i !~ /^(0|[1-9][0-9]?[0-9]?)$/ || $i>255) exit 1}' || fail
done
case "$VOICE_TURN_SECRET" in *[!0-9a-f]*) fail ;; esac
[ "${#VOICE_TURN_SECRET}" = 64 ] || fail
for file in /tls/fullchain.pem /tls/key.pem; do
  [ -f "$file" ] && [ -r "$file" ] && [ -s "$file" ] || fail
done
{
  cat /turnserver.conf
  printf '\nlistening-ip=%s\nrelay-ip=%s\n' "$VOICE_PRIVATE_IP" "$VOICE_PRIVATE_IP"
  printf 'external-ip=%s/%s\n' "$VOICE_PUBLIC_IP" "$VOICE_PRIVATE_IP"
  printf 'allowed-peer-ip=%s\n' "$VOICE_PRIVATE_IP" "$VOICE_PUBLIC_IP"
  printf 'static-auth-secret=%s\n' "$VOICE_TURN_SECRET"
} > /tmp/turnserver.new
mv /tmp/turnserver.new /tmp/turnserver.conf
unset VOICE_TURN_SECRET
exec turnserver -c /tmp/turnserver.conf
