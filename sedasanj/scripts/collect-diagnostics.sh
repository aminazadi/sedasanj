#!/usr/bin/env bash
# Read-only diagnostic bundle for three production symptoms:
#   * Jalase-Negar meetings never finish processing (sign-in by mobile/OTP)
#   * scheduled reports never finish building in the panel
#   * call transcript analysis never finishes in the SedaSanj panel
#
# Writes one text file per topic into an output directory and a tarball next to it. It changes
# nothing in the stack: only SELECTs, `docker compose ps|logs|exec`, and redis reads.
#
#   scripts/collect-diagnostics.sh                 last 24 hours
#   scripts/collect-diagnostics.sh --since 6h      narrower window (`docker compose --since` syntax)
#   scripts/collect-diagnostics.sh --out /root/diag
#
# Secrets: a password, API key or master key is only ever reported as set/empty; no value of one
# is written to the report, printed, or put on a command line that the report records.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY="$ROOT/deploy"
SINCE="24h"

while [ $# -gt 0 ]; do
    case "$1" in
        --since) SINCE="${2:?--since needs a value like 6h or 2026-12-01T08:00:00}"; shift 2 ;;
        --out) OUT="${2:?--out needs a directory}"; shift 2 ;;
        -h|--help) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "unknown argument: $1 (try --help)" >&2; exit 2 ;;
    esac
done

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="${OUT:-/tmp/sedasanj-diag-${STAMP}}"
RAW="$OUT/raw"
mkdir -p "$OUT" "$RAW" || exit 2

COMPOSE=(docker compose)
PG_USER="${DIAG_PG_USER:-cbi}"
PG_DB="${DIAG_PG_DB:-cbi}"
PG_DSN=(-X -A -F ' | ' -P pager=off)

cd "$DEPLOY" || { echo "deploy/ not found under $ROOT" >&2; exit 2; }

# ── helpers ────────────────────────────────────────────────────────────────────────────────
env_value() { # value of NAME in deploy/.env; never exported, never printed for secrets
    [ -f .env ] || return 0
    grep -E "^$1=" .env | tail -n1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//'
}

env_state() { # name [show|secret]: secrets are reported as set/empty only
    local value; value="$(env_value "$1")"
    if [ "${2:-secret}" = show ]; then
        printf '%-34s %s\n' "$1" "${value:-<empty>}"
    elif [ -n "$value" ]; then
        printf '%-34s set\n' "$1"
    else
        printf '%-34s <empty>\n' "$1"
    fi
}

section() { # number title -> FILE, header, progress line
    local slug; slug="$(printf '%s' "$2" | tr ' /' '__' | tr -cd 'A-Za-z0-9_.-')"
    FILE="$OUT/$1-$slug.txt"
    {
        echo "# $2"
        echo "# generated $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname) from $DEPLOY"
        echo "# window: --since $SINCE"
        echo
    } > "$FILE"
    echo "  $1 $2"
}

do_cmd() { # record a command and its output; a failure never aborts the run
    {
        echo "\$ $*"
        "$@" 2>&1 || echo "(exit $?)"
        echo
    } >> "$FILE"
}

do_sql() { # like do_cmd, but showing the query doubly quoted so it stays one readable argument
    {
        echo "\$ docker compose exec -T postgres psql -U $PG_USER -d $1 -c \"<query>\""
        "${COMPOSE[@]}" exec -T postgres psql -U "$PG_USER" -d "$1" "${PG_DSN[@]}" -c "$2" 2>&1 \
            || echo "(exit $?)"
        echo
    } >> "$FILE"
}

sql() { # sql "query": control database
    do_sql "$PG_DB" "$1"
}

sql_db() { # sql_db db "query"
    do_sql "$1" "$2"
}

# The password is passed through the container's own environment so it never reaches the report.
redis_cli() {
    local pass; pass="$(env_value REDIS_PASSWORD)"
    {
        printf '$ redis-cli'; printf ' %q' "$@"; echo
        "${COMPOSE[@]}" exec -T -e REDISCLI_AUTH="$pass" redis redis-cli --no-auth-warning "$@" 2>&1 \
            || echo "(exit $?)"
        echo
    } >> "$FILE"
}

logs_to() { # service pattern... -> raw copy plus a filtered digest
    local service="$1"; shift
    local raw="$RAW/logs-$service.log"
    "${COMPOSE[@]}" logs --since "$SINCE" --no-color "$service" > "$raw" 2>&1 || true
    local lines; lines="$(wc -l < "$raw" | tr -d ' ')"
    {
        echo "-- docker compose logs --since $SINCE --no-color $service   ($lines lines, raw kept)"
        if [ "$lines" -eq 0 ]; then
            echo "   (no output in this window: the service is stopped, never started, or --since is too narrow)"
        else
            local pattern count
            for pattern in "$@"; do
                count="$(grep -cE "$pattern" "$raw" || true)"
                echo "   [$count] $pattern"
            done
            echo
            for pattern in "$@"; do
                local hit; hit="$(grep -E "$pattern" "$raw" | tail -n 40 || true)"
                [ -n "$hit" ] && { echo "── $pattern (last 40)"; echo "$hit" | cut -c1-700; echo; }
            done
            echo "── last 15 lines"
            tail -n 15 "$raw" | cut -c1-700
        fi
        echo
    } >> "$FILE"
}

# One request per uvicorn access line; the path loses its query, the JSON escaping is tolerated.
requests() { # file -> "path status" per line
    sed -nE 's/.*"(GET|POST|PUT|PATCH|DELETE) (\/[^ ?"]*)[^"]*" ([0-9]{3})[^"]*/\2 \3/p' "$1"
}

echo "collecting into $OUT (window $SINCE)"
echo

# ── 01 host, clock, disk ───────────────────────────────────────────────────────────────────
section 01 "host clock disk docker"
{
    do_cmd date -u +%Y-%m-%dT%H:%M:%SZ
    do_cmd uptime
    do_cmd df -h
    for host_cmd in timedatectl free; do
        if command -v "$host_cmd" >/dev/null 2>&1; then
            do_cmd "$host_cmd"
        else
            echo "\$ $host_cmd"
            echo "(not installed on this host)"
            echo
        fi
    done
    do_cmd "${COMPOSE[@]}" version
    echo "── .env presence (secret values are never read)"
    for name in REDIS_PASSWORD APP_DB_PASSWORD POSTGRES_PASSWORD METRICS_TOKEN \
                TENANT_DATABASE_MASTER_KEY PLATFORM_SECRETS_KEY MODULE_RELEASE_SIGNING_KEY \
                SMSIR_API_KEY SMSIR_VERIFY_TEMPLATE_ID; do
        env_state "$name"
    done
    for name in TENANT_DATABASES_ENABLED TENANT_DATABASE_AUTO_MIGRATE ANALYSIS_CONCURRENCY \
                LOG_LEVEL VOICESANJ_BASE_URL APP_DOMAIN; do
        env_state "$name" show
    done
} >> "$FILE"

# ── 02 containers ─────────────────────────────────────────────────────────────────────────
section 02 "containers restart counts"
{
    do_cmd "${COMPOSE[@]}" ps
    do_cmd docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.RunningFor}}'
    do_cmd docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'
    echo "-- restart count, exit code, OOM, start time (image, command and env are omitted)"
    names="$(docker ps -a --filter label=com.docker.compose.project=cbi --format '{{.Names}}' || true)"
    if [ -n "$names" ]; then
        do_cmd docker inspect --format \
            '{{.Name}} restart={{.RestartCount}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} started={{.State.StartedAt}}' \
            $names
    else
        echo "   (no container carries the com.docker.compose.project=cbi label)"
    fi
} >> "$FILE"

# ── 03 api health ─────────────────────────────────────────────────────────────────────────
section 03 "api health readyz"
{
    do_cmd "${COMPOSE[@]}" exec -T api curl -fsS http://localhost:8000/healthz
    do_cmd "${COMPOSE[@]}" exec -T api curl -sS -w '\nHTTP %{http_code}\n' http://localhost:8000/readyz
    app_domain="$(env_value APP_DOMAIN)"
    if [ -n "$app_domain" ]; then
        do_cmd curl -sS -m 10 -w '\nHTTP %{http_code} in %{time_total}s\n' "https://${app_domain}/readyz"
    else
        echo "APP_DOMAIN is empty in deploy/.env; the public readyz probe was skipped"
    fi
} >> "$FILE"

# ── 04 api requests in the window ─────────────────────────────────────────────────────────
section 04 "api requests 4xx 5xx unhandled"
api_raw="$RAW/logs-api.log"
"${COMPOSE[@]}" logs --since "$SINCE" --no-color api > "$api_raw" 2>&1 || true
api_lines="$(wc -l < "$api_raw" | tr -d ' ')"
{
    echo "-- uvicorn access lines in the window: $api_lines"
    if [ "$api_lines" -eq 0 ]; then
        echo "   (the api container has no log output in this window)"
    else
        echo "-- requests per path and status (all statuses)"
        requests "$api_raw" | sort | uniq -c | sort -k2,2 -k3,3 | head -120
        echo
        echo "-- non-2xx/3xx only"
        requests "$api_raw" | awk '$2 >= 400' | sort | uniq -c | sort -rn | head -80
        echo
        echo "-- unhandled exceptions (the traceback is in raw/logs-api.log)"
        grep -E "Unhandled error on" "$api_raw" | cut -c1-300 | tail -n 40
        echo
        echo "-- database pool timeouts: $(grep -cE 'pool acquire timed out' "$api_raw" || true)"
        echo
        echo "-- warning/error log lines (the API answers 4xx without logging the body, so the"
        echo "   status table above is the error-code trail; only these lines carry a reason)"
        grep -E '"level": "(warning|error|critical)"' "$api_raw" | cut -c1-700 | tail -n 60
    fi
} >> "$FILE"

# ── 05 jalase-negar auth / sms / otp ──────────────────────────────────────────────────────
section 05 "jalase auth sms otp"
{
    echo "== how far sign-in got: request counts per endpoint"
    echo "   /auth/request  OTP SMS asked for"
    echo "   /auth/verify   code checked"
    echo "   /auth/complete tenant + user + mobile token created"
    echo "   /meetings/sessions  the app's first authenticated call"
    for path in "/v1/jalase-negar/auth/request" "/v1/jalase-negar/auth/verify" \
                "/v1/jalase-negar/auth/complete" "/v1/jalase-negar/auth/logout" \
                "/v1/jalase-negar/me" "/v1/jalase-negar/meetings" "/v1/meetings/sessions"; do
        printf '%-42s %s\n' "$path" "$(grep -cF "$path " "$api_raw" || true)"
    done
    echo
    echo "-- jalase / sms / otp lines (last 60)"
    grep -iE "jalase|phone_otp|phone\.otp|smsir|sms_deliver|verify_otp|mobile_key_denied|sms" \
        "$api_raw" 2>/dev/null | cut -c1-700 | tail -n 60
    echo
    echo "== OTP rows: the code is hashed, only the lifecycle times are shown"
    echo "   requested -> verified -> consumed (consumed = exchanged for a token, or superseded)"
    sql "select mobile,
                to_char(created_at, 'MM-DD HH24:MI:SS') as created,
                to_char(expires_at, 'MM-DD HH24:MI:SS') as expires,
                attempts,
                to_char(verified_at, 'MM-DD HH24:MI:SS') as verified,
                (grant_hash is not null) as has_grant,
                to_char(grant_expires_at, 'MM-DD HH24:MI:SS') as grant_expires,
                to_char(consumed_at, 'MM-DD HH24:MI:SS') as consumed
         from phone_otps
         order by created_at desc
         limit 40"
    echo "== notification SMS queue (verification codes are sent directly and do not appear here)"
    sql "select event_key, status, attempts,
                to_char(created_at, 'MM-DD HH24:MI:SS') as created,
                to_char(sent_at, 'MM-DD HH24:MI:SS') as sent,
                left(coalesce(last_error, ''), 200) as last_error
         from sms_deliveries
         order by created_at desc
         limit 40"
    echo
    echo "== standalone sign-up switch (must be true for mobile sign-in)"
    sql "select key, value, updated_at from platform_settings
         where key = 'jalase_standalone_enabled'"
    echo "== SMS provider settings: key presence only"
    sql "select key,
                case when key like '%api_key'
                     then case when coalesce(value, '') = '' then '<empty>' else 'set' end
                     else left(value, 80) end as value,
                updated_at
         from platform_settings
         where key like 'quick_demo.%'
         order by key"
    echo
    echo "== personal mobile tokens (api_keys kind='mobile'): a revoked or expired one is why"
    echo "   /meetings/sessions answers 403 mobile_key_denied"
    sql "select id, tenant_id, user_id, key_prefix, label,
                array_to_string(scopes, ',') as scopes,
                to_char(created_at, 'MM-DD HH24:MI') as created,
                to_char(last_used_at, 'MM-DD HH24:MI') as last_used,
                to_char(revoked_at, 'MM-DD HH24:MI') as revoked,
                to_char(expires_at, 'MM-DD HH24:MI') as expires
         from api_keys where kind = 'mobile'
         order by created_at desc limit 30"
    echo "== pairing codes (the organization-connection path, not tested yet by the user)"
    sql "select tenant_id, user_id, label,
                to_char(created_at, 'MM-DD HH24:MI:SS') as created,
                to_char(expires_at, 'MM-DD HH24:MI:SS') as expires,
                to_char(used_at, 'MM-DD HH24:MI:SS') as used
         from meeting_pairing_codes order by created_at desc limit 20"
} >> "$FILE"

# ── 06 meetings pipeline ─────────────────────────────────────────────────────────────────
section 06 "meetings pipeline"
{
    echo "== redis: meeting queue depth and worker heartbeat"
    echo "   a depth that climbs while j_complete stays flat means worker-meeting is not consuming"
    redis_cli zcard q:meeting
    redis_cli get q:meeting:health-check
    echo
    echo "== jalase-negar tenants and their database (no registry row or a non-ready one is a cause)"
    sql "select t.id, t.status, t.signup_channel,
                to_char(t.created_at, 'MM-DD HH24:MI') as created,
                coalesce(r.status, '<no registry row>') as registry,
                coalesce(r.database_name, '-') as database_name,
                to_char(r.last_health_at, 'MM-DD HH24:MI') as last_health
         from tenants t left join tenant_database_registry r on r.tenant_id = t.id
         where t.product = 'jalase_negar'
         order by t.created_at desc limit 40"
} >> "$FILE"

mapfile -t tenant_rows < <(
    "${COMPOSE[@]}" exec -T postgres psql -U "$PG_USER" -d "$PG_DB" -X -A -t -F ' ' \
        -c "select t.id || ' ' || coalesce(r.database_name, '$PG_DB')
            from tenants t left join tenant_database_registry r on r.tenant_id = t.id
            where t.product = 'jalase_negar' order by t.created_at desc limit 20" 2>/dev/null || true
)
{
    echo
    echo "== per-tenant meeting state (${#tenant_rows[@]} tenants)"
    echo "   processing with no minutes and progress stuck means the minutes job failed or never ran"
} >> "$FILE"
for row in "${tenant_rows[@]:-}"; do
    [ -n "$row" ] || continue
    tid="${row%% *}"; db="${row#* }"
    [ -n "$db" ] || db="$PG_DB"
    {
        echo
        echo "── tenant $tid, database $db"
    } >> "$FILE"
    sql_db "$db" "select status, input_kind, count(*) as meetings,
                         to_char(max(updated_at), 'MM-DD HH24:MI:SS') as last_update,
                         min(error_code) as error_code
                  from meetings where tenant_id = '${tid}' group by 1, 2 order by 1"
    sql_db "$db" "select id,
                         to_char(started_at, 'MM-DD HH24:MI') as started,
                         status, progress_pct as pct, progress_detail,
                         received_chunks as rx, total_chunks as total,
                         (coalesce(transcript_sha256, '') <> '') as has_transcript,
                         error_code,
                         to_char(updated_at, 'MM-DD HH24:MI:SS') as updated
                  from meetings where tenant_id = '${tid}'
                  order by started_at desc limit 10"
    echo "   -- pipeline trail: the last line is where the meeting stopped" >> "$FILE"
    sql_db "$db" "select to_char(created_at, 'MM-DD HH24:MI:SS') as at, step_key, kind, status,
                         left(coalesce(detail, ''), 160) as detail
                  from meeting_events where tenant_id = '${tid}'
                  order by created_at desc limit 30"
    sql_db "$db" "select kind, status, count(*) as steps, max(attempts) as max_attempts,
                         min(error_code) as error_code
                  from meeting_analysis_steps where tenant_id = '${tid}'
                  group by 1, 2 order by 1, 2"
    echo "   -- documents (output types): queued/running with no version is a lost job" >> "$FILE"
    sql_db "$db" "select d.id, d.output_type_code, d.status, d.progress_pct as pct, d.error_code,
                         (select max(v.version) from meeting_document_versions v
                           where v.document_id = d.id) as last_version,
                         to_char(d.created_at, 'MM-DD HH24:MI:SS') as created,
                         to_char(d.updated_at, 'MM-DD HH24:MI:SS') as updated
                  from meeting_documents d
                  where d.tenant_id = '${tid}' and d.status <> 'complete'
                  order by d.updated_at desc limit 10"
    sql_db "$db" "select meeting_id, version, provider, model, is_selected,
                         to_char(created_at, 'MM-DD HH24:MI:SS') as created, length(content_md) as chars
                  from meeting_minutes where tenant_id = '${tid}'
                  order by created_at desc limit 10"
done

{
    echo
    echo "== api-side enqueue failures: a minutes job never handed to Redis leaves the meeting in"
    echo "   processing until the reconciler retries it five minutes later"
    grep -E "minutes enqueue failed|audio enqueue failed|document auto-enqueue failed" "$api_raw" \
        2>/dev/null | cut -c1-600 | tail -n 20
    echo
    echo "== worker-meeting logs"
} >> "$FILE"
logs_to worker-meeting \
    'meeting minutes failed' \
    'meeting document failed' \
    'meeting reconciler failed' \
    'requeued stale meeting minutes' \
    'audio meeting chunk ignored' \
    'API key is required|voicesanj|VoiceSanj' \
    'tenant database is not ready|schema revision mismatch|identity mismatch' \
    'Traceback|"level": "error"|"level": "critical"' \
    'timed out|TimeoutError|ConnectError|refused|unreachable' >> "$FILE"

# ── 07 scheduled reports pipeline ───────────────────────────────────────────────────────
# A scheduled report has four independent ways to never finish, and each leaves a different
# fingerprint: the scheduler never created a run (worker-dispatch down, report disabled, tenant
# not `active`), the run exists but its outbox row was never dispatched, the q:llm job keeps
# failing on the provider, or generation fails permanently on a quota/subscription check.
section 07 "scheduled reports pipeline"
{
    echo "== redis: q:llm carries generate_scheduled_report; q:dispatch owns the scheduler cron"
    echo "   flat q:llm + a fresh heartbeat = worker-llm is idle (problem is upstream of it)"
    redis_cli zcard q:llm
    redis_cli get q:llm:health-check
    redis_cli get q:dispatch:health-check
    echo
    echo "== tenants that have reports but cannot be scheduled: schedule_due_reports only walks"
    echo "   tenants with status = 'active' (db.operational_tenant_ids), so anything else is skipped"
    echo "   silently and its reports never create a run."
    echo "   NOTE: report rows live in each tenant's own database. With TENANT_DATABASES_ENABLED"
    echo "   on, the two control-database queries below hold no rows (the tables exist, the data"
    echo "   does not) and the per-tenant block below is the one that answers."
    sql "select t.status as tenant_status,
                count(*) filter (where r.enabled and r.archived_at is null) as active_reports,
                count(*) as all_reports,
                to_char(max(r.next_run_at), 'MM-DD HH24:MI') as latest_next_run
         from tenants t join scheduled_reports r on r.tenant_id = t.id
         group by 1 order by 2 desc"
    echo
    echo "== report definitions whose next run is already due (a due row that stays due means"
    echo "   the scheduler never reached the tenant)"
    sql "select count(*) as due_now,
                to_char(min(next_run_at), 'YYYY-MM-DD HH24:MI') as oldest_due,
                count(*) filter (where next_run_at is null) as never_scheduled
         from scheduled_reports where enabled and archived_at is null"
    echo
    echo "== outbox rows for report work that were never dispatched: a tenant left active, or the"
    echo "   dispatcher stuck, strands the run in 'queued' with no error anywhere"
} >> "$FILE"

mapfile -t report_rows < <(
    "${COMPOSE[@]}" exec -T postgres psql -U "$PG_USER" -d "$PG_DB" -X -A -t -F ' ' \
        -c "select t.id || ' ' || coalesce(r.database_name, '$PG_DB')
            from tenants t left join tenant_database_registry r on r.tenant_id = t.id
            where t.status = 'active' order by t.created_at limit 60" 2>/dev/null || true
)
{
    echo
    echo "== per-tenant report state (${#report_rows[@]} active tenants)"
    echo "   runs: queued = waiting for a worker, running = claimed, failed = gave up, succeeded = done"
} >> "$FILE"
for row in "${report_rows[@]:-}"; do
    [ -n "$row" ] || continue
    tid="${row%% *}"; db="${row#* }"
    [ -n "$db" ] || db="$PG_DB"
    {
        echo
        echo "── tenant $tid, database $db"
    } >> "$FILE"
    sql_db "$db" "select status, coalesce(error_code, '-') as error_code, count(*) as runs,
                         max(attempt_count) as max_attempts,
                         to_char(max(created_at), 'MM-DD HH24:MI:SS') as newest
                  from scheduled_report_runs where tenant_id = '${tid}'
                  group by 1, 2 order by 3 desc"
    echo "   -- the last runs: the newest row is where the pipeline stopped" >> "$FILE"
    sql_db "$db" "select r.name, r.trigger, r.status, r.attempt_count || '/' || r.max_retries
                         as attempts,
                         coalesce(r.error_code, '-') as error_code,
                         left(coalesce(r.error_detail, ''), 160) as detail,
                         length(coalesce(r.content, '')) as chars,
                         to_char(r.created_at, 'MM-DD HH24:MI:SS') as created,
                         to_char(r.started_at, 'MM-DD HH24:MI:SS') as started,
                         to_char(r.next_attempt_at, 'MM-DD HH24:MI:SS') as next_attempt
                  from scheduled_report_runs r where r.tenant_id = '${tid}'
                  order by r.created_at desc limit 8"
    sql_db "$db" "select queue_name, function_name, count(*) as rows,
                         max(attempts) as max_attempts,
                         to_char(min(created_at), 'MM-DD HH24:MI') as oldest,
                         left(min(coalesce(last_error, '')), 200) as example_error
                  from job_outbox
                  where dispatched_at is null
                        and function_name in ('generate_scheduled_report', 'deliver_report_message')
                  group by 1, 2"
    echo "   -- messenger deliveries: pending/sending rows sit under the per-minute sweep" >> "$FILE"
    sql_db "$db" "select platform, format, status, count(*) as rows, max(attempts) as max_attempts,
                         to_char(max(created_at), 'MM-DD HH24:MI') as newest,
                         left(min(coalesce(error_detail, '')), 160) as example_error
                  from scheduled_report_deliveries where tenant_id = '${tid}'
                  group by 1, 2, 3 order by 4 desc limit 20"
    echo "   -- the two gates generate_scheduled_report fails on permanently:" >> "$FILE"
    echo "      subscription_inactive (no active subscription) and quota_exceeded (monthly" >> "$FILE"
    echo "      assistant messages used up). Both are retried as 'queued', so they look stuck." >> "$FILE"
    sql_db "$db" "select status, assistant_tier,
                         assistant_monthly_messages as monthly_messages,
                         to_char(period_start, 'YYYY-MM-DD') as period_start,
                         to_char(period_end, 'YYYY-MM-DD') as period_end,
                         cancel_at_period_end
                  from subscriptions where tenant_id = '${tid}'
                  order by case when status = 'active' then 0 else 1 end, created_at desc limit 1"
    sql_db "$db" "select u.status, count(*) as messages,
                         to_char(max(u.created_at), 'MM-DD HH24:MI') as newest,
                         to_char(max(u.period_start), 'YYYY-MM-DD') as counted_period
                  from assistant_usage u where u.tenant_id = '${tid}'
                  group by 1 order by 2 desc"
    echo "   -- operator-facing read: the same run in the panel answers 4xx without a body," >> "$FILE"
    echo "      so a 'queued' run with no error and no attempt is the scheduler, not the model." >> "$FILE"
done

{
    echo
    echo "== how far each scheduled run reached (api view, last 40 runs across tenants)"
    echo "   an id missing here but queued in the database means the API never saw it either"
    grep -E 'scheduled-report|scheduled_reports' "$api_raw" 2>/dev/null \
        | grep -E 'POST|GET' | cut -c1-300 | tail -n 20
    echo
    echo "== worker logs"
} >> "$FILE"
logs_to worker-dispatch \
    'dispatched:' \
    'scheduled report dispatch failed' \
    'outbox dispatch failed' \
    'Traceback|"level": "error"|"level": "critical"' >> "$FILE"
logs_to worker-llm \
    'scheduled report generation failed' \
    'report semantic retrieval failed' \
    'report criteria' \
    'quota_exceeded|subscription_inactive' \
    'Traceback|"level": "error"|"level": "critical"' \
    'timed out|TimeoutError|ConnectError|refused|unreachable' >> "$FILE"
logs_to worker-notify \
    'report delivery crashed' \
    'report delivery finished' \
    'report delivery sweep failed' \
    'report delivery staging failed' \
    'report delivery role has no linked chat' \
    'report delivery render failed' \
    'failure digest' \
    'Traceback|"level": "error"|"level": "critical"' >> "$FILE"

# ── 08 call analysis pipeline ────────────────────────────────────────────────────────────
section 08 "call analysis pipeline"
{
    echo "== redis: queues and heartbeats (q:asr depth climbing with no heartbeat = worker-asr down)"
    redis_cli zcard q:asr
    redis_cli zcard q:llm
    redis_cli get q:asr:health-check
    redis_cli get q:llm:health-check
    redis_cli zcard q:dispatch
    redis_cli get q:dispatch:health-check
} >> "$FILE"

mapfile -t db_names < <(
    "${COMPOSE[@]}" exec -T postgres psql -U "$PG_USER" -d "$PG_DB" -X -A -t \
        -c "select database_name from tenant_database_registry
            where status = 'ready' order by 1. limit 40" 2>/dev/null || true
)
{
    echo
    echo "== jobs, outbox and calls per database"
    echo "   queued = never claimed, running = claimed, failed_retryable = will retry,"
    echo "   failed_terminal = dead lettered; undispatched outbox = the dispatcher never reached it"
} >> "$FILE"
for db in "$PG_DB" "${db_names[@]:-}"; do
    [ -n "$db" ] || continue
    {
        echo
        echo "── database $db"
    } >> "$FILE"
    sql_db "$db" "select kind, status, count(*) as jobs, max(attempt) as max_attempt,
                         min(error_code) as example_error
                  from jobs group by 1, 2 order by 1, 2"
    sql_db "$db" "select kind, error_code, count(*) as jobs,
                         left(min(coalesce(error_detail, '')), 300) as example_detail
                  from jobs where status in ('failed_retryable', 'failed_terminal')
                        and error_code is not null
                  group by 1, 2 order by 3 desc limit 20"
    sql_db "$db" "select status, count(*) as calls,
                         to_char(min(updated_at), 'MM-DD HH24:MI') as oldest,
                         to_char(max(updated_at), 'MM-DD HH24:MI') as newest
                  from calls group by 1 order by 2 desc"
    sql_db "$db" "select count(*) as undispatched,
                         to_char(min(created_at), 'MM-DD HH24:MI') as oldest,
                         left(min(coalesce(last_error, '')), 200) as example_error
                  from job_outbox where dispatched_at is null"
    sql_db "$db" "select queue_name, function_name, count(*) as rows, max(attempts) as max_attempts,
                         left(min(coalesce(last_error, '')), 200) as example_error
                  from job_outbox where dispatched_at is null group by 1, 2 order by 3 desc"
    sql_db "$db" "select status as run_status, count(*) as runs,
                         to_char(max(created_at), 'MM-DD HH24:MI') as newest
                  from analysis_runs group by 1 order by 2 desc"
    echo "   -- recent calls that are not finished (the symptom, per call)" >> "$FILE"
    sql_db "$db" "select c.id, c.status as call_status, c.error_code,
                         to_char(c.started_at, 'MM-DD HH24:MI') as started,
                         (t.call_id is not null) as has_transcript,
                         (select count(*) from analysis_runs r where r.call_id = c.id) as runs,
                         to_char(c.updated_at, 'MM-DD HH24:MI:SS') as updated
                  from calls c left join transcripts t on t.call_id = c.id
                  where c.status not in ('complete', 'canceled', 'missed')
                  order by c.updated_at desc limit 15"
    sql_db "$db" "select j.id, j.kind, j.status, j.attempt, j.error_code,
                         left(coalesce(j.error_detail, ''), 200) as error_detail,
                         to_char(j.queued_at, 'MM-DD HH24:MI:SS') as queued,
                         to_char(j.started_at, 'MM-DD HH24:MI:SS') as started,
                         to_char(j.locked_at, 'MM-DD HH24:MI:SS') as locked
                  from jobs j
                  where j.status in ('queued', 'running', 'failed_retryable', 'failed_terminal')
                  order by j.queued_at desc limit 25"
done

{
    echo
    echo "== worker logs"
} >> "$FILE"
logs_to worker-dispatch \
    'outbox dispatch failed' \
    'Traceback|"level": "error"|"level": "critical"' >> "$FILE"
logs_to worker-asr \
    'call ASR completed' \
    'asr_no_speech|no speech' \
    'immediate downstream dispatch failed' \
    'asr job already owned elsewhere' \
    'API key is required|voicesanj|VoiceSanj' \
    'Traceback|"level": "error"|"level": "critical"' \
    'timed out|TimeoutError|ConnectError|refused|unreachable' >> "$FILE"
logs_to worker-llm \
    'analysis step failed, trying the next provider' \
    'reanalysis failed' \
    'llm json invalid' \
    'llm call state is not claimable' \
    'API key is required|voicesanj|VoiceSanj' \
    'Traceback|"level": "error"|"level": "critical"' \
    'timed out|TimeoutError|ConnectError|refused|unreachable' >> "$FILE"

# ── 09 tenant database provisioning ─────────────────────────────────────────────────────
section 09 "tenant databases provisioning"
{
    echo "== a tenant without a ready registry row reads and writes the control database silently,"
    echo "   and one stuck in provisioning explains a meeting that never shows up"
    sql "select coalesce(r.status, '<no registry row>') as registry, t.status as tenant_status,
                count(*) as tenants
         from tenants t left join tenant_database_registry r on r.tenant_id = t.id
         group by 1, 2 order by 3 desc"
    sql "select status, count(*) as migrations, min(error_code) as error_code from tenant_data_migrations group by 1"
    sql "select status, step, count(*) as jobs, max(attempt) as max_attempt,
                min(error_code) as example_code,
                left(min(coalesce(error_detail, '')), 300) as example_detail
         from tenant_provisioning_jobs group by 1, 2 order by 1, 2"
    echo
    echo "== worker-provision logs"
} >> "$FILE"
logs_to worker-provision \
    'tenant database migration failed' \
    'tenant database provisioning failed' \
    'identity projection failed' \
    'global tenant reference' \
    'Traceback|"level": "error"|"level": "critical"' >> "$FILE"

# ── 10 metrics snapshot ─────────────────────────────────────────────────────────────────
section 10 "metrics snapshot"
{
    echo "== counters and gauges that name the failing stage."
    echo "   The API needs its bearer token; it is handed to the container through its environment"
    echo "   and is deliberately not part of any recorded command."
} >> "$FILE"
metrics_token="$(env_value METRICS_TOKEN)"
for service in api worker-asr worker-llm worker-meeting worker-dispatch \
               worker-provision worker-notify worker-emotion; do
    port=9100; [ "$service" = api ] && port=8000
    raw="$RAW/metrics-$service.txt"
    if [ "$service" = api ]; then
        "${COMPOSE[@]}" exec -T -e DIAG_TOKEN="$metrics_token" api \
            sh -c 'curl -fsS -H "Authorization: Bearer $DIAG_TOKEN" http://localhost:8000/metrics' \
            > "$raw" 2>/dev/null || true
    else
        "${COMPOSE[@]}" exec -T "$service" curl -fsS "http://localhost:9100/metrics" \
            > "$raw" 2>/dev/null || true
    fi
    {
        echo
        echo "-- $service ($(wc -l < "$raw" | tr -d ' ') sample lines)"
        grep -E '^(cbi_queue_depth|cbi_outbox_pending|cbi_outbox_oldest_seconds|cbi_oldest_job_seconds|cbi_jobs_failed_retryable|cbi_dead_letter_total|cbi_calls_stuck|cbi_meeting_failures_total|cbi_meeting_chunks_total|cbi_provider_tasks|cbi_asr_call_attempts_total|cbi_llm_json_failures_total|cbi_scheduled_report_attempts_total|cbi_scheduled_report_retries_total|cbi_scheduled_report_stuck_total|cbi_scheduled_report_final_failures_total|cbi_messenger_pending|cbi_messenger_delivery_total)' \
            "$raw" 2>/dev/null | head -100
        if [ "$service" = api ]; then
            echo "   -- API traffic on the paths of this investigation:"
            grep -E '^cbi_http_requests_total\{.*(jalase|meetings|/v1/calls)' "$raw" 2>/dev/null | head -40
            echo "   -- 5xx served:"
            grep -E '^cbi_http_requests_total\{.*status="5' "$raw" 2>/dev/null | head -30
        fi
    } >> "$FILE"
done

# ── 11 everything else: error level only ────────────────────────────────────────────────
section 11 "other services error level"
for service in worker-notify worker-emotion worker-assistant worker-organization-data worker-tenant-backup; do
    logs_to "$service" 'Traceback|"level": "error"|"level": "critical"' 'ERROR|CRITICAL' >> "$FILE"
done

# ── 12 bundle ───────────────────────────────────────────────────────────────────────────
archive="${OUT}.tar.gz"
if tar -czf "$archive" -C "$(dirname "$OUT")" "$(basename "$OUT")"; then
    echo
    echo "report:  $OUT"
    echo "archive: $archive ($(du -h "$archive" | cut -f1))"
    echo
    echo "send the archive back; if it is large, send only the 0*.txt files in $OUT."
else
    echo "archive could not be written; send the directory $OUT instead" >&2
fi
