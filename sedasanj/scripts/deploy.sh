#!/usr/bin/env bash
# Production deploy that builds each image once.
#
# Every image is tagged with a hash of exactly the files that go into it. An image whose tag
# already exists is reused, so an unchanged deploy builds nothing; changed sources get a new
# tag and are rebuilt, so stale code is never started.
#
#   scripts/deploy.sh                 build only what is missing, then start everything
#   scripts/deploy.sh --build-only    build what is missing, do not start
#   scripts/deploy.sh --rebuild       ignore existing images and rebuild all of them
#   scripts/deploy.sh up -d api       any other arguments go to `docker compose up`
#
# A deploy never pulls: every image must already be local (the build above covers the project
# images). Pull a new third-party image yourself with `docker compose pull <service>`, or set
# DEPLOY_PULL_POLICY=missing to let compose fetch whatever is missing.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/deploy"

maintenance_root="${PLATFORM_BACKUP_SPOOL:-/srv/sedasanj-backup}"
if [ -f "${maintenance_root}/capture.lock" ] && command -v flock >/dev/null; then
  exec 9<"${maintenance_root}/capture.lock"
  flock -n 9 || { printf '%s\n' "A platform backup is running; retry after capture." >&2; exit 1; }
fi

if command -v sha256sum >/dev/null 2>&1; then SUM=(sha256sum); else SUM=(shasum -a 256); fi

# hash_of <path>...: stable content hash of files and directories (names + bytes).
hash_of() {
  (
    cd "$ROOT"
    for path in "$@"; do
      if [ -d "$path" ]; then
        find "$path" -type f \
          ! -path '*/node_modules/*' ! -path '*/.venv/*' ! -path '*/dist/*' ! -path '*/__pycache__/*' \
          ! -name '.DS_Store' ! -name '*.pyc' ! -path 'scripts/deploy.sh'
      elif [ -f "$path" ]; then
        printf '%s\n' "$path"
      fi
    done | LC_ALL=C sort | while IFS= read -r file; do
      printf '%s\n' "$file"
      "${SUM[@]}" <"$file"
    done | "${SUM[@]}" | cut -c1-16
  )
}

env_value() { # env_value NAME DEFAULT: value from the shell or deploy/.env
  local value="${!1:-}"
  if [ -z "$value" ] && [ -f .env ]; then
    value="$(grep -E "^$1=" .env | tail -n1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//' || true)"
  fi
  printf '%s' "${value:-$2}"
}

SITE_URL_VALUE="$(env_value SITE_URL "https://$(env_value APP_DOMAIN none)")"
AGE_COMMIT_VALUE="$(env_value AGE_COMMIT 2db2f060c4c9265a14d40f007eb8c56febf31e4c)"

export API_TAG="$(hash_of pyproject.toml README.md apps scripts deploy/Dockerfile.api deploy/apt-debian-mirrors.sh)"
export ASR_TAG="$API_TAG-$(hash_of ../aiservice/asr_service ../aiservice/docker/provision-tinyasr-en-fa.py)"
export POSTGRES_TAG="$(hash_of deploy/Dockerfile.postgres deploy/postgres/healthcheck.sh deploy/apt-debian-mirrors.sh)-$(printf '%s' "$AGE_COMMIT_VALUE" | "${SUM[@]}" | cut -c1-8)"
export CLIENT_TAG="$(hash_of web/shared web/client deploy/web-server.mjs deploy/Dockerfile.web)-$(printf '%s' "$SITE_URL_VALUE" | "${SUM[@]}" | cut -c1-8)"
export ADMIN_TAG="$(hash_of web/shared web/admin deploy/web-server.mjs deploy/Dockerfile.web)"
export MCP_TAG="$(hash_of mcp)"

REBUILD=0
BUILD_ONLY=0
case "${1:-}" in
  --rebuild) REBUILD=1; shift ;;
  --build-only) BUILD_ONLY=1; shift ;;
esac

# image -> one compose service that builds it
declare -a TARGETS=(
  "sedasanj/api-base:$API_TAG migrate"
  "sedasanj/api:$API_TAG api"
  "sedasanj/asr:$ASR_TAG worker-asr"
  "sedasanj/emotion:$API_TAG worker-emotion"
  "sedasanj/postgres:$POSTGRES_TAG postgres"
  "sedasanj/client:$CLIENT_TAG client"
  "sedasanj/admin:$ADMIN_TAG admin"
  "sedasanj/mcp-logs:$MCP_TAG mcp"
)

case "$(env_value VOICE_ENABLED false)" in
  true)
    export COMPOSE_FILE="${COMPOSE_FILE:-compose.yml}:voice/gateway.yml:voice/turn.yml"
    if [ "$(env_value VOICE_ACME_EMAIL '')" != '' ]; then
      export COMPOSE_FILE="$COMPOSE_FILE:voice/acme.yml"
      export VOICE_TLS_DIR="$(env_value VOICE_TLS_DIR /srv/sedasanj/voice-tls)"
      export VOICE_ACME_TAG="$(hash_of deploy/voice/challenge.conf deploy/voice/issue.py)"
    fi
    if [ -n "$(env_value VOICE_WG_PUBLIC_KEY '')" ] || [ -n "$(env_value VOICE_WG_KEY_FILE '')" ]; then
      export COMPOSE_FILE="$COMPOSE_FILE:voice/tunnel.yml"
      export VOICE_EDGE_TAG="$(hash_of deploy/voice/edge)"
      TARGETS+=("sedasanj/voice-edge:$VOICE_EDGE_TAG voice-edge")
    fi
    export VOICE_TAG="$(hash_of deploy/voice/asterisk)"
    export TURN_CONFIG_TAG="$(hash_of deploy/voice/turn.sh deploy/voice/turnserver.conf)"
    TARGETS+=("sedasanj/voice-gateway:$VOICE_TAG voice-gateway")
    ;;
  false) ;;
  *) echo 'SS-VOICE-0003: set VOICE_ENABLED to true or false' >&2; exit 1 ;;
esac

to_build=()
for entry in "${TARGETS[@]}"; do
  image="${entry%% *}"
  service="${entry##* }"
  if [ "$REBUILD" = 1 ] || ! docker image inspect "$image" >/dev/null 2>&1; then
    to_build+=("$service")
    echo "build: $image (missing)"
  else
    echo "reuse: $image"
  fi
done

if [ "${#to_build[@]}" -gt 0 ]; then
  # Bake builds the shared base once and the remaining targets in parallel.
  if docker buildx version >/dev/null 2>&1; then
    export COMPOSE_BAKE="${COMPOSE_BAKE:-true}"
  fi
  docker compose build "${to_build[@]}"
fi

[ "$BUILD_ONLY" = 1 ] && exit 0

docker compose --profile platform-backup config --format json |
  python3 "$ROOT/scripts/deployment_database_budget.py"

pull_policy="${DEPLOY_PULL_POLICY:-never}"
if [ "$#" -gt 0 ]; then
  if [ "$1" = up ]; then
    exec docker compose "$@" --no-build --pull "$pull_policy"
  fi
  exec docker compose "$@" --no-build
fi
exec docker compose up -d --no-build --pull "$pull_policy" --remove-orphans
