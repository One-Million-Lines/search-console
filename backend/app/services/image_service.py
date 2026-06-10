"""ImageService: generate image prompts, optional images, and alt text.

Always produces structured image prompts + alt text via the AI layer. When an image
provider is configured (``IMAGE_PROVIDER=openai``) it generates and stores a real PNG;
otherwise it writes a lightweight local SVG placeholder so the export package still
contains an image asset. Users may also upload a custom image.
"""
from __future__ import annotations

import base64
import os

import httpx
from sqlmodel import Session, select

from ..config import settings
from ..models import Article, ContentBrief, ImageAsset, Project
from ..utils.common import now


class ImageService:
    """Creates image prompts and (optionally) image files for articles."""

    def __init__(self, db: Session):
        self.db = db

    def generate_prompts(self, article_id: int) -> list[ImageAsset]:
        """Generate hero/social/diagram prompts + alt text for an article."""
        from ..ai import tasks

        article = self.db.get(Article, article_id)
        if not article:
            raise ValueError("Article not found")
        project = self.db.get(Project, article.project_id)
        brief = self.db.get(ContentBrief, article.brief_id)
        primary = brief.primary_keyword if brief else article.title
        intent = brief.search_intent if brief else ""

        data = tasks.generate_image_prompt(self.db, project, article.title, primary or "", intent or "")
        assets = []
        spec = [
            ("hero", data.get("hero_image_prompt", "")),
            ("social", data.get("social_image_prompt", "")),
            ("diagram", data.get("diagram_prompt", "")),
        ]
        for kind, prompt in spec:
            if not prompt:
                continue
            asset = self._upsert(
                article, kind=kind, prompt=prompt,
                alt_text=data.get("alt_text", ""),
                recommended_style=data.get("recommended_style", ""),
            )
            assets.append(asset)
        self.db.commit()
        for a in assets:
            self.db.refresh(a)
        return assets

    def generate_image(self, asset_id: int) -> ImageAsset:
        """Produce an image file for an asset (real provider or SVG placeholder)."""
        asset = self.db.get(ImageAsset, asset_id)
        if not asset:
            raise ValueError("Image asset not found")
        out_dir = os.path.join(settings.images_dir, str(asset.project_id), str(asset.article_id))
        os.makedirs(out_dir, exist_ok=True)

        if settings.IMAGE_PROVIDER == "openai" and settings.LLM_API_KEY:
            try:
                path = self._generate_openai(asset, out_dir)
                asset.image_path = path
                asset.status = "generated"
            except Exception:
                asset.image_path = self._placeholder_svg(asset, out_dir)
                asset.status = "generated"
        else:
            asset.image_path = self._placeholder_svg(asset, out_dir)
            asset.status = "generated"
        asset.created_at = asset.created_at or now()
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        return asset

    def list_for_article(self, article_id: int) -> list[ImageAsset]:
        return self.db.exec(
            select(ImageAsset).where(ImageAsset.article_id == article_id)
        ).all()

    # ------------------------------------------------------------------ helpers
    def _upsert(self, article: Article, *, kind: str, prompt: str, alt_text: str, recommended_style: str) -> ImageAsset:
        existing = self.db.exec(
            select(ImageAsset).where(
                ImageAsset.article_id == article.id, ImageAsset.kind == kind
            )
        ).first()
        asset = existing or ImageAsset(project_id=article.project_id, article_id=article.id, kind=kind)
        asset.prompt = prompt
        asset.alt_text = alt_text
        asset.recommended_style = recommended_style
        if not existing:
            asset.status = "prompt_only"
        self.db.add(asset)
        return asset

    def _generate_openai(self, asset: ImageAsset, out_dir: str) -> str:  # pragma: no cover - needs key
        from litellm import image_generation

        resp = image_generation(
            model=settings.IMAGE_MODEL,
            prompt=asset.prompt,
            api_key=settings.LLM_API_KEY,
            n=1,
            size="1024x1024",
        )
        item = resp["data"][0]
        path = os.path.join(out_dir, f"{asset.kind}.png")
        if item.get("b64_json"):
            with open(path, "wb") as f:
                f.write(base64.b64decode(item["b64_json"]))
        elif item.get("url"):
            with httpx.Client(timeout=60) as client:
                data = client.get(item["url"]).content
            with open(path, "wb") as f:
                f.write(data)
        return path

    def _placeholder_svg(self, asset: ImageAsset, out_dir: str) -> str:
        """Write a simple labelled SVG placeholder representing the prompt."""
        label = (asset.prompt or asset.kind)[:80]
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' width='1024' height='576'>"
            "<rect width='100%' height='100%' fill='#eef2ff'/>"
            "<rect x='24' y='24' width='976' height='528' rx='16' fill='#c7d2fe'/>"
            f"<text x='512' y='280' font-family='sans-serif' font-size='28' fill='#3730a3' "
            f"text-anchor='middle'>{asset.kind.upper()} IMAGE</text>"
            f"<text x='512' y='320' font-family='sans-serif' font-size='16' fill='#4338ca' "
            f"text-anchor='middle'>{self._escape(label)}</text>"
            "</svg>"
        )
        path = os.path.join(out_dir, f"{asset.kind}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        return path

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )
