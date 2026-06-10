"""Search query endpoints: list with filters + run classification as a job."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from ..db import get_session
from ..models import Project, SearchQuery
from ..schemas import JobOut, SearchQueryOut
from ..services.classifier_service import QueryClassifierService
from ..services.job_service import JobService

router = APIRouter(prefix="/api/projects/{project_id}/queries", tags=["queries"])


@router.get("", response_model=list[SearchQueryOut])
def list_queries(
    project_id: int,
    intent: str | None = Query(None),
    branded: bool | None = Query(None),
    question: bool | None = Query(None),
    long_tail: bool | None = Query(None),
    min_position: float | None = Query(None),
    max_position: float | None = Query(None),
    min_impressions: int | None = Query(None),
    max_ctr: float | None = Query(None),
    search: str | None = Query(None),
    limit: int = Query(500, le=2000),
    db: Session = Depends(get_session),
):
    stmt = select(SearchQuery).where(SearchQuery.project_id == project_id)
    if intent:
        stmt = stmt.where(SearchQuery.intent == intent)
    if branded is not None:
        stmt = stmt.where(SearchQuery.is_branded == (1 if branded else 0))
    if question is not None:
        stmt = stmt.where(SearchQuery.is_question == (1 if question else 0))
    if long_tail is not None:
        stmt = stmt.where(SearchQuery.is_long_tail == (1 if long_tail else 0))
    if min_position is not None:
        stmt = stmt.where(SearchQuery.position >= min_position)
    if max_position is not None:
        stmt = stmt.where(SearchQuery.position <= max_position)
    if min_impressions is not None:
        stmt = stmt.where(SearchQuery.impressions >= min_impressions)
    if max_ctr is not None:
        stmt = stmt.where(SearchQuery.ctr <= max_ctr)
    if search:
        stmt = stmt.where(SearchQuery.query.contains(search))
    stmt = stmt.order_by(SearchQuery.impressions.desc()).limit(limit)
    rows = db.exec(stmt).all()
    return [SearchQueryOut.from_row(q) for q in rows]


@router.post("/classify", response_model=JobOut)
def classify(project_id: int, only_new: bool = True, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    jobs = JobService(db)
    job = jobs.create("query_classification", project_id)

    def work(ctx):
        n = QueryClassifierService(ctx.db).classify_project(
            project_id, only_new=only_new, progress=lambda d, t: ctx.progress(d, t)
        )
        return {"classified": n, "message": f"Classified {n} queries"}

    jobs.run_async(job.id, work)
    return JobOut.from_row(job)
