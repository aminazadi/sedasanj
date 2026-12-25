from __future__ import annotations

import re
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from copy import deepcopy
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from app.body_limit import BodyLimitMiddleware
from app.config import get_settings
from app.db import assert_database_runtime_ready, assert_rls_enforced, dispose_engine
from app.errors import error_body, install_error_handlers
from app.logging import configure_logging, log_context
from app.metrics import http_request_seconds, http_requests_total
from app.route_inspection import api_routes, auth_kind, scope_names
from app.routers import (
    account,
    admin,
    admin_jalase_achievements,
    admin_jalase_customers,
    admin_jalase_output_types,
    admin_jalase_store,
    admin_logs,
    admin_messenger,
    admin_users,
    ai_instructions,
    api_pricing,
    assistant,
    assistant_exports,
    auth,
    billing,
    calls,
    commerce,
    contact_summary,
    contacts,
    exports,
    extensions,
    health,
    help,
    ingest,
    integration_api,
    internal_logs,
    internal_tools,
    jalase_catalog,
    jalase_negar_app,
    jalase_negar_downloads,
    jalase_negar_releases,
    jalase_org_menu,
    jalase_push,
    jalase_sedasanj_intro,
    kpi,
    meetings,
    messenger,
    ml_models,
    module_updates,
    organization_data,
    organization_memories,
    phone_auth,
    platform_backups,
    public_assistant,
    quick_demo,
    scheduled_reports,
    site_pages,
    site_scripts,
    sms_templates,
    social_accounts,
    social_auth,
    speaker_profiles,
    storage_plans,
    tasks,
    tenant_restores,
    token_packages,
    voice,
    webhooks,
)
from app.services import assistant_socket, pbx_bridge
from app.services.queue import get_queue
from app.services.ratelimit import close_redis
from app.services.storage import get_storage

API_TITLE = "sedasanj (voicesanj)"


def _referenced_component_schemas(value: object) -> set[str]:
    referenced: set[str] = set()
    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
            referenced.add(ref.rsplit("/", 1)[-1])
        for child in value.values():
            referenced.update(_referenced_component_schemas(child))
    elif isinstance(value, list):
        for child in value:
            referenced.update(_referenced_component_schemas(child))
    return referenced


def _prune_unreferenced_schemas(schema: dict[str, object]) -> None:
    components = schema.get("components")
    paths = schema.get("paths")
    if not isinstance(components, dict) or not isinstance(paths, dict):
        return
    schemas = components.get("schemas")
    if not isinstance(schemas, dict):
        return

    required = _referenced_component_schemas(paths)
    pending = list(required)
    while pending:
        name = pending.pop()
        dependencies = _referenced_component_schemas(schemas.get(name))
        for dependency in dependencies - required:
            required.add(dependency)
            pending.append(dependency)
    components["schemas"] = {
        name: definition for name, definition in schemas.items() if name in required
    }


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level)
    await assert_rls_enforced()
    await assert_database_runtime_ready()
    await get_storage().ensure_bucket()
    await assistant_socket.start()
    yield
    await assistant_socket.close()
    await get_queue().close()
    await close_redis()
    await dispose_engine()


# Operations carrying one of these tags are never published: the assistant is reachable only
# from the signed-in SedaSanj panel, never by third parties.
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")
PRIVATE_OPENAPI_TAGS = frozenset(
    {
        "admin",
        "internal",
        "assistant",
        "call assistant",
        "organization memory",
        "meetings",
        "jalase-negar updates",
        "ml models",
    }
)


# The customer API contract is an allowlist: what an integrator needs to call the platform with an
# API key, manage keys and webhooks, and read error help. Panel-only routes (billing, tasks,
# account data, checkout, quick demo, Jalase-Negar push ...) are deliberately not published.
REDOC_ASSETS = Path(__file__).parent / "assets" / "redoc"

CUSTOMER_API_PREFIXES = (
    "/v1/ingest/",
    "/v1/integration/",
    "/v1/crm/",
    "/v1/webhooks",
    "/v1/auth/api-keys",
    "/v1/auth/login",
    "/v1/auth/refresh",
    "/v1/help/errors/",
)


def _public_paths(paths: dict[str, Any]) -> dict[str, Any]:
    """Keep only the documented customer integration operations."""
    public: dict[str, Any] = {}
    for path, operations in paths.items():
        if not path.startswith(CUSTOMER_API_PREFIXES):
            continue
        kept = {
            method: operation
            for method, operation in operations.items()
            if not (
                isinstance(operation, dict)
                and PRIVATE_OPENAPI_TAGS & set(operation.get("tags", []))
            )
        }
        if kept:
            public[path] = kept
    return public


CUSTOMER_API_DESCRIPTION = """
Customer and Asterisk integration API. Archive uploads use the format configured on each API key.

**Authentication.** Machine routes take an API key as `Authorization: Bearer <key>` or
`X-API-Key: <key>`. Panel routes take a user JWT. A key only works on the routes whose
scope it carries; every operation lists its scope in `x-required-scope`.

| Scope | Allows |
| --- | --- |
| `ingest:write` | Upload calls, voicemails, missed calls and extensions |
| `module:sync` | PBX module updates, reports and diagnostics |
| `crm:write` | Write and read CRM outcomes |
| `calls:read` | Read call results under `/v1/integration/calls` |
| `contacts:read` | Look up a contact by phone number |

Keys can also carry an expiry date and an allowed IP list. There is no key scope for the
in-panel assistant.

**Errors.** Every failure is `{"error": {"code", "message", "retryable", "request_id"}}`.
`429 rate_limited` carries `Retry-After` (seconds). Reads and writes have separate budgets
per key.

**Pagination.** List routes return `items` and `next_cursor`; pass `next_cursor` as `cursor`
for the next page. Treat the cursor as opaque.

**Idempotency.** Uploads deduplicate on `asterisk_uniqueid`; `Idempotency-Key` additionally
rejects a reused ID with different numbers (`409 conflict_idempotency`). CRM outcomes are
upserts keyed by `external_lead_id`; an older `occurred_at` never overwrites a newer one.

**Webhooks.** Events are pushed to your endpoint; manage them under `/v1/webhooks`.
`GET /v1/webhooks/events` lists the events and the signature recipe.
""".strip()


def _declare_security(schema: dict[str, Any]) -> None:
    """Set each operation's security, scope and error responses from its real dependencies."""
    routes = {
        (route.path, method): route for route in api_routes() for method in route.methods or ()
    }
    components = schema.setdefault("components", {})
    components.setdefault("schemas", {})["Error"] = {
        "type": "object",
        "required": ["error"],
        "properties": {
            "error": {
                "type": "object",
                "required": ["code", "message", "retryable", "request_id"],
                "properties": {
                    "code": {"type": "string"},
                    "message": {"type": "string"},
                    "retryable": {"type": "boolean"},
                    "request_id": {"type": "string"},
                },
            }
        },
    }
    error_body = {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}
    for path, operations in schema.get("paths", {}).items():
        for method, operation in operations.items():
            if not isinstance(operation, dict):
                continue
            route = routes.get((path, method.upper()))
            kind = auth_kind(route) if route is not None else "user"
            responses = operation.setdefault("responses", {})
            if kind == "api_key":
                operation["security"] = [{"AgentBearer": []}, {"AgentHeader": []}]
                scopes = sorted(scope_names(route)) if route is not None else []
                if scopes:
                    operation["x-required-scope"] = scopes[0]
                    operation["description"] = (
                        f"{operation.get('description', '')}\n\nRequired API key scope: "
                        f"`{scopes[0]}`."
                    ).strip()
                responses.setdefault(
                    "401", {"description": "Missing, invalid, revoked or expired API key."}
                )["content"] = error_body
                responses.setdefault(
                    "403", {"description": "Missing scope, IP not allowed or tenant suspended."}
                )["content"] = error_body
                responses.setdefault("429", {"description": "Rate limit exceeded."}).update(
                    {
                        "content": error_body,
                        "headers": {
                            "Retry-After": {
                                "description": "Seconds to wait before retrying.",
                                "schema": {"type": "integer"},
                            }
                        },
                    }
                )
            elif kind == "user":
                operation["security"] = [{"CustomerJWT": []}]
                responses.setdefault("401", {"description": "Missing or invalid user token."})[
                    "content"
                ] = error_body
            else:
                operation["security"] = []
            operation["parameters"] = [
                parameter
                for parameter in operation.get("parameters", [])
                if str(parameter.get("name", "")).lower() not in {"authorization", "x-api-key"}
            ]


def create_app() -> FastAPI:
    app = FastAPI(
        title=API_TITLE,
        version="1.0.0",
        description="Post-call Persian voice analytics (ASR + LLM), multi-tenant.",
        lifespan=lifespan,
        # The full schema lists staff and assistant routes; only the filtered customer spec
        # below is published.
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    settings = get_settings()
    origins = settings.cors_origin_list
    app.add_middleware(
        BodyLimitMiddleware,
        json_limit=settings.max_json_body_bytes,
        absolute_limit=settings.max_request_bytes,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_origin_regex=None if origins else r"http://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "authorization",
            "content-type",
            "idempotency-key",
            "x-api-key",
            "x-auth-transport",
            "x-cbi-archive-password",
            "x-request-id",
        ],
        expose_headers=["x-request-id", "retry-after"],
    )

    @app.middleware("http")
    async def observability(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        supplied_id = request.headers.get("x-request-id", "")
        # Echoed in headers and logs, so accept only a short, plain token (log/header injection).
        request_id = supplied_id if REQUEST_ID_PATTERN.fullmatch(supplied_id) else str(uuid.uuid4())
        request.state.request_id = request_id
        log_context(request_id=request_id, tenant_id=None, call_id=None)
        if request.method == "POST" and request.url.path == "/v1/ml/models":
            ml_limit = get_settings().max_ml_model_bytes + 1024 * 1024
            declared_ml = request.headers.get("content-length", "")
            if declared_ml.isdigit() and int(declared_ml) > ml_limit:
                return JSONResponse(
                    status_code=422,
                    content=error_body(
                        "ml_model_invalid",
                        "the model is larger than the allowed size; export a smaller model",
                        False,
                        request_id,
                    ),
                    headers={"X-Request-ID": request_id},
                )
        if request.method == "POST" and request.url.path == "/v1/admin/jalase-negar/releases":
            # Multipart bodies are spooled before the handler runs, so refuse oversized ones here.
            limit = get_settings().max_jalase_negar_apk_bytes + 1024 * 1024
            declared = request.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > limit:
                return JSONResponse(
                    status_code=413,
                    content=error_body(
                        "archive_too_large",
                        "the APK is larger than the allowed size; shrink the build",
                        False,
                        request_id,
                    ),
                    headers={"X-Request-ID": request_id},
                )
        if request.method == "POST" and request.url.path == "/v1/admin/jalase-negar/desktop-builds":
            desktop_limit = get_settings().max_jalase_negar_desktop_bytes + 1024 * 1024
            declared_desktop = request.headers.get("content-length", "")
            if declared_desktop.isdigit() and int(declared_desktop) > desktop_limit:
                return JSONResponse(
                    status_code=413,
                    content=error_body(
                        "archive_too_large",
                        "the installer is larger than the allowed size; shrink the build",
                        False,
                        request_id,
                    ),
                    headers={"X-Request-ID": request_id},
                )
        started = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - started
        route = request.scope.get("route")
        # Unmatched URLs share one label: a scanner hitting random paths must not create an
        # unbounded number of Prometheus series.
        path = getattr(route, "path", "unmatched")
        http_requests_total.labels(
            method=request.method, path=path, status=str(response.status_code)
        ).inc()
        http_request_seconds.labels(method=request.method, path=path).observe(elapsed)
        response.headers["X-Request-ID"] = request_id
        if request.url.path.startswith("/v1/social-auth/"):
            response.headers["Cache-Control"] = "no-store"
        if request.url.path.startswith("/v1/jalase-negar/android/"):
            # A revoked release must stop being offered or served at once, errors included.
            response.headers["Cache-Control"] = "no-store"
        return response

    install_error_handlers(app)
    for module in (
        health,
        auth,
        phone_auth,
        social_accounts,
        social_auth,
        quick_demo,
        sms_templates,
        token_packages,
        tenant_restores,
        ingest,
        api_pricing,
        integration_api,
        calls,
        contact_summary,
        contacts,
        extensions,
        exports,
        tasks,
        billing,
        commerce,
        site_scripts,
        voice,
        webhooks,
        account,
        assistant,
        assistant_exports,
        public_assistant,
        internal_tools,
        organization_data,
        organization_memories,
        scheduled_reports,
        kpi,
        speaker_profiles,
        storage_plans,
        meetings,
        messenger,
        ai_instructions,
        module_updates,
        jalase_catalog,
        jalase_negar_app,
        jalase_negar_downloads,
        jalase_negar_releases,
        jalase_push,
        jalase_sedasanj_intro,
        ml_models,
        help,
        internal_logs,
        site_pages,
        admin_jalase_achievements,
        admin_jalase_customers,
        admin_jalase_store,
        admin_logs,
        admin_messenger,
        admin_jalase_output_types,
        admin_users,
        jalase_org_menu,
        platform_backups,
        admin,
    ):
        app.include_router(module.router)

    @app.get("/v1/openapi/customer.json", include_in_schema=False)
    async def customer_openapi() -> JSONResponse:
        schema = deepcopy(app.openapi())
        schema["info"] = {
            "title": API_TITLE,
            "version": "1.0.0",
            "description": CUSTOMER_API_DESCRIPTION,
        }
        schema["paths"] = _public_paths(schema.get("paths", {}))
        _prune_unreferenced_schemas(schema)
        components = schema.setdefault("components", {})
        components["securitySchemes"] = {
            "CustomerJWT": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
            "AgentBearer": {"type": "http", "scheme": "bearer"},
            "AgentHeader": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
        }
        _declare_security(schema)
        ingest_operation = schema["paths"]["/v1/ingest/calls"]["post"]
        ingest_operation["description"] = f"""
Upload one call using the archive format configured on the authenticated API key.
The request must use HTTPS and `multipart/form-data`. Authentication accepts either
`Authorization: Bearer <api-key>` or `X-API-Key: <api-key>`.

Required form fields: `file`, `asterisk_uniqueid`, `caller_number`, `dialed_number`,
`started_at`, and `ended_at`. Optional fields: `direction`, `agent_extension`,
`campaign_id`, `source`, and `external_reference`.
Retries are deduplicated on the Asterisk unique ID and return the original call. When you
send `Idempotency-Key`, a repeat of the same unique ID with a different caller or dialed
number is rejected with `409 conflict_idempotency` instead of returning the original call.

```bash
gzip -c call.wav > call.wav.gz
curl -X POST "$CBI_URL/v1/ingest/calls" \\
  -H "Authorization: Bearer $CBI_API_KEY" \\
  -H "Idempotency-Key: 1750000000.42" \\
  -F "file=@call.wav.gz;type=application/gzip" \\
  -F "asterisk_uniqueid=1750000000.42" \\
  -F "caller_number=09120000000" -F "dialed_number=1000" \\
  -F "started_at=2026-09-21T08:00:00Z" -F "ended_at=2026-09-21T08:02:00Z"
```

For password-protected ZIP, create an AES-256 archive containing exactly one root-level
WAV and add `X-CBI-Archive-Password`. Never put the password in a URL or query string.

```bash
7z a -tzip -mem=AES256 -p"$CBI_ARCHIVE_PASSWORD" call.zip call.wav
curl -X POST "$CBI_URL/v1/ingest/calls" \\
  -H "X-API-Key: $CBI_API_KEY" \\
  -H "X-CBI-Archive-Password: $CBI_ARCHIVE_PASSWORD" \\
  -H "Idempotency-Key: 1750000000.42" \\
  -F "file=@call.zip;type=application/zip" \\
  -F "asterisk_uniqueid=1750000000.42" \\
  -F "caller_number=09120000000" -F "dialed_number=1000" \\
  -F "started_at=2026-09-21T08:00:00Z" -F "ended_at=2026-09-21T08:02:00Z"
```

Compressed uploads are limited to {settings.max_upload_bytes // (1024 * 1024)} MiB;
the extracted WAV is limited to {settings.max_extracted_audio_bytes // (1024 * 1024)} MiB;
the maximum compression ratio is {settings.max_archive_compression_ratio}:1. ZIP rejects
multiple entries, directories, links, nested paths, non-WAV files, unsafe paths, non-AES
encryption, and AES strengths below 256 bits. GZIP must extract to one valid WAV stream.
The extracted file must pass the PCM, sample-rate, channel, and duration checks.
""".strip()
        ingest_responses = ingest_operation.setdefault("responses", {})
        # Keep the generated 401/403/429 entries (they carry the error schema and Retry-After).
        for status_code, details in {
            "400": {"description": "Invalid metadata or malformed request."},
            "402": {"description": "Insufficient processing credit."},
            "413": {"description": "Compressed or extracted file exceeds a limit."},
            "415": {"description": "Unsupported archive or invalid WAV media."},
            "422": {
                "description": (
                    "Archive format mismatch, unsafe archive, or missing/invalid ZIP password."
                )
            },
            "409": {"description": "Same unique ID resent with different caller or dialed number."},
        }.items():
            ingest_responses.setdefault(status_code, details)
        return JSONResponse(schema)

    @app.get("/v1/docs/customer", include_in_schema=False, response_class=HTMLResponse)
    async def customer_docs() -> HTMLResponse:
        # ReDoc is served from this API (no CDN, no Google Fonts) so the docs also work on
        # networks that cannot reach third-party hosts.
        return get_redoc_html(
            openapi_url="/v1/openapi/customer.json",
            title=API_TITLE,
            redoc_js_url="/v1/docs/assets/redoc.standalone.js",
            redoc_favicon_url="/v1/docs/assets/favicon.svg",
            with_google_fonts=False,
        )

    @app.get("/v1/docs/assets/redoc.standalone.js", include_in_schema=False)
    async def customer_docs_script() -> FileResponse:
        return FileResponse(
            REDOC_ASSETS / "redoc.standalone.js",
            media_type="text/javascript",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/v1/docs/assets/favicon.svg", include_in_schema=False)
    async def customer_docs_favicon() -> FileResponse:
        return FileResponse(
            Path(__file__).parent / "assets" / "sedasanj-logo.svg",
            media_type="image/svg+xml",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    return app


app = pbx_bridge.SocketApp(assistant_socket.sio, other_asgi_app=create_app())
