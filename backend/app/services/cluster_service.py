"""ClusterService: group similar queries into topic clusters (spec section 9).

Hybrid, embedding-free default: normalize queries, remove stop words, then greedily
group by token-set (Jaccard) similarity *and* matching search intent. Each candidate
group is validated/named by the LLM (or the deterministic fallback). Enforces the
core product rule: one article per cluster, not one per query.
"""
from __future__ import annotations

import json

from sqlmodel import Session, select

from ..ai import tasks
from ..models import Project, SearchQuery, TopicCluster
from ..utils import seo

SIMILARITY_THRESHOLD = 0.34  # token-set proxy for "same root intent / same answer"


class ClusterService:
    """Groups queries into non-duplicative content topics."""

    def __init__(self, db: Session):
        self.db = db

    def generate(self, project_id: int, progress=None) -> int:
        """Build topic clusters from non-branded, non-skipped queries.

        Returns:
            Number of clusters created (existing 'new' clusters are replaced).
        """
        project = self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")

        # Replace previously generated, un-briefed clusters.
        for c in self.db.exec(
            select(TopicCluster).where(
                TopicCluster.project_id == project_id, TopicCluster.status == "new"
            )
        ).all():
            self.db.delete(c)
        self.db.commit()

        queries = [
            q for q in self.db.exec(
                select(SearchQuery).where(SearchQuery.project_id == project_id)
            ).all()
            if not q.is_branded and (q.intent not in ("support", "navigational"))
        ]
        # Cluster larger-volume queries first so primary queries are meaningful.
        queries.sort(key=lambda q: q.impressions, reverse=True)

        groups = self._greedy_groups(queries)
        created = 0
        total = len(groups)
        for i, group in enumerate(groups):
            texts = [q.query for q in group]
            intent = self._dominant_intent(group)
            validated = tasks.validate_cluster(self.db, project, texts, intent)
            primary = validated.get("primary_query") or texts[0]
            cluster = TopicCluster(
                project_id=project_id,
                name=validated.get("cluster_name") or primary,
                main_intent=validated.get("search_intent") or intent,
                primary_query=primary,
                queries_json=json.dumps(texts),
                suggested_article_title=validated.get("recommended_article_title") or primary,
                recommended_action=validated.get("recommended_action") or "create_new_article",
                reason_for_grouping=validated.get("reason_for_grouping") or "",
                status="new",
            )
            self.db.add(cluster)
            # Mark queries as clustered.
            for q in group:
                q.status = "clustered"
                self.db.add(q)
            created += 1
            if progress and total:
                progress(i + 1, total)
        self.db.commit()
        return created

    def _greedy_groups(self, queries: list[SearchQuery]) -> list[list[SearchQuery]]:
        """Greedy single-pass clustering by similarity + same intent."""
        groups: list[list[SearchQuery]] = []
        used: set[int] = set()
        for q in queries:
            if q.id in used:
                continue
            group = [q]
            used.add(q.id)
            for other in queries:
                if other.id in used:
                    continue
                if other.intent != q.intent:
                    continue
                if seo.jaccard(q.query, other.query) >= SIMILARITY_THRESHOLD:
                    group.append(other)
                    used.add(other.id)
            groups.append(group)
        return groups

    @staticmethod
    def _dominant_intent(group: list[SearchQuery]) -> str:
        counts: dict[str, int] = {}
        for q in group:
            counts[q.intent or "informational"] = counts.get(q.intent or "informational", 0) + 1
        return max(counts, key=counts.get) if counts else "informational"
