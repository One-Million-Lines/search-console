"""QueryClassifierService: enrich imported queries with SEO classification.

Combines fast rule-based detection (always applied) with optional LLM enrichment
(via ``ai.tasks.classify_query``) for intent/topic/business-relevance. Designed to be
idempotent and safe to re-run.
"""
from __future__ import annotations

from sqlmodel import Session, select

from ..ai import tasks
from ..models import Project, SearchQuery


class QueryClassifierService:
    """Classifies search queries (branded/question/long-tail/intent/relevance)."""

    def __init__(self, db: Session):
        self.db = db

    def classify_project(self, project_id: int, only_new: bool = True, progress=None) -> int:
        """Classify all (or only new) queries for a project.

        Args:
            only_new: when True, skip queries already classified.
            progress: optional ``callable(done, total)`` for job progress reporting.

        Returns:
            The number of queries classified.
        """
        project = self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")

        stmt = select(SearchQuery).where(SearchQuery.project_id == project_id)
        if only_new:
            stmt = stmt.where(SearchQuery.status == "new")
        rows = self.db.exec(stmt).all()
        total = len(rows)
        for i, q in enumerate(rows):
            result = tasks.classify_query(
                self.db,
                project,
                {
                    "query": q.query,
                    "page_url": q.page_url,
                    "clicks": q.clicks,
                    "impressions": q.impressions,
                    "ctr": q.ctr,
                    "position": q.position,
                },
            )
            q.is_branded = 1 if result.get("is_branded") else 0
            q.is_question = 1 if result.get("is_question") else 0
            q.is_long_tail = 1 if result.get("is_long_tail") else 0
            q.intent = result.get("intent") or "unknown"
            q.topic = result.get("topic") or ""
            try:
                q.business_relevance_score = float(result.get("business_relevance_score") or 0)
            except (TypeError, ValueError):
                q.business_relevance_score = 0.0
            q.status = "classified"
            self.db.add(q)
            if progress and total:
                progress(i + 1, total)
        self.db.commit()
        return total
