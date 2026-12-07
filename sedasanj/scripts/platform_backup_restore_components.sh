#!/usr/bin/env bash
# shellcheck shell=bash

restore_platform_volume() {
  local archive="$1" volume="$2" label="$3"
  python3 "${SCRIPT_DIR}/platform_backup_volume.py" "${archive}"
  docker volume create --label "com.docker.compose.project=${PROJECT}"     --label "com.docker.compose.volume=${label}" "${volume}" >/dev/null
  docker run --rm --network none -i --mount "type=volume,source=${volume},target=/restore" \
    --entrypoint sh "${PLATFORM_BACKUP_HELPER_IMAGE:-redis:7.4.11-alpine}" -ec '
      test -z "$(ls -A /restore)"
      tar -C /restore -xpf -
    ' < "${archive}"
}

restore_platform_components() {
  local source="$1/services" part
  for part in minio.tar redis.rdb grafana.tar alertmanager.tar deploy.tar object-references; do
    [ -f "${source}/${part}" ] || die "platform archive lacks ${part}"
  done
  restore_platform_volume "${source}/minio.tar" "${MINIO_VOLUME_NAME}" miniodata
  restore_platform_volume "${source}/grafana.tar" "${GRAFANA_VOLUME_NAME}" grafanadata
  restore_platform_volume "${source}/alertmanager.tar" "${ALERTMANAGER_VOLUME_NAME}" alertdata
  docker volume create --label "com.docker.compose.project=${PROJECT}" \
    --label com.docker.compose.volume=redisdata "${REDIS_VOLUME_NAME}" >/dev/null
  docker run --rm --network none -i \
    --mount "type=volume,source=${REDIS_VOLUME_NAME},target=/data" \
    --entrypoint timeout "${PLATFORM_BACKUP_HELPER_IMAGE:-redis:7.4.11-alpine}" 300 sh -ec '
      test -z "$(ls -A /data)"
      cat > /data/dump.rdb
      redis-check-rdb /data/dump.rdb >/dev/null
      redis-server --port 0 --unixsocket /tmp/restore.sock --dir /data \
        --appendonly no --save "" >/dev/null &
      child=$!
      trap '\''kill "$child" 2>/dev/null || true'\'' EXIT
      until redis-cli -s /tmp/restore.sock ping >/dev/null 2>&1; do
        kill -0 "$child"; sleep 1
      done
      redis-cli -s /tmp/restore.sock config set appendonly yes | grep -qx OK
      until redis-cli -s /tmp/restore.sock info persistence | tr -d "\r" \
          | grep -qx aof_rewrite_in_progress:0; do sleep 1; done
      redis-cli -s /tmp/restore.sock info persistence | tr -d "\r" \
        | grep -qx aof_last_bgrewrite_status:ok
      redis-cli -s /tmp/restore.sock shutdown save
      wait "$child"
      test -s /data/appendonlydir/appendonly.aof.manifest
      chown -R redis:redis /data
    ' < "${source}/redis.rdb"
}
