"""DashboardService: aggregate counts for the global and per-project dashboards."""
from __future__ import annotations

from sqlmodel import Session, func, select

from ..models import (
    Article,
    GscImportRun,
    Opportunity,
    Project,
    SearchQuery,
    TopicCluster,
)


class DashboardService:
    """Computes summary statistics shown on dashboards."""

    def __init__(self, db: Session):
        self.db = db

    def _count(self, model, *where) -> int:
        stmt = select(func.count()).select_from(model)
        for w in where:
            stmt = stmt.where(w)
        return self.db.exec(stmt).one()

    def global_summary(self) -> dict:
        """Counts across all projects for the home dashboard."""
        recent_runs = self.db.exec(
            select(GscImportRun).order_by(GscImportRun.created_at.desc()).limit(5)
        ).all()
        return {
            "total_projects": self._count(Project),
            "new_opportunities": self._count(Opportunity, Opportunity.status == "new"),
            "drafts_waiting": self._count(Article, Article.status == "needs_review"),
            "articles_exported": self._count(Article, Article.status.in_(["exported", "published"])),
            "total_queries": self._count(SearchQuery),
            "total_clusters": self._count(TopicCluster),
            "recent_runs": [
                {
                    "id": r.id, "project_id": r.project_id, "source": r.source,
                    "rows_imported": r.rows_imported, "status": r.status,
                    "created_at": r.created_at.isoformat(),
                }
                for r in recent_runs
            ],
        }

    def project_summary(self, project_id: int) -> dict:
        """Counts + status for a single project dashboard."""
        last_import = self.db.exec(
            select(GscImportRun)
            .where(GscImportRun.project_id == project_id)
            .order_by(GscImportRun.created_at.desc())
            .limit(1)
        ).first()
        top_opps = self.db.exec(
            select(Opportunity)
            .where(Opportunity.project_id == project_id, Opportunity.status == "new")
            .order_by(Opportunity.priority_score.desc())
            .limit(5)
        ).all()
        return {
            "project_id": project_id,
            "total_queries": self._count(SearchQuery, SearchQuery.project_id == project_id),
            "classified_queries": self._count(
                SearchQuery, SearchQuery.project_id == project_id, SearchQuery.status != "new"
            ),
            "opportunities": self._count(Opportunity, Opportunity.project_id == project_id),
            "new_opportunities": self._count(
                Opportunity, Opportunity.project_id == project_id, Opportunity.status == "new"
            ),
            "clusters": self._count(TopicCluster, TopicCluster.project_id == project_id),
            "articles": self._count(Article, Article.project_id == project_id),
            "drafts_waiting": self._count(
                Article, Article.project_id == project_id, Article.status == "needs_review"
            ),
            "last_import": (
                {
                    "rows_imported": last_import.rows_imported,
                    "source": last_import.source,
                    "created_at": last_import.created_at.isoformat(),
                }
                if last_import
                else None
            ),
            "top_opportunities": [
                {
                    "id": o.id, "title": o.title, "priority_score": o.priority_score,
                    "recommended_action": o.recommended_action,
                }
                for o in top_opps
            ],
        }
