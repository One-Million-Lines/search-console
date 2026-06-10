"""Opportunity endpoints: detect (job), list, get, update, skip."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..db import get_session
from ..models import Opportunity, Project
from ..schemas import JobOut, OpportunityOut, OpportunityPatch
from ..services.job_service import JobService
from ..services.opportunity_service import OpportunityService
from ..utils.common import now

router = APIRouter(tags=["opportunities"])


@router.post("/api/projects/{project_id}/opportunities/detect", response_model=JobOut)
def detect(project_id: int, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    jobs = JobService(db)
    job = jobs.create("opportunity_detection", project_id)

    def work(ctx):
        n = OpportunityService(ctx.db).detect(project_id, progress=lambda d, t: ctx.progress(d, t))
        return {"opportunities": n, "message": f"Detected {n} opportunities"}

    jobs.run_async(job.id, work)
    return JobOut.from_row(job)


@router.get("/api/projects/{project_id}/opportunities", response_model=list[OpportunityOut])
def list_opportunities(
    project_id: int, status: str | None = None, db: Session = Depends(get_session)
):
    stmt = select(Opportunity).where(Opportunity.project_id == project_id)
    if status:
        stmt = stmt.where(Opportunity.status == status)
    stmt = stmt.order_by(Opportunity.priority_score.desc())
    rows = db.exec(stmt).all()
    return [OpportunityOut.from_row(o) for o in rows]


@router.get("/api/opportunities/{opportunity_id}", response_model=OpportunityOut)
def get_opportunity(opportunity_id: int, db: Session = Depends(get_session)):
    o = db.get(Opportunity, opportunity_id)
    if not o:
        raise HTTPException(404, "Opportunity not found")
    return OpportunityOut.from_row(o)


@router.put("/api/opportunities/{opportunity_id}", response_model=OpportunityOut)
def update_opportunity(opportunity_id: int, patch: OpportunityPatch, db: Session = Depends(get_session)):
    o = db.get(Opportunity, opportunity_id)
    if not o:
        raise HTTPException(404, "Opportunity not found")
    for k, v in patch.model_dump(exclude_unset=True).items():
        setattr(o, k, v)
    o.updated_at = now()
    db.add(o)
    db.commit()
    db.refresh(o)
    return OpportunityOut.from_row(o)


@router.post("/api/opportunities/{opportunity_id}/skip", response_model=OpportunityOut)
def skip_opportunity(opportunity_id: int, db: Session = Depends(get_session)):
    o = db.get(Opportunity, opportunity_id)
    if not o:
        raise HTTPException(404, "Opportunity not found")
    o.status = "skipped"
    o.updated_at = now()
    db.add(o)
    db.commit()
    db.refresh(o)
    return OpportunityOut.from_row(o)
