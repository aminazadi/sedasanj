"""Public health route and browser-based administration pages."""

import os
from pathlib import Path

from starlette.concurrency import run_in_threadpool

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse

from ..dependencies import authorize_admin

from asr_service.domain.catalog import CATALOG, TINYASR_EN_FA_ID
from asr_service.services.inference import AsrModelUnavailableError, load
from asr_service.infrastructure.storage import MODEL_DIR
from asr_service.services import gpu_runtime
from asr_service.services.task_queue import QUEUE_LIMIT, is_draining, queue_depth, queue_stats
from asr_service.services.ingress import UploadCapacityError, ensure_spool_capacity
from asr_service.web.dashboard import render_admin_page
from asr_service.web.logs_page import LOGS_PAGE

from ..schemas.responses import HealthResponse

router = APIRouter()

# Yekan Bakh (Fontiran) web fonts shipped with the service; the dashboard loads them locally.
FONT_DIR = Path(__file__).resolve().parents[2] / "web" / "fonts"
ADMIN_FONTS = frozenset({"YekanBakh-Regular.woff2", "YekanBakh-SemiBold.woff2", "YekanBakh-Bold.woff2"})


@router.get("/admin/fonts/{name}", include_in_schema=False)
def admin_font(name: str):
    if name not in ADMIN_FONTS:
        raise HTTPException(status_code=404, detail="font not found")
    return FileResponse(
        FONT_DIR / name,
        media_type="font/woff2",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@router.get("/live", include_in_schema=False)
async def live():
    return {"status": "ok"}


@router.get("/ready", include_in_schema=False)
async def ready():
    installed = [
        model_id
        for model_id in CATALOG
        if (MODEL_DIR / model_id / ".complete").exists()
    ]
    depth = queue_depth()
    reasons = []
    if not installed:
        reasons.append("no_model_installed")
    if os.getenv("ASR_REQUIRE_TINYASR_EN_FA") == "1":
        try:
            await run_in_threadpool(load, TINYASR_EN_FA_ID)
        except AsrModelUnavailableError:
            reasons.append("ASR-TINYASR-0001")
    if depth >= QUEUE_LIMIT:
        reasons.append("task_queue_full")
    if is_draining():
        reasons.append("draining")
    try:
        ensure_spool_capacity(MODEL_DIR.parent / "tasks")
    except UploadCapacityError:
        reasons.append("spool_capacity_low")
    payload = {
        "status": "ready" if not reasons else "degraded",
        "ready": not reasons,
        "reasons": reasons,
        "tasks": {"active": depth, "capacity": QUEUE_LIMIT},
        "oldest_waiting_seconds": queue_stats()["oldest_waiting_seconds"],
        "quarantined_gpus": sum(
            1 for device in gpu_runtime.discover_gpus() if gpu_runtime.is_quarantined(device["uuid"])
        ),
    }
    return JSONResponse(payload, status_code=200 if not reasons else 503)


@router.get("/metrics", include_in_schema=False, dependencies=[Depends(authorize_admin)])
async def metrics():
    """Prometheus text metrics for queue depth, waiting age and GPU health (administrator only)."""
    stats = queue_stats()
    lines = [
        "# TYPE aiservice_tasks gauge",
        *(
            f'aiservice_tasks{{kind="{item["kind"]}",status="{item["status"]}"}} {item["n"]}'
            for item in stats["counts"]
        ),
        "# TYPE aiservice_oldest_waiting_seconds gauge",
        f"aiservice_oldest_waiting_seconds {stats['oldest_waiting_seconds']}",
        "# TYPE aiservice_draining gauge",
        f"aiservice_draining {int(is_draining())}",
        "# TYPE aiservice_gpu_quarantined gauge",
        "# TYPE aiservice_gpu_active gauge",
    ]
    for device in gpu_runtime.snapshot().get("devices", []):
        label = f'gpu="{device["uuid"]}"'
        lines.append(f"aiservice_gpu_quarantined{{{label}}} {int(bool(device['quarantined']))}")
        lines.append(f"aiservice_gpu_active{{{label}}} {device['active']}")
    return PlainTextResponse("\n".join(lines) + "\n")


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check service health",
    description="Returns liveness, installed-model readiness, and persistent queue utilization. This endpoint is public.",
    tags=["System"],
)
async def health():
    """Report service liveness, readiness, and task-queue capacity."""

    installed = [model_id for model_id in CATALOG if (MODEL_DIR / model_id / ".complete").exists()]
    return {
        "status": "ok",
        "ready": bool(installed),
        "installed_models": installed,
        "tasks": {"active": queue_depth(), "capacity": QUEUE_LIMIT},
    }


@router.get(
    "/admin",
    response_class=HTMLResponse,
    summary="Open administration dashboard",
    description="Serves the main Persian administration dashboard.",
    response_description="The Persian administration dashboard HTML document.",
    tags=["Administration UI"],
)
def admin():
    """Serve the main browser-based administration dashboard."""

    return render_admin_page("dashboard")


@router.get(
    "/admin/history",
    response_class=HTMLResponse,
    summary="Open usage history",
    description="Serves the dashboard with the usage-history view selected.",
    response_description="The Persian administration dashboard HTML document.",
    tags=["Administration UI"],
)
def admin_history():
    """Serve the administration dashboard at its usage-history URL."""

    return render_admin_page("usage")


@router.get(
    "/admin/models",
    response_class=HTMLResponse,
    summary="Open model management",
    description="Serves the dashboard with the model-management view selected.",
    response_description="The Persian administration dashboard HTML document.",
    tags=["Administration UI"],
)
def admin_models():
    """Serve the administration dashboard at its model-management URL."""

    return render_admin_page("models")


@router.get(
    "/admin/keys",
    response_class=HTMLResponse,
    summary="Open API key management",
    description="Serves the dedicated API-key management page.",
    response_description="The Persian administration dashboard HTML document.",
    tags=["Administration UI"],
)
def admin_keys():
    """Serve the API-key management page."""

    return render_admin_page("keys")


@router.get(
    "/admin/settings",
    response_class=HTMLResponse,
    summary="Open network settings",
    description="Serves the network settings page.",
    response_description="The Persian administration dashboard HTML document.",
    tags=["Administration UI"],
)
def admin_settings():
    """Serve the network settings page."""

    return render_admin_page("settings")


@router.get(
    "/admin/logs",
    response_class=HTMLResponse,
    summary="Open service logs",
    description="Serves the in-process log console for this AI service.",
    response_description="The Persian log console HTML document.",
    tags=["Administration UI"],
)
def admin_logs():
    """Serve the standalone log console page."""

    return LOGS_PAGE


@router.get(
    "/admin/security-events",
    response_class=HTMLResponse,
    summary="Open rejected-request history",
    description="Serves the network-policy rejection history page.",
    response_description="The Persian administration dashboard HTML document.",
    tags=["Administration UI"],
)
def admin_security_events():
    """Serve the rejected-request history page."""

    return render_admin_page("security")
