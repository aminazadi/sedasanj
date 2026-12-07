#!/usr/bin/env bash
# shellcheck shell=bash

resume_managed_capture() {
  local service container extra minio_health status=0
  local -a minio_ids=() writer_ids=()
  [ -f "${PLATFORM_BACKUP_JOURNAL:-}" ] || return 1
  while read -r service container extra; do
    [[ "${container}" =~ ^[0-9a-f]{64}$ && -z "${extra:-}" ]] || return 1
    case " ${WRITER_SERVICES} grafana alertmanager minio platform-backup-worker " in
      *" ${service} "*) ;;
      *) return 1 ;;
    esac
    if [ "${service}" = minio ]; then
      minio_ids+=("${container}")
    else
      writer_ids+=("${container}")
    fi
  done < "${PLATFORM_BACKUP_JOURNAL}"
  for container in "${minio_ids[@]}"; do
    docker start "${container}" >/dev/null || status=1
  done
  for container in "${minio_ids[@]}"; do
    for _ in {1..20}; do
      minio_health="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "${container}")"
      if [ "${minio_health}" = healthy ] || [ "${minio_health}" = running ]; then break; fi
      sleep 1
    done
  done
  for container in "${writer_ids[@]}"; do
    docker start "${container}" >/dev/null || status=1
  done
  return "${status}"
}

validate_capture_services() {
  local running="$1" service
  for service in postgres minio redis api grafana alertmanager; do
    printf '%s\n' "${running}" | grep -Fxq "${service}" \
      || die "required backup service is not running: ${service}"
  done
  for service in migrate seed model-storage-init jalase-negar-models-init; do
    if printf '%s\n' "${running}" | grep -Fxq "${service}"; then
      die "wait for deployment to complete before capturing: ${service}"
    fi
  done
  while IFS= read -r service; do
    case "${service}" in
      worker-*) case " ${WRITER_SERVICES} " in
        *" ${service} "*) ;;
        *) die "register the running writer before backing up: ${service}" ;;
      esac ;;
    esac
  done <<< "${running}"
}

validate_database_capture() {
  docker compose exec -T postgres psql -U cbi -d cbi -v ON_ERROR_STOP=1 -q <<'SQL'
DO $capture$
BEGIN
  IF to_regclass('public.tenant_restores') IS NOT NULL THEN
    IF EXISTS (
      SELECT FROM tenant_restores WHERE status IN ('staging', 'staged', 'apply_requested', 'applying')
    ) THEN
      RAISE EXCEPTION 'Finish or cancel pending tenant restores before capturing the platform';
    END IF;
  END IF;
  IF to_regclass('public.tenant_database_registry') IS NOT NULL
     AND EXISTS (
       SELECT FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'tenant_database_registry'
          AND column_name = 'database_name'
     ) THEN
    IF EXISTS (
      SELECT FROM tenant_database_registry AS registry
       WHERE registry.status = 'maintenance'
          OR (registry.status = 'ready' AND NOT EXISTS (
            SELECT FROM pg_database AS db
             WHERE db.datname = registry.database_name AND db.datallowconn
          ))
    ) THEN
      RAISE EXCEPTION 'Reconcile tenant database maintenance and registry before capturing the platform';
    END IF;
  END IF;
END
$capture$;
SQL
}

platform_volume() {
  docker compose config --format json | python3 -c '
import json, sys
config = json.load(sys.stdin)
service, target = sys.argv[1:]
mounts = [x for x in config["services"][service].get("volumes", []) if x["target"] == target]
if len(mounts) != 1 or mounts[0]["type"] != "volume":
    sys.exit("backup requires a named service volume")
volume = config["volumes"][mounts[0]["source"]]
if volume.get("external") or volume.get("driver_opts"):
    sys.exit("backup requires a locally managed service volume")
print(volume["name"])
' "$1" "$2"
}

capture_volume() {
  local volume
  volume="$(platform_volume "$1" "$2")"
  docker volume inspect "${volume}" >/dev/null
  docker run --rm --network none --mount "type=volume,source=${volume},target=/source,readonly" \
    --entrypoint tar "${PLATFORM_BACKUP_HELPER_IMAGE:-redis:7.4.11-alpine}" -C /source -cf - . </dev/null > "$3"
  tar -tf "$3" >/dev/null
}

object_references() {
  local db="$1" condition="$2"
  docker compose exec -T postgres psql -U cbi -d "${db}" -v ON_ERROR_STOP=1     -v "tenant_filter=${condition}" -qAt <<'SQL'
SELECT format('SELECT %I::text FROM %I WHERE %s', item.column_name, item.relation_name, item.predicate)
FROM (VALUES
 ('audio_objects', 'object_key',
  'deleted_at IS NULL AND (expires_at IS NULL OR expires_at > now()) AND (' || :'tenant_filter' || ')'),
 ('assistant_exports', 'storage_key',
  'deleted_at IS NULL AND expires_at > now() AND (' || :'tenant_filter' || ')'),
 ('help_media', 'object_key', 'true'),
 ('module_releases', 'artifact_key', 'true'),
 ('jalase_negar_releases', 'artifact_key', 'true'),
 ('jalase_negar_desktop_builds', 'artifact_key', 'true'),
 ('ml_model_releases', 'artifact_key', 'true'),
 ('tenant_backups', 'object_key', 'status = ''succeeded'' AND object_key IS NOT NULL')
) AS item(relation_name, column_name, predicate)
WHERE EXISTS (SELECT FROM information_schema.columns c WHERE c.table_schema = 'public'
              AND c.table_name = item.relation_name AND c.column_name = item.column_name)
\gexec
SELECT $$
SELECT 'organization-archives/' || tenant_id || '/' || id || '/archive.sedasanj'
FROM organization_data_runs WHERE kind IN ('scheduled', 'manual')
  AND state = 'succeeded' AND expires_at > now() AND size_bytes IS NOT NULL
$$ WHERE to_regclass('public.organization_data_runs') IS NOT NULL
\gexec
SQL
}

capture_platform_components() {
  local capture="$1" db
  shift
  mkdir -p "${capture}/services"
  {
    object_references cbi "${LEGACY_MEDIA_SCOPE}"
    for db in "$@"; do object_references "${db}" true; done
  } | LC_ALL=C sort -u > "${capture}/services/object-references"
  docker compose exec -T minio sh -ec '
    mc alias set capture http://127.0.0.1:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null
    mc ls --recursive --json capture/audio
  ' </dev/null > "${capture}/services/minio-inventory.jsonl"
  python3 "${SCRIPT_DIR}/platform_backup_inventory.py" verify-objects "${capture}/services"
  docker compose stop --timeout 20 minio
  capture_volume minio /data "${capture}/services/minio.tar"
  capture_volume grafana /var/lib/grafana "${capture}/services/grafana.tar"
  capture_volume alertmanager /alertmanager "${capture}/services/alertmanager.tar"
  docker compose exec -T redis sh -ec '
    umask 077
    tmp=$(mktemp)
    trap '\''rm -f "$tmp"'\'' EXIT
    export REDISCLI_AUTH="$REDIS_PASSWORD"
    redis-cli --rdb "$tmp" >/dev/null 2>&1
    redis-check-rdb "$tmp" >/dev/null
    cat "$tmp"
  ' </dev/null > "${capture}/services/redis.rdb"
  [ -s "${capture}/services/redis.rdb" ] || die "Redis did not supply a valid RDB"
  tar -cf "${capture}/services/deploy.tar" compose.yml postgres/init redis/repair-aof.sh \
    grafana/provisioning grafana/dashboards alertmanager/alertmanager.yml \
    prometheus/prometheus.yml prometheus/alerts.yml loki/loki.yml loki/promtail.yml
  python3 "${SCRIPT_DIR}/platform_backup_inventory.py" create "${capture}" "$#"
}
