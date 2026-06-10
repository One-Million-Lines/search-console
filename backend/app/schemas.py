"""Pydantic request/response schemas and row->schema converters.

Keeps the API contract explicit and handles JSON (de)serialization of TEXT columns
so route handlers stay thin. Follows the sibling ``book-scanner`` ``from_row`` pattern.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel

from .models import (
    Article,
    ContentBrief,
    GscImportRun,
    ImageAsset,
    Job,
    Opportunity,
    PerformanceSnapshot,
    Project,
    SchedulerJob,
    SearchQuery,
    TopicCluster,
    WebsitePage,
    AILog,
)
from .utils.common import loads


# --------------------------------------------------------------------- Projects
class ProjectIn(BaseModel):
    name: str
    site_url: str
    gsc_property_url: Optional[str] = None
    language: str = "en"
    country: Optional[str] = None
    brand_terms: str = ""
    excluded_terms: str = ""
    target_products_services: str = ""
    tone_of_voice: str = ""
    cms_type: Optional[str] = None


class ProjectPatch(BaseModel):
    name: Optional[str] = None
    site_url: Optional[str] = None
    gsc_property_url: Optional[str] = None
    language: Optional[str] = None
    country: Optional[str] = None
    brand_terms: Optional[str] = None
    excluded_terms: Optional[str] = None
    target_products_services: Optional[str] = None
    tone_of_voice: Optional[str] = None
    cms_type: Optional[str] = None


class ProjectOut(BaseModel):
    id: int
    name: str
    site_url: str
    gsc_property_url: Optional[str]
    language: str
    country: Optional[str]
    brand_terms: str
    excluded_terms: str
    target_products_services: str
    tone_of_voice: str
    cms_type: Optional[str]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, p: Project) -> "ProjectOut":
        return cls(**p.model_dump())


# ---------------------------------------------------------------------- Queries
class SearchQueryOut(BaseModel):
    id: int
    project_id: int
    query: str
    page_url: Optional[str]
    clicks: int
    impressions: int
    ctr: float
    position: float
    date_from: Optional[str]
    date_to: Optional[str]
    is_branded: bool
    is_question: bool
    is_long_tail: bool
    intent: Optional[str]
    topic: Optional[str]
    business_relevance_score: float
    status: str
    created_at: datetime

    @classmethod
    def from_row(cls, q: SearchQuery) -> "SearchQueryOut":
        d = q.model_dump()
        d["is_branded"] = bool(q.is_branded)
        d["is_question"] = bool(q.is_question)
        d["is_long_tail"] = bool(q.is_long_tail)
        return cls(**d)


# ----------------------------------------------------------------- Import runs
class ImportRunOut(BaseModel):
    id: int
    project_id: int
    source: str
    date_from: str
    date_to: str
    rows_imported: int
    rows_skipped: int
    status: str
    message: str
    created_at: datetime

    @classmethod
    def from_row(cls, r: GscImportRun) -> "ImportRunOut":
        return cls(**r.model_dump())


# ------------------------------------------------------------------ Opportunity
class OpportunityOut(BaseModel):
    id: int
    project_id: int
    title: str
    primary_query: Optional[str]
    related_queries: list[str]
    target_page_url: Optional[str]
    recommended_action: Optional[str]
    opportunity_type: Optional[str]
    intent: Optional[str]
    priority_score: float
    difficulty_score: float
    business_relevance_score: float
    content_gap_score: float
    reason: str
    status: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, o: Opportunity) -> "OpportunityOut":
        d = o.model_dump()
        d["related_queries"] = loads(o.related_queries, []) or []
        return cls(**d)


class OpportunityPatch(BaseModel):
    title: Optional[str] = None
    recommended_action: Optional[str] = None
    status: Optional[str] = None


# --------------------------------------------------------------------- Clusters
class ClusterOut(BaseModel):
    id: int
    project_id: int
    name: str
    main_intent: Optional[str]
    primary_query: Optional[str]
    queries: list[str]
    suggested_article_title: Optional[str]
    recommended_action: Optional[str]
    reason_for_grouping: str
    status: str
    created_at: datetime

    @classmethod
    def from_row(cls, c: TopicCluster) -> "ClusterOut":
        d = c.model_dump()
        d["queries"] = loads(c.queries_json, []) or []
        return cls(**d)


# ----------------------------------------------------------------------- Briefs
class BriefPatch(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    primary_keyword: Optional[str] = None
    secondary_keywords: Optional[list[str]] = None
    search_intent: Optional[str] = None
    target_audience: Optional[str] = None
    outline: Optional[list[dict[str, Any]]] = None
    internal_links: Optional[list[dict[str, Any]]] = None
    recommended_cta: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    faq: Optional[list[dict[str, Any]]] = None
    schema_type: Optional[str] = None
    status: Optional[str] = None


class BriefOut(BaseModel):
    id: int
    project_id: int
    opportunity_id: Optional[int]
    topic_cluster_id: Optional[int]
    title: str
    slug: Optional[str]
    primary_keyword: Optional[str]
    secondary_keywords: list[str]
    search_intent: Optional[str]
    target_audience: Optional[str]
    outline: list[dict[str, Any]]
    internal_links: list[dict[str, Any]]
    recommended_cta: Optional[str]
    meta_title: Optional[str]
    meta_description: Optional[str]
    faq: list[dict[str, Any]]
    schema_type: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, b: ContentBrief) -> "BriefOut":
        d = b.model_dump()
        d["secondary_keywords"] = loads(b.secondary_keywords, []) or []
        d["outline"] = loads(b.outline_json, []) or []
        d["internal_links"] = loads(b.internal_links_json, []) or []
        d["faq"] = loads(b.faq_json, []) or []
        return cls(**d)


# --------------------------------------------------------------------- Articles
class ArticlePatch(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    markdown_content: Optional[str] = None
    status: Optional[str] = None
    human_review_notes: Optional[str] = None


class ArticleOut(BaseModel):
    id: int
    project_id: int
    brief_id: int
    title: str
    slug: Optional[str]
    markdown_content: str
    html_content: str
    status: str
    quality_score: float
    seo_score: float
    review: dict[str, Any]
    human_review_notes: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, a: Article) -> "ArticleOut":
        d = a.model_dump()
        d["review"] = loads(a.review_json, {}) or {}
        return cls(**d)


# ----------------------------------------------------------------------- Images
class ImageOut(BaseModel):
    id: int
    project_id: int
    article_id: int
    kind: str
    prompt: str
    image_path: Optional[str]
    image_url: Optional[str]
    alt_text: str
    recommended_style: str
    status: str
    created_at: datetime

    @classmethod
    def from_row(cls, im: ImageAsset) -> "ImageOut":
        d = im.model_dump()
        d["image_url"] = f"/api/images/file/{im.id}" if im.image_path else None
        return cls(**d)


# ------------------------------------------------------------------ Performance
class PerformanceOut(BaseModel):
    id: int
    project_id: int
    article_id: Optional[int]
    url: str
    query: str
    clicks: int
    impressions: int
    ctr: float
    position: float
    date_from: Optional[str]
    date_to: Optional[str]
    created_at: datetime

    @classmethod
    def from_row(cls, p: PerformanceSnapshot) -> "PerformanceOut":
        return cls(**p.model_dump())


# ------------------------------------------------------------------------- Jobs
class JobOut(BaseModel):
    id: int
    project_id: Optional[int]
    job_type: str
    status: str
    progress: int
    message: str
    error: str
    result: dict[str, Any]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    created_at: datetime

    @classmethod
    def from_row(cls, j: Job) -> "JobOut":
        d = j.model_dump()
        d["result"] = loads(j.result_json, {}) or {}
        return cls(**d)


# --------------------------------------------------------------------- Pages
class PageOut(BaseModel):
    id: int
    project_id: int
    url: str
    title: str
    meta_description: str
    h1: str
    headings: list[str]
    content_text: str
    word_count: int
    last_crawled_at: datetime

    @classmethod
    def from_row(cls, p: WebsitePage, include_text: bool = True) -> "PageOut":
        d = p.model_dump()
        d["headings"] = loads(p.headings_json, []) or []
        if not include_text:
            d["content_text"] = (p.content_text or "")[:300]
        return cls(**d)


# -------------------------------------------------------------------- Scheduler
class SchedulerJobIn(BaseModel):
    project_id: int
    name: str = ""
    schedule: str = "disabled"
    cron: Optional[str] = None
    tasks: list[str] = []
    generate_drafts: bool = False
    enabled: bool = False


class SchedulerJobOut(BaseModel):
    id: int
    project_id: int
    name: str
    schedule: str
    cron: Optional[str]
    tasks: list[str]
    generate_drafts: bool
    enabled: bool
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, s: SchedulerJob) -> "SchedulerJobOut":
        d = s.model_dump()
        d["tasks"] = loads(s.tasks_json, []) or []
        d["generate_drafts"] = bool(s.generate_drafts)
        d["enabled"] = bool(s.enabled)
        return cls(**d)


# ---------------------------------------------------------------------- AI logs
class AILogOut(BaseModel):
    id: int
    project_id: Optional[int]
    task_type: str
    model: str
    mode: str
    input_json: dict[str, Any] | list[Any] | None
    output_json: dict[str, Any] | list[Any] | None
    tokens_input: int
    tokens_output: int
    cost_estimate: float
    created_at: datetime

    @classmethod
    def from_row(cls, log: AILog) -> "AILogOut":
        d = log.model_dump()
        d["input_json"] = loads(log.input_json, {})
        d["output_json"] = loads(log.output_json, {})
        return cls(**d)
