#!/usr/bin/env bash
# Full backup: control database, every tenant database, MinIO audio, and an encrypted secrets bundle.
#
# Layout of one backup (BACKUP_DIR/<UTC stamp>/):
#   cbi.dump                 control database (pg_dump -Fc)
#   tenants/<db>.dump        one dump per cbi_tenant_<uuid> database
#   secrets.tar.enc          AES-256 encrypted: deploy/.env, DB roles, module release signing seed
#   audio.manifest           object listing of the audio bucket at backup time
#   SHA256SUMS, MANIFEST     integrity data; a backup without them is not trusted by restore
# The audio bucket itself is mirrored incrementally into BACKUP_DIR/audio-mirror (host disk).
#
# Environment:
#   BACKUP_DIR                  destination root (default /srv/backup)
#   BACKUP_PASSPHRASE_FILE      file holding the secrets-bundle passphrase (required unless BACKUP_SKIP_SECRETS=1)
#   BACKUP_OFFSITE_TARGET       rsync destination for the whole BACKUP_DIR, e.g. backup@host:/srv/cbi or a mounted path
#   BACKUP_RETENTION_DAYS       delete complete backups older than this (default 14) ...
#   BACKUP_KEEP_LAST            ... but never leave fewer than this many complete backups (default 7)
#   BACKUP_SKIP_AUDIO=1         skip the MinIO mirror (used by the pre-restore snapshot)
#   BACKUP_SKIP_SECRETS=1       skip the encrypted secrets bundle (not recommended)
# Run from anywhere; the script switches to deploy/.
set -euo pipefail
# shellcheck source=backup_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/backup_lib.sh"

BACKUP_ROOT="${BACKUP_DIR:-/srv/backup}"
FORMAT="${BACKUP_FORMAT:-legacy}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
KEEP_LAST="${BACKUP_KEEP_LAST:-7}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FINAL="${BACKUP_ROOT}/${STAMP}"
WORK="${FINAL}.partial"
LOCK="${BACKUP_ROOT}/.backup.lock"

case "${KEEP_LAST}" in ''|*[!0-9]*) die "BACKUP_KEEP_LAST must be a non-negative integer" ;; esac
case "${RETENTION_DAYS}" in ''|*[!0-9]*) die "BACKUP_RETENTION_DAYS must be a non-negative integer" ;; esac
case "${FORMAT}" in legacy|gzip) ;; *) die "set BACKUP_FORMAT to legacy or gzip" ;; esac
if [ "${FORMAT}" = gzip ]; then
  if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ]; then
    [ -n "${PLATFORM_BACKUP_JOURNAL:-}" ] || die "run managed capture through the host journal"
  fi
  [ "${KEEP_LAST}" -ge 1 ] || die "set BACKUP_KEEP_LAST to at least 1"
  [ "${BACKUP_ALLOW_QUIESCE:-0}" = 1 ] || die "schedule a writer pause and set BACKUP_ALLOW_QUIESCE=1"
  [ "${BACKUP_SKIP_SECRETS:-0}" = 0 ] && [ "${BACKUP_SKIP_AUDIO:-0}" = 0 ] \
    || die "a gzip disaster-recovery generation requires media and secrets"
  command -v age >/dev/null || die "install age for encrypted gzip backups"
  [ -s "${BACKUP_AGE_RECIPIENTS_FILE:-}" ] && [ -s "${BACKUP_SIGNING_KEY_FILE:-}" ] \
    || die "configure BACKUP_AGE_RECIPIENTS_FILE and BACKUP_SIGNING_KEY_FILE"
  [ -f "${ENV_FILE}" ] || die "configure ENV_FILE with the deployment recovery settings"
elif [ "${BACKUP_SKIP_SECRETS:-0}" != 1 ]; then
  [ -n "${BACKUP_PASSPHRASE_FILE:-}" ] && [ -s "${BACKUP_PASSPHRASE_FILE}" ] \
    || die "set BACKUP_PASSPHRASE_FILE to a non-empty passphrase file (or BACKUP_SKIP_SECRETS=1)"
fi

umask 077
mkdir -p "${BACKUP_ROOT}"
BACKUP_ROOT="$(cd "${BACKUP_ROOT}" && pwd)"
FINAL="${BACKUP_ROOT}/${STAMP}"
WORK="${FINAL}.partial"
LOCK="${BACKUP_ROOT}/.backup.lock"
if ! mkdir "${LOCK}" 2>/dev/null; then
  die "another backup is running (remove ${LOCK} if it is stale)"
fi
TMPFILES="$(mktemp -d)"
RUNNING_WRITERS=""
resume_capture() {
  if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ] && [ -n "${RUNNING_WRITERS}" ]; then
    resume_managed_capture || return 1
    RUNNING_WRITERS=""
  fi
  if [ -n "${RUNNING_WRITERS}" ]; then
    # Service names come from the allowlist in backup_lib.sh.
    # shellcheck disable=SC2086
    docker compose up -d --no-deps ${RUNNING_WRITERS} || return 1
    RUNNING_WRITERS=""
  fi
  if [ -n "${PLATFORM_BACKUP_JOURNAL:-}" ]; then
    rm -f "${PLATFORM_BACKUP_JOURNAL}"
  fi
}
cleanup() {
  resume_capture || warn "could not resume writers; inspect docker compose ps"
  rm -rf "${LOCK}" "${TMPFILES}"
  if [ "${FORMAT}" = gzip ]; then
    rm -rf "${WORK}"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -p "${WORK}/tenants"

if [ "${FORMAT}" = gzip ]; then
  running="$(docker compose --profile platform-backup ps --services --status running)"
  writers="$(defined_writers)"
  if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ]; then
    . "${SCRIPT_DIR}/platform_backup_components.sh"
    validate_capture_services "${running}"
    writers="${writers} grafana alertmanager platform-backup-worker"
  fi
  for service in ${writers}; do
    if printf '%s\n' "${running}" | grep -Fxq "${service}"; then
      RUNNING_WRITERS="${RUNNING_WRITERS} ${service}"
    fi
  done
  if [ -n "${RUNNING_WRITERS}" ]; then
    if [ -n "${PLATFORM_BACKUP_JOURNAL:-}" ]; then
      for service in ${RUNNING_WRITERS} minio; do
        ids="$(docker compose --profile platform-backup ps --status running -q "${service}")"
        while IFS= read -r container; do
          if [ -n "${container}" ]; then
            printf '%s %s\n' "${service}" "${container}"
          fi
        done <<< "${ids}"
      done > "${PLATFORM_BACKUP_JOURNAL}.tmp"
      mv "${PLATFORM_BACKUP_JOURNAL}.tmp" "${PLATFORM_BACKUP_JOURNAL}"
    fi
    log "quiescing writers for consistent database and object capture"
    # shellcheck disable=SC2086
    docker compose --profile platform-backup stop ${RUNNING_WRITERS}
  fi
fi

dump_database() {
  local db="$1" out="$2" tmp="$2.tmp"
  shift 2
  if [ "${FORMAT}" = gzip ]; then
    set -- --compress=0 "$@"
  fi
  docker compose exec -T postgres pg_dump -U cbi -d "${db}" -Fc "$@" </dev/null > "${tmp}"
  [ -s "${tmp}" ] || die "empty dump for ${db}"
  verify_dump_file "${tmp}"
  mv "${tmp}" "${out}"
}

log "control database"
if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ]; then
  validate_database_capture
fi
dump_database cbi "${WORK}/cbi.dump"

log "tenant databases"
TENANT_DBS=()
database_names="$(psql_admin -c "SELECT datname FROM pg_database WHERE datname ~ '^cbi_tenant_[0-9a-f]{32}$' ORDER BY 1")"
while IFS= read -r db; do
  [ -n "${db}" ] && TENANT_DBS+=("${db}")
done <<< "${database_names}"
for db in "${TENANT_DBS[@]+"${TENANT_DBS[@]}"}"; do
  echo "    ${db}"
  dump_database "${db}" "${WORK}/tenants/${db}.dump" --no-owner --no-acl
done
echo "    ${#TENANT_DBS[@]} tenant database(s)"

log "audio objects"
if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ]; then
  capture_platform_components "${WORK}" "${TENANT_DBS[@]+"${TENANT_DBS[@]}"}"
elif [ "${BACKUP_SKIP_AUDIO:-0}" = 1 ]; then
  echo "    skipped"
else
  MIRROR="${BACKUP_ROOT}/audio-mirror"
  if [ "${FORMAT}" = gzip ]; then
    MIRROR="${WORK}/objects"
  fi
  mkdir -p "${MIRROR}"
  touch "${MIRROR}/.sedasanj-capture-mount"
  # Mirror straight to the host so it survives container recreation. No --remove: objects deleted
  # by retention stay recoverable until the mirror is pruned by the operator.
  docker compose run --rm --no-deps -T -v "${MIRROR}:/backup-out" --entrypoint sh minio -c '
    test -f /backup-out/.sedasanj-capture-mount &&
    mc alias set src http://minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null &&
    mc mirror --overwrite --quiet src/audio /backup-out &&
    mc ls --recursive src/audio
  ' </dev/null > "${WORK}/audio.manifest"
  rm "${MIRROR}/.sedasanj-capture-mount"
  if [ "${FORMAT}" = gzip ]; then
    log "checking that database media references exist in the capture"
    verify_media_files cbi "${MIRROR}" "${TMPFILES}/references" "${LEGACY_MEDIA_SCOPE}"
    for db in "${TENANT_DBS[@]+"${TENANT_DBS[@]}"}"; do
      verify_media_files "${db}" "${MIRROR}" "${TMPFILES}/references" true
    done
  fi
fi

if [ "${BACKUP_SKIP_SECRETS:-0}" != 1 ]; then
  log "encrypted secrets bundle"
  SECRETS="${TMPFILES}/secrets"
  if [ "${FORMAT}" = gzip ]; then
    SECRETS="${WORK}/secrets"
  fi
  mkdir -p "${SECRETS}"
  [ -f "${ENV_FILE}" ] || die "${ENV_FILE} not found in $(pwd); it holds the keys that decrypt tenant data"
  cp "${ENV_FILE}" "${SECRETS}/env"
  docker compose exec -T postgres pg_dumpall -U cbi --roles-only </dev/null > "${SECRETS}/roles.sql"
  seed_found=0
  if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ] && docker compose cp     api:/module-release-signing/private.seed "${SECRETS}/module-release-signing.seed"     </dev/null >/dev/null 2>&1; then
    chmod 600 "${SECRETS}/module-release-signing.seed"
    seed_found=1
  elif docker compose exec -T api test -f /module-release-signing/private.seed </dev/null 2>/dev/null; then
    docker compose exec -T api cat /module-release-signing/private.seed </dev/null > "${SECRETS}/module-release-signing.seed"
    seed_found=1
  elif docker compose run --rm --no-deps -T --entrypoint sh api -c 'test -f /module-release-signing/private.seed' </dev/null 2>/dev/null; then
    docker compose run --rm --no-deps -T --entrypoint sh api -c 'cat /module-release-signing/private.seed' </dev/null > "${SECRETS}/module-release-signing.seed"
    seed_found=1
  fi
  [ "${seed_found}" = 1 ] || warn "no module release signing seed found (covered by MODULE_RELEASE_SIGNING_KEY in .env if set)"
  if [ "${FORMAT}" = legacy ]; then
    tar -C "${SECRETS}" -cf - . \
    | openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass "file:${BACKUP_PASSPHRASE_FILE}" \
      -out "${WORK}/secrets.tar.enc.tmp"
  mv "${WORK}/secrets.tar.enc.tmp" "${WORK}/secrets.tar.enc"
  # Prove the bundle can be decrypted before the backup is declared good.
    openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass "file:${BACKUP_PASSPHRASE_FILE}" \
    -in "${WORK}/secrets.tar.enc" | tar -tf - >/dev/null || die "secrets bundle failed decrypt check"
  fi
fi

log "checksums and manifest"
{
  echo "stamp=${STAMP}"
  echo "tenant_databases=${#TENANT_DBS[@]}"
  echo "created_by=$(id -un)@$(hostname)"
} > "${WORK}/MANIFEST"

if [ "${FORMAT}" = gzip ]; then
  resume_capture || die "could not resume writers; inspect docker compose ps"
  if [ "${PLATFORM_BACKUP_CAPTURE:-0}" = 1 ]; then
    mv "${WORK}" "${FINAL}"
    exit 0
  fi
  log "compressing and sealing the captured generation"
  generation="$(python3 "${SCRIPT_DIR}/backup_bundle.py" capture "${WORK}" "${BACKUP_ROOT}" "${STAMP}")"
  rm -rf "${WORK}"
  if [ -n "${BACKUP_OFFSITE_TARGET:-}" ]; then
    rsync -aH --delay-updates --exclude '.capture-*' \
      "${BACKUP_ROOT}/generations/" "${BACKUP_OFFSITE_TARGET%/}/generations/" \
      || die "off-host copy failed; the local generation is intact"
  else
    warn "BACKUP_OFFSITE_TARGET is not set; copy the encrypted generation off-host"
  fi
  date -u +%Y-%m-%dT%H:%M:%SZ > "${BACKUP_ROOT}/.last_success.tmp"
  mv "${BACKUP_ROOT}/.last_success.tmp" "${BACKUP_ROOT}/.last_success"
  python3 "${SCRIPT_DIR}/backup_bundle.py" prune "${BACKUP_ROOT}" "${RETENTION_DAYS}" "${KEEP_LAST}"
  echo "backup complete: ${generation}"
  exit 0
fi

(
  cd "${WORK}"
  for f in cbi.dump tenants/*.dump secrets.tar.enc audio.manifest MANIFEST; do
    [ -f "${f}" ] || continue
    printf '%s  %s\n' "$(sha256_of "${f}")" "${f}"
  done > SHA256SUMS
)
verify_checksums "${WORK}"

mv "${WORK}" "${FINAL}"
date -u +%Y-%m-%dT%H:%M:%SZ > "${BACKUP_ROOT}/.last_success"

log "prune (older than ${RETENTION_DAYS} days, always keeping the newest ${KEEP_LAST})"
COMPLETE=()
while IFS= read -r d; do
  COMPLETE+=("${d}")
done < <(find "${BACKUP_ROOT}" -maxdepth 1 -mindepth 1 -type d -name '[0-9]*T[0-9]*Z' | sort -r)
index=0
for d in "${COMPLETE[@]}"; do
  index=$((index + 1))
  [ "${index}" -gt "${KEEP_LAST}" ] || continue
  if [ -n "$(find "${d}" -maxdepth 0 -mtime "+${RETENTION_DAYS}")" ]; then
    echo "    removing ${d}"
    rm -rf "${d}"
  fi
done
find "${BACKUP_ROOT}" -maxdepth 1 -mindepth 1 -type d -name '*.partial' -mtime +1 -exec rm -rf {} +

if [ -n "${BACKUP_OFFSITE_TARGET:-}" ]; then
  log "off-host copy to ${BACKUP_OFFSITE_TARGET}"
  rsync -a --exclude '.backup.lock' "${BACKUP_ROOT}/" "${BACKUP_OFFSITE_TARGET%/}/" \
    || die "off-host copy failed; the local backup ${FINAL} is intact"
else
  warn "BACKUP_OFFSITE_TARGET is not set: this backup exists only on this host"
fi

echo "backup complete: ${FINAL}"
