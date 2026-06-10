"""Background job status endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models import Job
from ..schemas import JobOut
from ..services.job_service import JobService

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(project_id: int | None = None, limit: int = 50, db: Session = Depends(get_session)):
    rows = JobService(db).list(project_id=project_id, limit=limit)
    return [JobOut.from_row(j) for j in rows]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_session)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    return JobOut.from_row(j)
