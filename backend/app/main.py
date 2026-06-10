"""OrganicLoop FastAPI application entrypoint.

Wires configuration, database initialization, the background scheduler, all API
routers, and (optionally) serves the built frontend as a single-page app.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .routes import (
    articles,
    briefs,
    clusters,
    crawl,
    dashboard,
    gsc,
    images,
    jobs,
    opportunities,
    performance,
    projects,
    queries,
    scheduler,
    settings as settings_routes,
)
from .services.scheduler_service import SchedulerService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create data directories, initialize the DB, and start the scheduler."""
    for d in (settings.data_dir, settings.images_dir, settings.exports_dir, settings.logs_dir):
        os.makedirs(d, exist_ok=True)
    init_db()
    try:
        SchedulerService.start()
    except Exception:
        pass
    yield
    try:
        SchedulerService.shutdown()
    except Exception:
        pass


app = FastAPI(title="OrganicLoop API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    projects.router,
    gsc.router,
    crawl.router,
    queries.router,
    opportunities.router,
    clusters.router,
    briefs.router,
    articles.router,
    images.router,
    performance.router,
    scheduler.router,
    jobs.router,
    dashboard.router,
    settings_routes.router,
):
    app.include_router(router)


@app.get("/api/health")
def health():
    """Liveness probe + a quick view of the active AI/GSC mode."""
    return {
        "ok": True,
        "llm_mode": "llm" if settings.llm_enabled else "heuristic",
        "gsc_mode": "api" if settings.GSC_CREDENTIALS_FILE else "sample",
    }


# --- Optional: serve the built frontend (production) ---
_static = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.isdir(_static):
    app.mount("/assets", StaticFiles(directory=os.path.join(_static, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        return FileResponse(os.path.join(_static, "index.html"))
