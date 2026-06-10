"""Scheduler job CRUD endpoints (spec section 18)."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..db import get_session
from ..models import Project, SchedulerJob
from ..schemas import SchedulerJobIn, SchedulerJobOut
from ..services.scheduler_service import SchedulerService
from ..utils.common import now

router = APIRouter(prefix="/api/scheduler/jobs", tags=["scheduler"])


@router.get("", response_model=list[SchedulerJobOut])
def list_jobs(project_id: int | None = None, db: Session = Depends(get_session)):
    stmt = select(SchedulerJob)
    if project_id is not None:
        stmt = stmt.where(SchedulerJob.project_id == project_id)
    return [SchedulerJobOut.from_row(j) for j in db.exec(stmt).all()]


@router.post("", response_model=SchedulerJobOut, status_code=201)
def create_job(body: SchedulerJobIn, db: Session = Depends(get_session)):
    if not db.get(Project, body.project_id):
        raise HTTPException(404, "Project not found")
    job = SchedulerJob(
        project_id=body.project_id,
        name=body.name,
        schedule=body.schedule,
        cron=body.cron,
        tasks_json=json.dumps(body.tasks),
        generate_drafts=1 if body.generate_drafts else 0,
        enabled=1 if body.enabled else 0,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    SchedulerService.refresh_job(job)
    return SchedulerJobOut.from_row(job)


@router.put("/{job_id}", response_model=SchedulerJobOut)
def update_job(job_id: int, body: SchedulerJobIn, db: Session = Depends(get_session)):
    job = db.get(SchedulerJob, job_id)
    if not job:
        raise HTTPException(404, "Scheduler job not found")
    job.name = body.name
    job.schedule = body.schedule
    job.cron = body.cron
    job.tasks_json = json.dumps(body.tasks)
    job.generate_drafts = 1 if body.generate_drafts else 0
    job.enabled = 1 if body.enabled else 0
    job.updated_at = now()
    db.add(job)
    db.commit()
    db.refresh(job)
    SchedulerService.refresh_job(job)
    return SchedulerJobOut.from_row(job)


@router.delete("/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_session)):
    job = db.get(SchedulerJob, job_id)
    if not job:
        raise HTTPException(404, "Scheduler job not found")
    job.enabled = 0
    SchedulerService.refresh_job(job)
    db.delete(job)
    db.commit()
    return {"ok": True}
