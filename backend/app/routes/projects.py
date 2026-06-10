"""Project CRUD endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..db import get_session
from ..models import GscCredential, Project
from ..schemas import ProjectIn, ProjectOut, ProjectPatch
from ..services.gsc_service import inspect_global_gsc_config, validate_project_property
from ..utils.common import now

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _enforce_project_gsc_requirements(gsc_property_url: str | None) -> dict:
    """Ensure project creation/update has valid GSC access and a linked property."""
    config = inspect_global_gsc_config()
    if not config["setup_complete"]:
        missing = config["missing_env"] + config["missing_files"]
        details = ", ".join(missing) if missing else "invalid configuration"
        raise HTTPException(
            400,
            (
                "Google Search Console setup is incomplete. "
                f"Missing/invalid: {details}. Configure it in Settings before creating projects."
            ),
        )
    try:
        validate_project_property(gsc_property_url)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, str(e)) from e
    return config


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_session)):
    rows = db.exec(select(Project).order_by(Project.created_at.desc())).all()
    return [ProjectOut.from_row(p) for p in rows]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectIn, db: Session = Depends(get_session)):
    config = _enforce_project_gsc_requirements(body.gsc_property_url)
    project = Project(**body.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    # Project creation implies a valid, linked Search Console connection.
    db.add(
        GscCredential(
            project_id=project.id,
            auth_type=(
                config["credentials_type"]
                if config["credentials_type"] in {"service_account", "oauth_client"}
                else "api"
            ),
            property_url=project.gsc_property_url,
            status="connected",
        )
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.from_row(project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_session)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    return ProjectOut.from_row(project)


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, patch: ProjectPatch, db: Session = Depends(get_session)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    patch_data = patch.model_dump(exclude_unset=True)
    if "gsc_property_url" in patch_data:
        _enforce_project_gsc_requirements(patch_data.get("gsc_property_url"))
    for k, v in patch_data.items():
        setattr(project, k, v)
    project.updated_at = now()
    db.add(project)
    db.commit()
    if "gsc_property_url" in patch_data:
        cred = db.exec(
            select(GscCredential).where(GscCredential.project_id == project_id)
        ).first()
        if not cred:
            config = inspect_global_gsc_config()
            cred = GscCredential(
                project_id=project_id,
                auth_type=(
                    config["credentials_type"]
                    if config["credentials_type"] in {"service_account", "oauth_client"}
                    else "api"
                ),
                status="connected",
            )
        cred.property_url = project.gsc_property_url
        cred.updated_at = now()
        db.add(cred)
        db.commit()
    db.refresh(project)
    return ProjectOut.from_row(project)


@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_session)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    # Cascade-delete owned records.
    from ..models import (
        Article, ContentBrief, GscCredential, GscImportRun, ImageAsset,
        Opportunity, PerformanceSnapshot, SchedulerJob, SearchQuery, TopicCluster, WebsitePage,
    )

    for model in (
        Article, ContentBrief, ImageAsset, Opportunity, PerformanceSnapshot,
        SchedulerJob, SearchQuery, TopicCluster, WebsitePage, GscCredential, GscImportRun,
    ):
        for row in db.exec(select(model).where(model.project_id == project_id)).all():
            db.delete(row)
    db.delete(project)
    db.commit()
    return {"ok": True}
