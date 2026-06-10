"""SchedulerService: manage automated pipeline runs via APScheduler.

Maps each enabled ``SchedulerJob`` row to an APScheduler job. Triggers run the shared
pipeline (import → crawl → classify → detect → cluster → briefs → track). Draft
generation only runs when the job explicitly enables it (spec section 16).
"""
from __future__ import annotations

from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlmodel import Session, select

from ..db import engine
from ..models import SchedulerJob
from ..utils.common import loads, now
from . import pipeline

# Map friendly schedule names to cron expressions.
_SCHEDULE_CRON = {
    "daily": "0 3 * * *",
    "weekly": "0 3 * * 1",
    "monthly": "0 3 1 * *",
}


class SchedulerService:
    """Singleton-style wrapper around a background APScheduler instance."""

    _scheduler: BackgroundScheduler | None = None

    @classmethod
    def start(cls) -> None:
        """Start the scheduler and (re)load enabled jobs from the database."""
        if cls._scheduler is None:
            cls._scheduler = BackgroundScheduler(timezone="UTC")
            cls._scheduler.start()
        cls.reload_all()

    @classmethod
    def shutdown(cls) -> None:
        if cls._scheduler:
            cls._scheduler.shutdown(wait=False)
            cls._scheduler = None

    @classmethod
    def reload_all(cls) -> None:
        if cls._scheduler is None:
            return
        cls._scheduler.remove_all_jobs()
        with Session(engine) as db:
            jobs = db.exec(select(SchedulerJob).where(SchedulerJob.enabled == 1)).all()
            for job in jobs:
                cls._schedule(job)

    @classmethod
    def _schedule(cls, job: SchedulerJob) -> None:
        if cls._scheduler is None or job.schedule == "disabled":
            return
        cron = job.cron if job.schedule == "custom" else _SCHEDULE_CRON.get(job.schedule)
        if not cron:
            return
        try:
            trigger = CronTrigger.from_crontab(cron, timezone="UTC")
        except Exception:
            return
        cls._scheduler.add_job(
            cls._run_job, trigger=trigger, args=[job.id], id=f"sched_{job.id}", replace_existing=True
        )

    @classmethod
    def _run_job(cls, scheduler_job_id: int) -> None:
        """APScheduler callback: run the pipeline for a scheduler job."""
        with Session(engine) as db:
            job = db.get(SchedulerJob, scheduler_job_id)
            if not job or not job.enabled:
                return
            tasks = loads(job.tasks_json, []) or pipeline.DEFAULT_TASKS
            pipeline.run_full(
                db, job.project_id, tasks=tasks, generate_drafts=bool(job.generate_drafts)
            )
            job.last_run_at = now()
            db.add(job)
            db.commit()

    # ------------------------------------------------------------------ CRUD use
    @classmethod
    def refresh_job(cls, job: SchedulerJob) -> None:
        """Reschedule a single job after a create/update."""
        if cls._scheduler is None:
            return
        try:
            cls._scheduler.remove_job(f"sched_{job.id}")
        except Exception:
            pass
        if job.enabled:
            cls._schedule(job)
