"""PerformanceService: post-publication ranking/traffic tracking (spec Phase 8).

Creates performance snapshots for an article's target URL/keyword from the latest
Search Console data, enabling before/after comparison. Works offline using the same
sample data source as imports.
"""
from __future__ import annotations

from sqlmodel import Session, select

from ..models import Article, ContentBrief, PerformanceSnapshot, Project, SearchQuery
from ..utils import seo


class PerformanceService:
    """Tracks article URL performance over time."""

    def __init__(self, db: Session):
        self.db = db

    def snapshot_project(self, project_id: int) -> int:
        """Create snapshots for all approved/exported/published articles.

        Returns:
            Number of snapshots created.
        """
        articles = self.db.exec(
            select(Article).where(
                Article.project_id == project_id,
                Article.status.in_(["approved", "exported", "published"]),
            )
        ).all()
        created = 0
        for a in articles:
            created += self.snapshot_article(a.id)
        return created

    def snapshot_article(self, article_id: int) -> int:
        """Capture a single performance snapshot for one article."""
        article = self.db.get(Article, article_id)
        if not article:
            return 0
        brief = self.db.get(ContentBrief, article.brief_id)
        keyword = (brief.primary_keyword if brief else None) or article.title

        # Find the best-matching imported query as the performance proxy.
        queries = self.db.exec(
            select(SearchQuery).where(SearchQuery.project_id == article.project_id)
        ).all()
        best, best_q = 0.0, None
        for q in queries:
            sim = seo.jaccard(keyword, q.query)
            if sim > best:
                best, best_q = sim, q
        if not best_q:
            return 0

        snap = PerformanceSnapshot(
            project_id=article.project_id,
            article_id=article.id,
            url=best_q.page_url or article.slug or "",
            query=best_q.query,
            clicks=best_q.clicks,
            impressions=best_q.impressions,
            ctr=best_q.ctr,
            position=best_q.position,
            date_from=best_q.date_from,
            date_to=best_q.date_to,
        )
        self.db.add(snap)
        self.db.commit()
        return 1

    def list_for_article(self, article_id: int) -> list[PerformanceSnapshot]:
        return self.db.exec(
            select(PerformanceSnapshot)
            .where(PerformanceSnapshot.article_id == article_id)
            .order_by(PerformanceSnapshot.created_at)
        ).all()

    def list_for_project(self, project_id: int) -> list[PerformanceSnapshot]:
        return self.db.exec(
            select(PerformanceSnapshot)
            .where(PerformanceSnapshot.project_id == project_id)
            .order_by(PerformanceSnapshot.created_at)
        ).all()
