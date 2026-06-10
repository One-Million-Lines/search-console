"""AI log + global settings endpoints (transparency + configuration view)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..config import settings
from ..db import get_session
from ..models import AILog
from ..schemas import AILogOut
from ..services.gsc_service import (
    inspect_global_gsc_config,
    list_global_properties,
    test_global_connection,
)

router = APIRouter(tags=["settings"])


@router.get("/api/ai-logs", response_model=list[AILogOut])
def list_ai_logs(project_id: int | None = None, limit: int = 100, db: Session = Depends(get_session)):
    stmt = select(AILog).order_by(AILog.created_at.desc()).limit(limit)
    if project_id is not None:
        stmt = (
            select(AILog)
            .where(AILog.project_id == project_id)
            .order_by(AILog.created_at.desc())
            .limit(limit)
        )
    return [AILogOut.from_row(log) for log in db.exec(stmt).all()]


@router.get("/api/settings")
def get_settings():
    """Return non-secret configuration + booleans indicating which keys are set.

    Secrets themselves are never returned; the UI only needs to know whether they
    are configured. Editing is done via the local ``.env`` file (local-first design).
    """
    gsc_config = inspect_global_gsc_config()
    return {
        "llm": {
            "provider": settings.LLM_PROVIDER,
            "model": settings.LLM_MODEL,
            "base_url": settings.LLM_BASE_URL,
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
            "api_key_set": settings.llm_enabled,
            "mode": "llm" if settings.llm_enabled else "heuristic",
        },
        "gsc": {
            "mode": "api" if gsc_config["setup_complete"] else "not_configured",
            "project_creation_requires_valid_connection": True,
            **gsc_config,
        },
        "images": {"provider": settings.IMAGE_PROVIDER, "model": settings.IMAGE_MODEL},
        "crawler": {
            "max_pages": settings.CRAWLER_MAX_PAGES,
            "max_depth": settings.CRAWLER_MAX_DEPTH,
            "user_agent": settings.CRAWLER_USER_AGENT,
        },
        "data_dir": settings.data_dir,
    }


@router.get("/api/settings/gsc")
def get_gsc_setup_status():
    """Return detailed Search Console setup status for onboarding UI."""
    return inspect_global_gsc_config()


@router.post("/api/settings/gsc/test-connection")
def test_gsc_setup_connection():
    """Test GSC connection and return linked properties."""
    return test_global_connection()


@router.get("/api/settings/gsc/properties")
def get_gsc_properties():
    """Return linked Search Console properties (domains) for selection."""
    try:
        properties = list_global_properties()
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, str(e)) from e
    return {"properties": properties}
