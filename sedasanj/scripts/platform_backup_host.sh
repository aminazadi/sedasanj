#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/backup_lib.sh"

umask 077
ROOT="${PLATFORM_BACKUP_SPOOL:-/srv/sedasanj-backup}"
mkdir -p "${ROOT}/artifacts" "${ROOT}/staging"
export PLATFORM_BACKUP_SPOOL="${ROOT}"
export PLATFORM_BACKUP_JOURNAL="${ROOT}/writers"
exec 9>"${ROOT}/capture.lock"
flock -n 9 || exit 0

worker() {
  docker compose --profile platform-backup run --rm --no-deps -T \
    platform-backup-worker python -m app.services.platform_backup_worker "$@"
}

. "${SCRIPT_DIR}/platform_backup_components.sh"

recover_writers() {
  [ -f "${PLATFORM_BACKUP_JOURNAL}" ] || return 0
  resume_managed_capture || return 1
  rm -f "${PLATFORM_BACKUP_JOURNAL}"
}

uuid_pattern='^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'

recover_writers
if [ -f "${ROOT}/active-run" ]; then
  read -r interrupted < "${ROOT}/active-run"
  [[ "${interrupted}" =~ ${uuid_pattern} ]] || die "invalid capture journal"
  interrupted_path="${ROOT}/artifacts/${interrupted//-/}"
  if [ -d "${interrupted_path}/artifact" ]; then
    worker record "${interrupted}" || worker fail "${interrupted}"
  else
    worker fail "${interrupted}"
  fi
  rm -rf "${ROOT}/staging/${interrupted//-/}"
  rm -f "${ROOT}/active-run"
fi
[ "${1:-}" != recover ] || exit 0

prunable="$(worker prune-plan)"
while IFS= read -r old; do
  [ -n "${old}" ] || continue
  [[ "${old}" =~ ${uuid_pattern} ]] || die "invalid retention job"
  rm -rf "${ROOT}/artifacts/${old//-/}"
  worker pruned "${old}"
done <<< "${prunable}"

claim="$(worker claim)"
[ -n "${claim}" ] || exit 0
read -r run installation minutes extra <<< "${claim}"
[[ "${run}" =~ ${uuid_pattern} && "${installation}" =~ ${uuid_pattern} &&
  "${minutes}" =~ ^[0-9]+$ && "${minutes}" -ge 5 && "${minutes}" -le 120 &&
  -z "${extra:-}" ]] || die "invalid capture job"
path="${ROOT}/artifacts/${run//-/}"
work="${ROOT}/staging/${run//-/}"
mkdir -p "${work}"
printf '%s\n' "${run}" > "${ROOT}/active-run.tmp"
mv "${ROOT}/active-run.tmp" "${ROOT}/active-run"

finish() {
  local status=$?
  trap - EXIT
  if ! recover_writers; then
    exit 1
  fi
  if [ "${status}" != 0 ]; then
    worker fail "${run}" || exit 1
  fi
  rm -rf "${work}"
  rm -f "${ROOT}/active-run"
  exit "${status}"
}
trap finish EXIT
trap 'exit 143' TERM
trap 'exit 130' INT

for cmd in python3 age openssl timeout; do command -v "${cmd}" >/dev/null; done
for file in "${BACKUP_AGE_RECIPIENTS_FILE:-}" "${BACKUP_SIGNING_KEY_FILE:-}" \
  "${BACKUP_VERIFY_KEY_FILE:-}"; do [ -s "${file}" ] || die "configure the backup keys"; done
# The configurable floor is additional to the size of the preceding sealed generation.
available="$(df -Pk "${work}" | awk 'END {print $4}')"
required="${PLATFORM_BACKUP_MIN_FREE_KIB:-10485760}"
[[ "${required}" =~ ^[0-9]+$ ]] || die "invalid free space floor"
last_size="$(find "${ROOT}/artifacts" -mindepth 1 -maxdepth 1 -type d -exec du -sk {} + |
  awk '$1 > max {max = $1} END {print max + 0}')"
pg_size="$(psql_admin -c "SELECT ceil(coalesce(sum(pg_database_size(datname)), 0) / 1024.0)
  FROM pg_database WHERE datname = 'cbi' OR datname ~ '^cbi_tenant_[0-9a-f]{32}$'")"
minio_size="$(docker compose exec -T minio sh -ec 'du -sk /data | cut -f 1')"
[[ "${pg_size}" =~ ^[0-9]+$ && "${minio_size}" =~ ^[0-9]+$ ]] || die "could not estimate the capture size"
estimate=$((pg_size + minio_size))
[ "${last_size}" -le "${estimate}" ] || estimate="${last_size}"
required=$((required + estimate * 4))
[ "${available}" -ge "${required}" ] || die "free more disk space before the capture"

# Budget two minutes for restarting services after capture or an interruption.
export BACKUP_DIR="${work}" BACKUP_FORMAT=gzip BACKUP_ALLOW_QUIESCE=1 PLATFORM_BACKUP_CAPTURE=1
timeout --signal=TERM --kill-after=30s "$((minutes * 60 - 120))s" bash "${SCRIPT_DIR}/backup.sh"
capture="$(find "${work}" -maxdepth 1 -mindepth 1 -type d -name '*T*Z' -print)"
[ -f "${capture}/inventory.json" ] || die "no complete platform capture"
docker compose --profile platform-backup config --format json |
  python3 "${SCRIPT_DIR}/platform_backup_assets.py" capture "${capture}/services"
stamp="${capture##*/}"
python3 "${SCRIPT_DIR}/backup_bundle.py" capture "${capture}" "${work}" "${stamp}" >/dev/null
python3 "${SCRIPT_DIR}/backup_bundle.py" export "${work}/generations/${stamp}" "${work}/backup.gzip"
python3 "${SCRIPT_DIR}/platform_backup_artifact.py" pack \
  "${work}/backup.gzip" "${path}/sealed" "${installation}" "${run}" --stamp "${stamp}" >/dev/null
cp "${capture}/inventory.json" "${path}/sealed/inventory.json"
mv "${path}/sealed" "${path}/artifact"
worker record "${run}"
