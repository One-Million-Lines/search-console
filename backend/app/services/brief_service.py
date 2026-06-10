"""BriefService: generate and update structured content briefs.

A brief can originate from a topic cluster (preferred — enforces the one-article-per-
cluster rule) or directly from an opportunity. Existing crawled page content is used
both to inform the brief and to suggest internal links.
"""
from __future__ import annotations

import json

from sqlmodel import Session, select

from ..ai import tasks
from ..models import ContentBrief, Opportunity, Project, TopicCluster, WebsitePage
from ..utils import seo
from ..utils.common import loads, now


class BriefService:
    """Creates content briefs from clusters or opportunities."""

    def __init__(self, db: Session):
        self.db = db

    def from_cluster(self, cluster_id: int) -> ContentBrief:
        cluster = self.db.get(TopicCluster, cluster_id)
        if not cluster:
            raise ValueError("Cluster not found")
        project = self.db.get(Project, cluster.project_id)
        queries = loads(cluster.queries_json, []) or []
        primary = cluster.primary_query or (queries[0] if queries else cluster.name)
        secondary = [q for q in queries if q != primary]
        brief = self._build(
            project,
            primary_query=primary,
            secondary_queries=secondary,
            search_intent=cluster.main_intent or "",
            recommended_action=cluster.recommended_action or "create_new_article",
            title_hint=cluster.suggested_article_title or "",
            topic_cluster_id=cluster.id,
        )
        cluster.status = "briefed"
        self.db.add(cluster)
        self.db.commit()
        self.db.refresh(brief)
        return brief

    def from_opportunity(self, opportunity_id: int) -> ContentBrief:
        opp = self.db.get(Opportunity, opportunity_id)
        if not opp:
            raise ValueError("Opportunity not found")
        project = self.db.get(Project, opp.project_id)
        related = loads(opp.related_queries, []) or []
        primary = opp.primary_query or opp.title
        secondary = [q for q in related if q != primary]
        brief = self._build(
            project,
            primary_query=primary,
            secondary_queries=secondary,
            search_intent=opp.intent or "",
            recommended_action=opp.recommended_action or "create_new_article",
            title_hint=opp.title,
            opportunity_id=opp.id,
        )
        opp.status = "briefed"
        self.db.add(opp)
        self.db.commit()
        self.db.refresh(brief)
        return brief

    # ------------------------------------------------------------------ internal
    def _build(
        self,
        project: Project,
        *,
        primary_query: str,
        secondary_queries: list[str],
        search_intent: str,
        recommended_action: str,
        title_hint: str = "",
        topic_cluster_id: int | None = None,
        opportunity_id: int | None = None,
    ) -> ContentBrief:
        existing_page = self._best_matching_page(project.id, primary_query)
        data = tasks.create_brief(
            self.db,
            project,
            primary_query=primary_query,
            secondary_queries=secondary_queries,
            search_intent=search_intent,
            recommended_action=recommended_action,
            existing_page=existing_page,
            title_hint=title_hint,
        )
        internal_links = data.get("internal_links") or []
        if not internal_links:
            internal_links = self._auto_internal_links(project, primary_query)

        brief = ContentBrief(
            project_id=project.id,
            opportunity_id=opportunity_id,
            topic_cluster_id=topic_cluster_id,
            title=data.get("title") or primary_query,
            slug=data.get("slug") or seo.slugify(data.get("title") or primary_query),
            primary_keyword=data.get("primary_keyword") or primary_query,
            secondary_keywords=json.dumps(data.get("secondary_keywords") or secondary_queries),
            search_intent=data.get("search_intent") or search_intent,
            target_audience=data.get("target_audience") or "",
            outline_json=json.dumps(data.get("outline") or []),
            internal_links_json=json.dumps(internal_links),
            recommended_cta=data.get("recommended_cta") or "",
            meta_title=data.get("meta_title") or "",
            meta_description=data.get("meta_description") or "",
            faq_json=json.dumps(data.get("faq") or []),
            schema_type=data.get("schema_type") or "Article",
            status="draft",
        )
        self.db.add(brief)
        self.db.commit()
        self.db.refresh(brief)
        return brief

    def _best_matching_page(self, project_id: int, query: str) -> str:
        pages = self.db.exec(
            select(WebsitePage).where(WebsitePage.project_id == project_id)
        ).all()
        best, best_text = 0.0, ""
        for p in pages:
            text = f"{p.title} {p.h1} {p.content_text[:1500]}"
            sim = seo.jaccard(query, text)
            if sim > best:
                best, best_text = sim, f"{p.title}\n{p.meta_description}\n{p.content_text[:2000]}"
        return best_text

    def _auto_internal_links(self, project: Project, query: str) -> list[dict]:
        pages = self.db.exec(
            select(WebsitePage).where(WebsitePage.project_id == project.id)
        ).all()
        page_dicts = [{"url": p.url, "title": p.title} for p in pages]
        if not page_dicts:
            return []
        result = tasks.suggest_internal_links(self.db, project, query, page_dicts)
        return result.get("internal_links") or []

    def update(self, brief_id: int, patch: dict) -> ContentBrief:
        brief = self.db.get(ContentBrief, brief_id)
        if not brief:
            raise ValueError("Brief not found")
        mapping = {
            "secondary_keywords": "secondary_keywords",
            "outline": "outline_json",
            "internal_links": "internal_links_json",
            "faq": "faq_json",
        }
        for key, value in patch.items():
            if value is None:
                continue
            if key in mapping:
                setattr(brief, mapping[key], json.dumps(value))
            elif hasattr(brief, key):
                setattr(brief, key, value)
        brief.updated_at = now()
        self.db.add(brief)
        self.db.commit()
        self.db.refresh(brief)
        return brief
