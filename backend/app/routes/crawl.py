"""Website crawl endpoints: crawl (job), list pages, get page."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..db import get_session
from ..models import Project, WebsitePage
from ..schemas import JobOut, PageOut
from ..services.crawler_service import CrawlerService
from ..services.job_service import JobService

router = APIRouter(tags=["crawl"])


@router.post("/api/projects/{project_id}/crawl", response_model=JobOut)
def crawl(project_id: int, max_pages: int | None = None, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    jobs = JobService(db)
    job = jobs.create("website_crawl", project_id)

    def work(ctx):
        n = CrawlerService(ctx.db).crawl(
            project_id, max_pages=max_pages, progress=lambda d, t: ctx.progress(d, t)
        )
        return {"pages_crawled": n, "message": f"Crawled {n} pages"}

    jobs.run_async(job.id, work)
    return JobOut.from_row(job)


@router.get("/api/projects/{project_id}/pages", response_model=list[PageOut])
def list_pages(project_id: int, db: Session = Depends(get_session)):
    rows = db.exec(
        select(WebsitePage)
        .where(WebsitePage.project_id == project_id)
        .order_by(WebsitePage.last_crawled_at.desc())
    ).all()
    return [PageOut.from_row(p, include_text=False) for p in rows]


@router.get("/api/projects/{project_id}/pages/{page_id}", response_model=PageOut)
def get_page(project_id: int, page_id: int, db: Session = Depends(get_session)):
    p = db.get(WebsitePage, page_id)
    if not p or p.project_id != project_id:
        raise HTTPException(404, "Page not found")
    return PageOut.from_row(p, include_text=True)
