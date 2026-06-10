"""ArticleService: generate, render, and review articles from briefs.

Generates Markdown via the AI layer, renders HTML (python-markdown), resolves internal
link placeholders against the brief's links, and runs an AI quality/SEO review. New
articles default to ``needs_review`` per spec Rule 4 (Human Review First).
"""
from __future__ import annotations

import json

import markdown as md
from sqlmodel import Session, select

from ..ai import tasks
from ..models import Article, ContentBrief, Project
from ..utils import seo
from ..utils.common import loads, now


class ArticleService:
    """Creates and reviews article drafts."""

    def __init__(self, db: Session):
        self.db = db

    def generate(self, brief_id: int) -> Article:
        """Generate a new article draft from a brief, then run an AI review."""
        brief = self.db.get(ContentBrief, brief_id)
        if not brief:
            raise ValueError("Brief not found")
        project = self.db.get(Project, brief.project_id)
        brief_dict = self._brief_dict(brief)

        gen = tasks.write_article(self.db, project, brief_dict)
        markdown_content = gen.get("markdown") or ""
        markdown_content = self._inject_internal_links(markdown_content, brief_dict)
        html_content = self._render_html(markdown_content)

        article = Article(
            project_id=project.id,
            brief_id=brief.id,
            title=brief.title,
            slug=brief.slug or seo.slugify(brief.title),
            markdown_content=markdown_content,
            html_content=html_content,
            status="needs_review",
        )
        # Override meta from generation when provided.
        if gen.get("meta_title"):
            brief.meta_title = gen["meta_title"]
        if gen.get("meta_description"):
            brief.meta_description = gen["meta_description"]
        self.db.add(brief)
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)

        self.review(article.id)
        self.db.refresh(article)
        return article

    def regenerate(self, article_id: int) -> Article:
        """Regenerate the full article body from its brief."""
        article = self.db.get(Article, article_id)
        if not article:
            raise ValueError("Article not found")
        brief = self.db.get(ContentBrief, article.brief_id)
        project = self.db.get(Project, article.project_id)
        gen = tasks.write_article(self.db, project, self._brief_dict(brief))
        markdown_content = self._inject_internal_links(gen.get("markdown") or "", self._brief_dict(brief))
        article.markdown_content = markdown_content
        article.html_content = self._render_html(markdown_content)
        article.status = "needs_review"
        article.updated_at = now()
        self.db.add(article)
        self.db.commit()
        self.review(article.id)
        self.db.refresh(article)
        return article

    def review(self, article_id: int) -> Article:
        """Run an AI quality/SEO review and store scores + notes."""
        article = self.db.get(Article, article_id)
        if not article:
            raise ValueError("Article not found")
        brief = self.db.get(ContentBrief, article.brief_id)
        project = self.db.get(Project, article.project_id)
        result = tasks.review_article(self.db, project, self._brief_dict(brief), article.markdown_content)
        article.quality_score = float(result.get("quality_score") or 0)
        article.seo_score = float(result.get("seo_score") or 0)
        article.review_json = json.dumps(result)
        article.updated_at = now()
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def update(self, article_id: int, patch: dict) -> Article:
        article = self.db.get(Article, article_id)
        if not article:
            raise ValueError("Article not found")
        for key, value in patch.items():
            if value is None:
                continue
            if hasattr(article, key):
                setattr(article, key, value)
        if patch.get("markdown_content") is not None:
            article.html_content = self._render_html(article.markdown_content)
        article.updated_at = now()
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def set_status(self, article_id: int, status: str) -> Article:
        return self.update(article_id, {"status": status})

    # ------------------------------------------------------------------ helpers
    def _brief_dict(self, brief: ContentBrief) -> dict:
        return {
            "title": brief.title,
            "slug": brief.slug,
            "primary_keyword": brief.primary_keyword,
            "secondary_keywords": loads(brief.secondary_keywords, []) or [],
            "search_intent": brief.search_intent,
            "target_audience": brief.target_audience,
            "outline": loads(brief.outline_json, []) or [],
            "internal_links": loads(brief.internal_links_json, []) or [],
            "recommended_cta": brief.recommended_cta,
            "meta_title": brief.meta_title,
            "meta_description": brief.meta_description,
            "faq": loads(brief.faq_json, []) or [],
            "schema_type": brief.schema_type,
        }

    @staticmethod
    def _render_html(markdown_content: str) -> str:
        return md.markdown(markdown_content or "", extensions=["extra", "sane_lists", "toc"])

    @staticmethod
    def _inject_internal_links(markdown_content: str, brief: dict) -> str:
        """Replace ``<!-- internal-link -->`` placeholders with brief links."""
        links = brief.get("internal_links") or []
        if "<!-- internal-link -->" not in markdown_content:
            return markdown_content
        if not links:
            return markdown_content.replace("<!-- internal-link -->", "")
        rendered = "**Related:** " + " · ".join(
            f"[{l.get('anchor') or l.get('url')}]({l.get('url')})" for l in links if l.get("url")
        )
        return markdown_content.replace("<!-- internal-link -->", rendered)
