"""Article endpoints: generate from brief, list, get, update, review, approve, export."""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from ..db import get_session
from ..models import Article
from ..schemas import ArticleOut, ArticlePatch
from ..services.article_service import ArticleService
from ..services.export_service import ExportService

router = APIRouter(tags=["articles"])


@router.post("/api/briefs/{brief_id}/article", response_model=ArticleOut, status_code=201)
def generate_article(brief_id: int, db: Session = Depends(get_session)):
    try:
        article = ArticleService(db).generate(brief_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ArticleOut.from_row(article)


@router.get("/api/projects/{project_id}/articles", response_model=list[ArticleOut])
def list_articles(project_id: int, db: Session = Depends(get_session)):
    rows = db.exec(
        select(Article).where(Article.project_id == project_id).order_by(Article.created_at.desc())
    ).all()
    return [ArticleOut.from_row(a) for a in rows]


@router.get("/api/articles/{article_id}", response_model=ArticleOut)
def get_article(article_id: int, db: Session = Depends(get_session)):
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(404, "Article not found")
    return ArticleOut.from_row(a)


@router.put("/api/articles/{article_id}", response_model=ArticleOut)
def update_article(article_id: int, patch: ArticlePatch, db: Session = Depends(get_session)):
    try:
        article = ArticleService(db).update(article_id, patch.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ArticleOut.from_row(article)


@router.post("/api/articles/{article_id}/regenerate", response_model=ArticleOut)
def regenerate_article(article_id: int, db: Session = Depends(get_session)):
    try:
        article = ArticleService(db).regenerate(article_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ArticleOut.from_row(article)


@router.post("/api/articles/{article_id}/review", response_model=ArticleOut)
def review_article(article_id: int, db: Session = Depends(get_session)):
    try:
        article = ArticleService(db).review(article_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ArticleOut.from_row(article)


@router.post("/api/articles/{article_id}/approve", response_model=ArticleOut)
def approve_article(article_id: int, db: Session = Depends(get_session)):
    try:
        article = ArticleService(db).set_status(article_id, "approved")
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ArticleOut.from_row(article)


@router.post("/api/articles/{article_id}/reject", response_model=ArticleOut)
def reject_article(article_id: int, db: Session = Depends(get_session)):
    try:
        article = ArticleService(db).set_status(article_id, "rejected")
    except ValueError as e:
        raise HTTPException(404, str(e))
    return ArticleOut.from_row(article)


@router.post("/api/articles/{article_id}/export")
def export_article(article_id: int, fmt: str = Query("zip"), db: Session = Depends(get_session)):
    if not db.get(Article, article_id):
        raise HTTPException(404, "Article not found")
    try:
        path = ExportService(db).export(article_id, fmt=fmt)
    except ValueError as e:
        raise HTTPException(404, str(e))
    filename = os.path.basename(path)
    media = {
        "md": "text/markdown",
        "html": "text/html",
        "json": "application/json",
        "zip": "application/zip",
    }.get(fmt, "application/octet-stream")
    return FileResponse(path, filename=filename, media_type=media)
