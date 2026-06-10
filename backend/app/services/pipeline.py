"""Pipeline orchestration shared by manual "run" actions and the scheduler.

Composes the individual services into the end-to-end flow described in the spec.
Each step reports progress through the provided :class:`JobContext` when present.
Draft generation is gated behind ``generate_drafts`` (default off) per spec section 16.
"""
from __future__ import annotations

from sqlmodel import Session, select

from ..models import TopicCluster
from .article_service import ArticleService
from .brief_service import BriefService
from .classifier_service import QueryClassifierService
from .cluster_service import ClusterService
from .crawler_service import CrawlerService
from .gsc_service import GSCService
from .opportunity_service import OpportunityService
from .performance_service import PerformanceService

# Default automation tasks (spec: only detect + briefs by default; not drafts).
DEFAULT_TASKS = [
    "import_gsc_data",
    "crawl_website",
    "query_classification",
    "detect_opportunities",
    "topic_clustering",
    "generate_briefs",
    "track_performance",
]


def run_import(db: Session, project_id: int, ctx=None) -> dict:
    if ctx:
        ctx.set_message("Importing Search Console data…")
    run = GSCService(db).import_data(project_id, source="api")
    return {"rows_imported": run.rows_imported, "rows_skipped": run.rows_skipped}


def run_crawl(db: Session, project_id: int, ctx=None) -> dict:
    if ctx:
        ctx.set_message("Crawling website…")
    pages = CrawlerService(db).crawl(
        project_id, progress=(lambda d, t: ctx.progress(d, t)) if ctx else None
    )
    return {"pages_crawled": pages}


def run_classify(db: Session, project_id: int, ctx=None) -> dict:
    if ctx:
        ctx.set_message("Classifying queries…")
    n = QueryClassifierService(db).classify_project(
        project_id, only_new=True, progress=(lambda d, t: ctx.progress(d, t)) if ctx else None
    )
    return {"classified": n}


def run_detect(db: Session, project_id: int, ctx=None) -> dict:
    if ctx:
        ctx.set_message("Detecting opportunities…")
    n = OpportunityService(db).detect(
        project_id, progress=(lambda d, t: ctx.progress(d, t)) if ctx else None
    )
    return {"opportunities": n}


def run_cluster(db: Session, project_id: int, ctx=None) -> dict:
    if ctx:
        ctx.set_message("Clustering queries into topics…")
    n = ClusterService(db).generate(
        project_id, progress=(lambda d, t: ctx.progress(d, t)) if ctx else None
    )
    return {"clusters": n}


def run_briefs(db: Session, project_id: int, ctx=None, max_briefs: int = 10) -> dict:
    if ctx:
        ctx.set_message("Generating content briefs…")
    clusters = db.exec(
        select(TopicCluster)
        .where(TopicCluster.project_id == project_id, TopicCluster.status == "new")
        .limit(max_briefs)
    ).all()
    svc = BriefService(db)
    created = 0
    for i, c in enumerate(clusters):
        if c.recommended_action == "skip":
            continue
        svc.from_cluster(c.id)
        created += 1
        if ctx:
            ctx.progress(i + 1, len(clusters) or 1)
    return {"briefs": created}


def run_drafts(db: Session, project_id: int, ctx=None, max_drafts: int = 5) -> dict:
    if ctx:
        ctx.set_message("Generating article drafts…")
    from ..models import ContentBrief, Article

    briefs = db.exec(
        select(ContentBrief)
        .where(ContentBrief.project_id == project_id, ContentBrief.status == "draft")
        .limit(max_drafts)
    ).all()
    svc = ArticleService(db)
    created = 0
    for i, b in enumerate(briefs):
        existing = db.exec(select(Article).where(Article.brief_id == b.id)).first()
        if existing:
            continue
        svc.generate(b.id)
        created += 1
        if ctx:
            ctx.progress(i + 1, len(briefs) or 1)
    return {"drafts": created}


def run_tracking(db: Session, project_id: int, ctx=None) -> dict:
    if ctx:
        ctx.set_message("Tracking performance…")
    n = PerformanceService(db).snapshot_project(project_id)
    return {"snapshots": n}


_STEP_FUNCS = {
    "import_gsc_data": run_import,
    "crawl_website": run_crawl,
    "query_classification": run_classify,
    "detect_opportunities": run_detect,
    "topic_clustering": run_cluster,
    "generate_briefs": run_briefs,
    "track_performance": run_tracking,
}


def run_full(db: Session, project_id: int, tasks: list[str] | None = None, generate_drafts: bool = False, ctx=None) -> dict:
    """Run the full analysis pipeline for a project.

    Args:
        tasks: ordered list of step names; defaults to :data:`DEFAULT_TASKS`.
        generate_drafts: when True, also generate article drafts after briefs.

    Returns:
        Aggregated result dict keyed by step.
    """
    tasks = tasks or DEFAULT_TASKS
    results: dict = {}
    for step in tasks:
        func = _STEP_FUNCS.get(step)
        if func:
            results[step] = func(db, project_id, ctx)
    if generate_drafts:
        results["generate_drafts"] = run_drafts(db, project_id, ctx)
    results["message"] = "Pipeline completed"
    return results
