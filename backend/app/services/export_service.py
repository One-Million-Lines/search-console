"""ExportService: package an article as Markdown / HTML / JSON / ZIP.

Each export bundles article.md, article.html, metadata.json, brief.json and any
generated image files (spec section 15). Returns the path to the produced artifact.
"""
from __future__ import annotations

import json
import os
import zipfile

from sqlmodel import Session, select

from ..config import settings
from ..models import Article, ContentBrief, ExportLog, ImageAsset, Project
from ..utils import ids, seo
from ..utils.common import loads, now


class ExportService:
    """Builds export artifacts for approved articles."""

    def __init__(self, db: Session):
        self.db = db

    def export(self, article_id: int, fmt: str = "zip") -> str:
        """Export an article in the requested format and log it.

        Args:
            fmt: ``md`` | ``html`` | ``json`` | ``zip``.

        Returns:
            Absolute path to the exported file.
        """
        article = self.db.get(Article, article_id)
        if not article:
            raise ValueError("Article not found")
        project = self.db.get(Project, article.project_id)
        brief = self.db.get(ContentBrief, article.brief_id)
        images = self.db.exec(
            select(ImageAsset).where(ImageAsset.article_id == article_id)
        ).all()

        slug = article.slug or seo.slugify(article.title)
        out_dir = os.path.join(settings.exports_dir, str(project.id), f"{slug}-{article_id}")
        os.makedirs(out_dir, exist_ok=True)

        metadata = self._metadata(project, article, brief, images)
        brief_json = self._brief_json(brief)

        md_path = os.path.join(out_dir, "article.md")
        html_path = os.path.join(out_dir, "article.html")
        meta_path = os.path.join(out_dir, "metadata.json")
        brief_path = os.path.join(out_dir, "brief.json")

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._markdown_with_frontmatter(article, brief))
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(self._html_document(article, brief))
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        with open(brief_path, "w", encoding="utf-8") as f:
            json.dump(brief_json, f, indent=2, ensure_ascii=False)

        if fmt == "md":
            path = md_path
        elif fmt == "html":
            path = html_path
        elif fmt == "json":
            path = meta_path
        else:
            path = self._zip(out_dir, slug, article, brief, metadata, brief_json, images)
            fmt = "zip"

        # Mark article exported and record the export.
        if article.status in ("approved", "needs_review", "draft"):
            article.status = "exported"
            article.updated_at = now()
            self.db.add(article)
        self.db.add(
            ExportLog(project_id=project.id, article_id=article_id, export_format=fmt, path=path)
        )
        self.db.commit()
        return path

    # ------------------------------------------------------------------ builders
    def _zip(self, out_dir, slug, article, brief, metadata, brief_json, images) -> str:
        zip_path = os.path.join(out_dir, f"{slug}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("article.md", self._markdown_with_frontmatter(article, brief))
            zf.writestr("article.html", self._html_document(article, brief))
            zf.writestr("metadata.json", json.dumps(metadata, indent=2, ensure_ascii=False))
            zf.writestr("brief.json", json.dumps(brief_json, indent=2, ensure_ascii=False))
            for im in images:
                if im.image_path and os.path.isfile(im.image_path):
                    zf.write(im.image_path, arcname=os.path.join("images", os.path.basename(im.image_path)))
        return zip_path

    def _metadata(self, project: Project, article: Article, brief: ContentBrief | None, images) -> dict:
        return {
            "title": article.title,
            "slug": article.slug,
            "status": article.status,
            "meta_title": brief.meta_title if brief else "",
            "meta_description": brief.meta_description if brief else "",
            "primary_keyword": brief.primary_keyword if brief else "",
            "secondary_keywords": loads(brief.secondary_keywords, []) if brief else [],
            "schema_type": brief.schema_type if brief else "Article",
            "quality_score": article.quality_score,
            "seo_score": article.seo_score,
            "project": {"name": project.name, "site_url": project.site_url, "language": project.language},
            "faq": loads(brief.faq_json, []) if brief else [],
            "internal_links": loads(brief.internal_links_json, []) if brief else [],
            "images": [
                {"kind": im.kind, "prompt": im.prompt, "alt_text": im.alt_text,
                 "file": os.path.basename(im.image_path) if im.image_path else None}
                for im in images
            ],
            "exported_at": now().isoformat(),
        }

    def _brief_json(self, brief: ContentBrief | None) -> dict:
        if not brief:
            return {}
        return {
            "title": brief.title,
            "slug": brief.slug,
            "primary_keyword": brief.primary_keyword,
            "secondary_keywords": loads(brief.secondary_keywords, []),
            "search_intent": brief.search_intent,
            "target_audience": brief.target_audience,
            "outline": loads(brief.outline_json, []),
            "internal_links": loads(brief.internal_links_json, []),
            "recommended_cta": brief.recommended_cta,
            "meta_title": brief.meta_title,
            "meta_description": brief.meta_description,
            "faq": loads(brief.faq_json, []),
            "schema_type": brief.schema_type,
        }

    def _markdown_with_frontmatter(self, article: Article, brief: ContentBrief | None) -> str:
        fm = [
            "---",
            f"title: {self._yaml(article.title)}",
            f"slug: {article.slug}",
        ]
        if brief:
            fm.append(f"meta_title: {self._yaml(brief.meta_title or '')}")
            fm.append(f"meta_description: {self._yaml(brief.meta_description or '')}")
            fm.append(f"primary_keyword: {self._yaml(brief.primary_keyword or '')}")
        fm.append("---")
        return "\n".join(fm) + "\n\n" + (article.markdown_content or "")

    def _html_document(self, article: Article, brief: ContentBrief | None) -> str:
        title = brief.meta_title if brief and brief.meta_title else article.title
        desc = brief.meta_description if brief else ""
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{self._escape(title)}</title>"
            f"<meta name='description' content='{self._escape(desc or '')}'>"
            "</head><body>" + (article.html_content or "") + "</body></html>"
        )

    @staticmethod
    def _yaml(value: str) -> str:
        return json.dumps(value or "", ensure_ascii=False)

    @staticmethod
    def _escape(text: str) -> str:
        return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#39;")
