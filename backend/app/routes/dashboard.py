"""Dashboard endpoints (global + per-project) and full-pipeline run."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models import Project
from ..schemas import JobOut
from ..services.dashboard_service import DashboardService
from ..services.job_service import JobService
from ..services import pipeline

router = APIRouter(tags=["dashboard"])


@router.get("/api/dashboard")
def global_dashboard(db: Session = Depends(get_session)):
    return DashboardService(db).global_summary()


@router.get("/api/projects/{project_id}/dashboard")
def project_dashboard(project_id: int, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    return DashboardService(db).project_summary(project_id)


@router.post("/api/projects/{project_id}/run", response_model=JobOut)
def run_pipeline(project_id: int, generate_drafts: bool = False, db: Session = Depends(get_session)):
    """Run the full analysis pipeline for a project as a tracked background job."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    jobs = JobService(db)
    job = jobs.create("full_pipeline", project_id)

    def work(ctx):
        return pipeline.run_full(ctx.db, project_id, generate_drafts=generate_drafts, ctx=ctx)

    jobs.run_async(job.id, work)
    return JobOut.from_row(job)
