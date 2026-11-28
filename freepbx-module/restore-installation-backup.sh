#!/bin/bash

set -euo pipefail

if [ "${EUID}" -ne 0 ]; then
  echo "ERROR: backup restore must run as root." >&2
  exit 1
fi

BACKUP_DIR="${1:-}"
if [ -z "$BACKUP_DIR" ] || [ ! -d "$BACKUP_DIR" ]; then
  echo "Usage: sudo ./restore-installation-backup.sh /var/backups/sedasanj-recuploader/<backup>" >&2
  exit 2
fi
BACKUP_DIR="$(cd "$BACKUP_DIR" && pwd -P)"

for required_file in filesystem.tar.gz manifest.txt present-paths.txt absent-paths.txt SHA256SUMS; do
  if [ ! -f "$BACKUP_DIR/$required_file" ]; then
    echo "ERROR: incomplete backup: missing $required_file" >&2
    exit 1
  fi
done

if ! grep -qx 'schema=sedasanj.recuploader.install-backup' "$BACKUP_DIR/manifest.txt"; then
  echo "ERROR: unsupported backup manifest." >&2
  exit 1
fi
if ! grep -qx 'version=1' "$BACKUP_DIR/manifest.txt"; then
  echo "ERROR: unsupported backup version." >&2
  exit 1
fi

(
  cd "$BACKUP_DIR"
  sha256sum -c SHA256SUMS
)

is_managed_path() {
  case "$1" in
    var/www/html/admin/modules/recuploader|\
    var/www/html/admin/modules/callrecording/functions.inc.php|\
    etc/asterisk/globals_custom.conf|\
    etc/asterisk/extensions_custom.conf|\
    etc/systemd/system/asterisk-recording-uploader.service|\
    etc/sudoers.d/asterisk-recording-uploader|\
    usr/local/bin/asterisk-recording-uploader|\
    etc/asterisk-recording-uploader|\
    var/lib/asterisk-recording-uploader|\
    var/spool/asterisk-recording-uploader|\
    var/log/asterisk-recording-uploader) return 0 ;;
    *) return 1 ;;
  esac
}

while IFS= read -r relative_path; do
  if ! is_managed_path "$relative_path"; then
    echo "ERROR: backup contains an unsafe path: $relative_path" >&2
    exit 1
  fi
done < "$BACKUP_DIR/present-paths.txt"
while IFS= read -r relative_path; do
  if ! is_managed_path "$relative_path"; then
    echo "ERROR: backup contains an unsafe path: $relative_path" >&2
    exit 1
  fi
done < "$BACKUP_DIR/absent-paths.txt"

# The archive is trusted only after SHA256SUMS, but check every member against
# the same allowlist before extracting as root: a crafted archive must not be
# able to write /etc/shadow just because the sidecar hashes match.
while IFS= read -r member; do
  member="${member#./}"
  member="${member%/}"
  if ! is_managed_path "$member"; then
    echo "ERROR: archive contains an unsafe member: $member" >&2
    exit 1
  fi
done < <(tar -tzf "$BACKUP_DIR/filesystem.tar.gz")

echo "==> Stopping the uploader service"
systemctl stop asterisk-recording-uploader.service 2>/dev/null || true

# Rule 8: never run a destructive restore without a verified backup of the
# current state, so a failure here can be undone (and the operator has a way
# back if the archive itself is older than expected).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PRE_RESTORE_BACKUP=""
if [ "${SEDASANJ_RESTORE_NO_SNAPSHOT:-0}" != "1" ]; then
  if [ ! -x "$SCRIPT_DIR/backup-installation.sh" ]; then
    echo "ERROR: $SCRIPT_DIR/backup-installation.sh is missing; refusing to restore" >&2
    echo "       without a snapshot of the current state." >&2
    exit 1
  fi
  echo "==> Snapshotting the current state before restoring"
  PRE_RESTORE_BACKUP="$("$SCRIPT_DIR/backup-installation.sh")" || {
    echo "ERROR: the pre-restore snapshot failed; nothing was changed." >&2
    exit 1
  }
  echo "    Pre-restore backup: $PRE_RESTORE_BACKUP"
fi

restore_failed() {
  local rc=$?
  trap - ERR
  echo "" >&2
  echo "ERROR: restore failed (exit ${rc})." >&2
  if [ -n "$PRE_RESTORE_BACKUP" ] && [ -d "$PRE_RESTORE_BACKUP" ]; then
    echo "Rolling back to the pre-restore snapshot $PRE_RESTORE_BACKUP" >&2
    if SEDASANJ_RESTORE_NO_SNAPSHOT=1 bash "${BASH_SOURCE[0]}" "$PRE_RESTORE_BACKUP"; then
      echo "Rolled back." >&2
    else
      echo "MANUAL ROLLBACK REQUIRED: sudo bash ${BASH_SOURCE[0]} $PRE_RESTORE_BACKUP" >&2
    fi
  else
    echo "No pre-restore snapshot was taken; inspect the host before retrying." >&2
  fi
  exit "$rc"
}
trap restore_failed ERR

while IFS= read -r relative_path; do
  rm -rf -- "/${relative_path}"
done < "$BACKUP_DIR/absent-paths.txt"

tar -C / -xzpf "$BACKUP_DIR/filesystem.tar.gz"

# A stale or broken sudoers drop-in must not be able to break sudo on the box.
if [ -f /etc/sudoers.d/asterisk-recording-uploader ]; then
  if ! visudo -cf /etc/sudoers.d/asterisk-recording-uploader >/dev/null 2>&1; then
    rm -f /etc/sudoers.d/asterisk-recording-uploader
    echo "ERROR: the restored sudoers drop-in failed 'visudo -c'; it was removed." >&2
    false
  fi
fi

systemctl daemon-reload
if ! fwconsole reload; then
  echo "WARNING: 'fwconsole reload' failed after the restore; run it by hand." >&2
fi

if grep -qx 'service_was_active=yes' "$BACKUP_DIR/manifest.txt"; then
  systemctl enable asterisk-recording-uploader.service 2>/dev/null || true
  systemctl restart asterisk-recording-uploader.service
  sleep 2
  if ! systemctl is-active --quiet asterisk-recording-uploader.service; then
    echo "ERROR: the service did not stay up after the restore." >&2
    journalctl -u asterisk-recording-uploader.service -n 20 --no-pager >&2 2>/dev/null || true
    false
  fi
else
  systemctl stop asterisk-recording-uploader.service 2>/dev/null || true
fi

trap - ERR
echo "Backup restored from $BACKUP_DIR"
if [ -n "$PRE_RESTORE_BACKUP" ]; then
  echo "Previous state (before this restore) is at $PRE_RESTORE_BACKUP"
fi
