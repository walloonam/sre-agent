from __future__ import annotations

import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.analyzers.gemini import GeminiClient
from app.clients.loki import LokiClient
from app.clients.prometheus import PrometheusClient
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.graph.workflow import WorkflowDeps, build_workflow
from app.notifications.slack import SlackNotifier
from app.remediators.k8s_stub import K8sRemediator
from app.store.file_store import FileIncidentStore


setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name)
app.include_router(router)
app.state.workflow = None
app.state.store = None

cors_origins = [o.strip() for o in settings.cors_origins.split(",")] if settings.cors_origins else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins if cors_origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

dist_path = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=dist_path, html=True), name="frontend")


@app.on_event("startup")
async def init_app() -> None:
    """Initialize shared resources on startup."""
    prom = PrometheusClient(base_url=settings.prom_url, timeout=settings.request_timeout, retries=settings.request_retries)
    loki = LokiClient(base_url=settings.loki_url, timeout=settings.request_timeout, retries=settings.request_retries)
    gemini = GeminiClient(api_key=settings.gemini_api_key, model=settings.gemini_model)
    store = FileIncidentStore(settings.history_dir)
    slack = SlackNotifier(settings.slack_webhook)
    remediator = K8sRemediator(dry_run=settings.dry_run, enable_remediation=settings.enable_remediation)
    deps: WorkflowDeps = {
        "prom": prom,
        "loki": loki,
        "gemini": gemini,
        "store": store,
        "slack": slack,
        "remediator": remediator,
        "enable_gemini": settings.enable_gemini,
        "dry_run": settings.dry_run,
        "enable_remediation": settings.enable_remediation,
    }
    workflow = build_workflow(deps)
    app.state.workflow = workflow
    app.state.store = store
    logger.info("Application initialized with dry_run=%s, enable_gemini=%s", settings.dry_run, settings.enable_gemini)


def get_app() -> FastAPI:
    """Return FastAPI app (for ASGI servers)."""
    return app
