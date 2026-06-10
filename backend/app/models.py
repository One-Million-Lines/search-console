"""SQLModel table definitions for OrganicLoop.

Each class maps to a SQLite table described in the product specification (section 19).
JSON-shaped fields (lists / nested objects) are stored as TEXT columns containing a
serialized JSON string; the ``schemas`` layer is responsible for (de)serialization so
the database layer stays simple and portable.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.utcnow()


class Project(SQLModel, table=True):
    """A website/client. Root entity that owns all other records."""

    __tablename__ = "projects"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    site_url: str
    gsc_property_url: Optional[str] = None
    language: str = "en"
    country: Optional[str] = None
    brand_terms: str = ""            # comma-separated
    excluded_terms: str = ""         # comma-separated
    target_products_services: str = ""
    tone_of_voice: str = ""
    cms_type: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class GscCredential(SQLModel, table=True):
    """Stored Google Search Console connection info for a project."""

    __tablename__ = "gsc_credentials"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    auth_type: str = "sample"        # sample | oauth | service_account | csv
    credentials_json: Optional[str] = None
    property_url: Optional[str] = None
    status: str = "disconnected"     # disconnected | connected
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class GscImportRun(SQLModel, table=True):
    """A single import of Search Console analytics rows."""

    __tablename__ = "gsc_import_runs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    source: str = "sample"           # sample | csv | api
    date_from: str = ""
    date_to: str = ""
    rows_imported: int = 0
    rows_skipped: int = 0
    status: str = "completed"
    message: str = ""
    created_at: datetime = Field(default_factory=_now)


class SearchQuery(SQLModel, table=True):
    """A query/page performance row pulled from Search Console."""

    __tablename__ = "search_queries"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    query: str
    page_url: Optional[str] = None
    clicks: int = 0
    impressions: int = 0
    ctr: float = 0.0
    position: float = 0.0
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    is_branded: int = 0
    is_question: int = 0
    is_long_tail: int = 0
    intent: Optional[str] = None
    topic: Optional[str] = None
    business_relevance_score: float = 0.0
    status: str = "new"              # new | classified | clustered
    created_at: datetime = Field(default_factory=_now)


class WebsitePage(SQLModel, table=True):
    """Extracted content of a crawled page on the client website."""

    __tablename__ = "website_pages"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    url: str
    title: str = ""
    meta_description: str = ""
    h1: str = ""
    headings_json: str = "[]"
    content_text: str = ""
    content_hash: str = ""
    word_count: int = 0
    last_crawled_at: datetime = Field(default_factory=_now)


class Opportunity(SQLModel, table=True):
    """An SEO opportunity detected from one or more search queries."""

    __tablename__ = "opportunities"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    title: str
    primary_query: Optional[str] = None
    related_queries: str = "[]"
    target_page_url: Optional[str] = None
    recommended_action: Optional[str] = None
    opportunity_type: Optional[str] = None
    intent: Optional[str] = None
    priority_score: float = 0.0
    difficulty_score: float = 0.0
    business_relevance_score: float = 0.0
    content_gap_score: float = 0.0
    reason: str = ""                 # human-readable transparency string
    status: str = "new"             # new | approved | skipped | briefed
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class TopicCluster(SQLModel, table=True):
    """A group of similar queries/opportunities that map to one article."""

    __tablename__ = "topic_clusters"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    name: str
    main_intent: Optional[str] = None
    primary_query: Optional[str] = None
    queries_json: str = "[]"
    suggested_article_title: Optional[str] = None
    recommended_action: Optional[str] = None
    reason_for_grouping: str = ""
    status: str = "new"             # new | briefed
    created_at: datetime = Field(default_factory=_now)


class ContentBrief(SQLModel, table=True):
    """A structured plan for an article."""

    __tablename__ = "content_briefs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    opportunity_id: Optional[int] = None
    topic_cluster_id: Optional[int] = None
    title: str
    slug: Optional[str] = None
    primary_keyword: Optional[str] = None
    secondary_keywords: str = "[]"
    search_intent: Optional[str] = None
    target_audience: Optional[str] = None
    outline_json: str = "[]"
    internal_links_json: str = "[]"
    recommended_cta: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    faq_json: str = "[]"
    schema_type: Optional[str] = None
    status: str = "draft"           # draft | approved
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class Article(SQLModel, table=True):
    """Generated article content."""

    __tablename__ = "articles"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    brief_id: int = Field(foreign_key="content_briefs.id")
    title: str
    slug: Optional[str] = None
    markdown_content: str = ""
    html_content: str = ""
    status: str = "draft"           # draft | needs_review | approved | exported | published | rejected
    quality_score: float = 0.0
    seo_score: float = 0.0
    review_json: str = "{}"
    human_review_notes: str = ""
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class ImageAsset(SQLModel, table=True):
    """Image generated or suggested for an article."""

    __tablename__ = "image_assets"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    article_id: int = Field(index=True, foreign_key="articles.id")
    kind: str = "hero"              # hero | social | diagram
    prompt: str = ""
    image_path: Optional[str] = None
    alt_text: str = ""
    recommended_style: str = ""
    status: str = "prompt_only"     # prompt_only | generated | uploaded | skipped
    created_at: datetime = Field(default_factory=_now)


class PerformanceSnapshot(SQLModel, table=True):
    """Post-publication performance tracking for an article URL."""

    __tablename__ = "performance_snapshots"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    article_id: Optional[int] = Field(default=None, index=True)
    url: str = ""
    query: str = ""
    clicks: int = 0
    impressions: int = 0
    ctr: float = 0.0
    position: float = 0.0
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)


class SchedulerJob(SQLModel, table=True):
    """A recurring automation schedule for a project."""

    __tablename__ = "scheduler_jobs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    name: str = ""
    schedule: str = "disabled"      # disabled | daily | weekly | monthly | custom
    cron: Optional[str] = None
    tasks_json: str = "[]"          # list of task names to run
    generate_drafts: int = 0        # off by default per spec
    enabled: int = 0
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class Job(SQLModel, table=True):
    """A tracked long-running background task with progress + status."""

    __tablename__ = "jobs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: Optional[int] = Field(default=None, index=True)
    job_type: str = ""
    status: str = "queued"          # queued | running | completed | failed | cancelled
    progress: int = 0               # 0-100
    message: str = ""
    result_json: str = "{}"
    error: str = ""
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=_now)


class AILog(SQLModel, table=True):
    """A record of an AI/LLM call for transparency and debugging."""

    __tablename__ = "ai_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: Optional[int] = Field(default=None, index=True)
    task_type: str = ""
    model: str = ""
    mode: str = "heuristic"         # heuristic | llm
    input_json: str = "{}"
    output_json: str = "{}"
    tokens_input: int = 0
    tokens_output: int = 0
    cost_estimate: float = 0.0
    created_at: datetime = Field(default_factory=_now)


class ExportLog(SQLModel, table=True):
    """A record of an article export."""

    __tablename__ = "export_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True, foreign_key="projects.id")
    article_id: int = Field(index=True)
    export_format: str = "zip"
    path: str = ""
    created_at: datetime = Field(default_factory=_now)
