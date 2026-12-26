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
tls=/tls
if [ "${VOICE_AUTO_TLS:-}" = 1 ]; then
  tls=/certs/current
  generation=$(readlink "$tls")
fi
for file in "$tls/fullchain.pem" "$tls/key.pem"; do
  [ -f "$file" ] && [ -r "$file" ] && [ -s "$file" ] || fail
done
{
  sed "s|=/tls/|=$tls/|" /turnserver.conf
  printf '\nlistening-ip=%s\nrelay-ip=%s\n' "$VOICE_PRIVATE_IP" "$VOICE_PRIVATE_IP"
  if [ -n "${VOICE_RELAY_TARGET:-}" ]; then
    [ "$VOICE_RELAY_TARGET" = 172.31.203.2 ] || fail
    printf 'allowed-peer-ip=%s\n' "$VOICE_RELAY_TARGET"
  else
    # Only public gateway peers need a NAT-mapped relay address.
    printf 'external-ip=%s/%s\n' "$VOICE_PUBLIC_IP" "$VOICE_PRIVATE_IP"
    printf 'allowed-peer-ip=%s\n' "$VOICE_PRIVATE_IP" "$VOICE_PUBLIC_IP"
  fi
  printf 'static-auth-secret=%s\n' "$VOICE_TURN_SECRET"
} > /tmp/turnserver.new
mv /tmp/turnserver.new /tmp/turnserver.conf
unset VOICE_TURN_SECRET
if [ "${VOICE_AUTO_TLS:-}" = 1 ]; then
  server=$$
  (
    while sleep 60; do
      next=$(readlink "$tls") || continue
      if [ "$next" != "$generation" ]; then
        kill -USR2 "$server"
        generation=$next
      fi
    done
  ) &
fi
echo '{"service":"coturn","level":"info","message":"Starting TURN server"}'
exec turnserver -c /tmp/turnserver.conf >/dev/null 2>&1
