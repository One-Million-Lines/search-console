"""Performance tracking endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models import Article, Project
from ..schemas import JobOut, PerformanceOut
from ..services.job_service import JobService
from ..services.performance_service import PerformanceService

router = APIRouter(tags=["performance"])


@router.post("/api/projects/{project_id}/performance/track", response_model=JobOut)
def track(project_id: int, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    jobs = JobService(db)
    job = jobs.create("performance_tracking", project_id)

    def work(ctx):
        n = PerformanceService(ctx.db).snapshot_project(project_id)
        return {"snapshots": n, "message": f"Captured {n} snapshots"}

    jobs.run_async(job.id, work)
    return JobOut.from_row(job)


@router.get("/api/projects/{project_id}/performance", response_model=list[PerformanceOut])
def list_project_performance(project_id: int, db: Session = Depends(get_session)):
    rows = PerformanceService(db).list_for_project(project_id)
    return [PerformanceOut.from_row(p) for p in rows]


@router.get("/api/articles/{article_id}/performance", response_model=list[PerformanceOut])
def list_article_performance(article_id: int, db: Session = Depends(get_session)):
    if not db.get(Article, article_id):
        raise HTTPException(404, "Article not found")
    rows = PerformanceService(db).list_for_article(article_id)
    return [PerformanceOut.from_row(p) for p in rows]
