#!/bin/bash
# Root activation only, after the installation backup. Never grant sudo for this script.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
module=$(cd "$(dirname "$0")/.." && pwd -P)
policy=/etc/sudoers.d/asterisk-recording-uploader
helper=/usr/local/sbin/sedasanj-recuploader-update
control=/etc/sedasanj-voice/control
unit=asterisk-recording-uploader.service

fail() {
  echo "SS-VOICE-0007 $1 Retry root activation." >&2
  exit 1
}

[[ $EUID == 0 && -x /usr/bin/sudo && -x /bin/systemctl && -x /usr/sbin/visudo ]] ||
  fail 'Run as root with sudo, visudo and systemd installed.'
id -u asterisk >/dev/null || fail 'Check the FreePBX asterisk service user.'
[[ ! -L $policy && ( ! -e $policy || -f $policy ) ]] || fail 'Resolve the sudoers path conflict.'
[[ -x $helper && ! -L $helper && $(stat -c '%u:%a' "$helper") == 0:755 ]] ||
  fail 'Reinstall the root-owned signed update helper.'

commands=("/bin/systemctl restart $unit" "/bin/systemctl stop $unit" "/bin/systemctl disable $unit" "$helper")
if /usr/bin/python3 -I "$module/bin/voice-control.py" stage; then
  [[ -x $control && ! -L $control && $(stat -c '%u:%a' "$control") == 0:755 ]] ||
    fail 'Check the installed voice control owner and executable permissions.'
  for action in prepare start stop remove; do commands+=("$control $action"); done
else
  status=$?
  if [[ -e /etc/sedasanj-voice/agent.ini || -e $control || ( $status != 3 && $status != 127 ) ]]; then
    fail 'Check Python 3.9+, signed runtime, managed files and systemd.'
  fi
  echo 'SS-VOICE-0007 Calls unavailable. Install Python 3.9+ and a signed release for this OS and CPU.' >&2
fi

candidate=$(mktemp "$policy.new.XXXXXX")
previous=
trap 'rm -f -- "$candidate" ${previous:+"$previous"}' EXIT
{
  echo 'Defaults:asterisk !requiretty'
  printf 'asterisk ALL=(root) NOPASSWD: %s\n' "${commands[@]}"
} > "$candidate"
chown root:root "$candidate"
chmod 0440 "$candidate"
visudo -cqf "$candidate" || fail 'Check the generated sudoers syntax.'
if [[ -f $policy ]]; then
  previous=$(mktemp "$policy.old.XXXXXX")
  cp -p -- "$policy" "$previous"
fi
mv -fT -- "$candidate" "$policy"
verify() {
  visudo -cq || return 1
  local command
  for command in "${commands[@]}"; do
    # List only; activation must not stop calls or start an update as a test.
    /usr/bin/sudo -n -l -U asterisk -- $command >/dev/null || return 1
  done
}
if ! verify; then
  if [[ -n $previous ]]; then mv -fT -- "$previous" "$policy"; else rm -f -- "$policy"; fi
  fail 'Check sudoers includes and effective asterisk permissions with visudo and sudo -l -U asterisk.'
fi
