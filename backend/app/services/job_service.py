"""JobService: track long-running operations as Job rows with progress.

Runs work synchronously in a background thread, updating the ``jobs`` table so the
frontend can poll progress/status (spec section 20). A fresh DB session is used inside
the worker thread to avoid cross-thread session sharing.
"""
from __future__ import annotations

import json
import threading
from typing import Callable

from sqlmodel import Session, select

from ..db import engine
from ..models import Job
from ..utils.common import now


class JobService:
    """Creates and runs tracked background jobs."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, job_type: str, project_id: int | None = None) -> Job:
        job = Job(job_type=job_type, project_id=project_id, status="queued", progress=0)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def run_async(self, job_id: int, work: Callable[["JobContext"], dict]) -> None:
        """Run ``work`` in a daemon thread with its own DB session."""
        thread = threading.Thread(target=self._run, args=(job_id, work), daemon=True)
        thread.start()

    def run_sync(self, job_id: int, work: Callable[["JobContext"], dict]) -> Job:
        """Run ``work`` immediately (used by the scheduler and tests)."""
        self._run(job_id, work)
        return self.db.get(Job, job_id)

    def _run(self, job_id: int, work: Callable[["JobContext"], dict]) -> None:
        with Session(engine) as db:
            job = db.get(Job, job_id)
            if not job:
                return
            job.status = "running"
            job.started_at = now()
            db.add(job)
            db.commit()
            ctx = JobContext(db, job_id)
            try:
                result = work(ctx) or {}
                job = db.get(Job, job_id)
                job.status = "completed"
                job.progress = 100
                job.result_json = json.dumps(result)
                job.message = result.get("message", "Completed") if isinstance(result, dict) else "Completed"
            except Exception as e:  # noqa: BLE001
                job = db.get(Job, job_id)
                job.status = "failed"
                job.error = str(e)
                job.message = f"Failed: {e}"
            job.finished_at = now()
            db.add(job)
            db.commit()

    def list(self, project_id: int | None = None, limit: int = 50) -> list[Job]:
        stmt = select(Job).order_by(Job.created_at.desc()).limit(limit)
        if project_id is not None:
            stmt = select(Job).where(Job.project_id == project_id).order_by(Job.created_at.desc()).limit(limit)
        return self.db.exec(stmt).all()


class JobContext:
    """Handle passed to job workers for progress + DB access."""

    def __init__(self, db: Session, job_id: int):
        self.db = db
        self.job_id = job_id

    def progress(self, done: int, total: int, message: str = "") -> None:
        """Update job progress (0-100)."""
        job = self.db.get(Job, self.job_id)
        if not job:
            return
        job.progress = int(min(100, max(0, (done / total) * 100))) if total else 0
        if message:
            job.message = message
        self.db.add(job)
        self.db.commit()

    def set_message(self, message: str) -> None:
        job = self.db.get(Job, self.job_id)
        if job:
            job.message = message
            self.db.add(job)
            self.db.commit()
