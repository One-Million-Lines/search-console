"""Image endpoints: generate prompts, generate image file, list, upload, serve."""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from ..config import settings
from ..db import get_session
from ..models import Article, ImageAsset
from ..schemas import ImageOut
from ..services.image_service import ImageService

router = APIRouter(tags=["images"])


@router.post("/api/articles/{article_id}/image-prompt", response_model=list[ImageOut])
def generate_prompts(article_id: int, db: Session = Depends(get_session)):
    try:
        assets = ImageService(db).generate_prompts(article_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return [ImageOut.from_row(a) for a in assets]


@router.post("/api/images/{asset_id}/generate", response_model=ImageOut)
def generate_image(asset_id: int, db: Session = Depends(get_session)):
    try:
        asset = ImageService(db).generate_image(asset_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ImageOut.from_row(asset)


@router.get("/api/articles/{article_id}/images", response_model=list[ImageOut])
def list_images(article_id: int, db: Session = Depends(get_session)):
    rows = ImageService(db).list_for_article(article_id)
    return [ImageOut.from_row(a) for a in rows]


@router.post("/api/articles/{article_id}/upload-image", response_model=ImageOut)
async def upload_image(article_id: int, file: UploadFile = File(...), db: Session = Depends(get_session)):
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(404, "Article not found")
    out_dir = os.path.join(settings.images_dir, str(article.project_id), str(article_id))
    os.makedirs(out_dir, exist_ok=True)
    ext = os.path.splitext(file.filename or "upload.png")[1] or ".png"
    path = os.path.join(out_dir, f"upload{ext}")
    with open(path, "wb") as f:
        f.write(await file.read())
    asset = ImageAsset(
        project_id=article.project_id, article_id=article_id, kind="hero",
        prompt="(user upload)", image_path=path, alt_text=article.title, status="uploaded",
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return ImageOut.from_row(asset)


@router.get("/api/images/file/{asset_id}")
def get_image_file(asset_id: int, db: Session = Depends(get_session)):
    asset = db.get(ImageAsset, asset_id)
    if not asset or not asset.image_path or not os.path.isfile(asset.image_path):
        raise HTTPException(404, "Image file not found")
    media = "image/svg+xml" if asset.image_path.endswith(".svg") else "image/png"
    return FileResponse(asset.image_path, media_type=media)
