"""Content brief endpoints: generate from cluster/opportunity, list, get, update."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..db import get_session
from ..models import ContentBrief, Project
from ..schemas import BriefOut, BriefPatch
from ..services.brief_service import BriefService

router = APIRouter(tags=["briefs"])


@router.post("/api/clusters/{cluster_id}/brief", response_model=BriefOut, status_code=201)
def brief_from_cluster(cluster_id: int, db: Session = Depends(get_session)):
    try:
        brief = BriefService(db).from_cluster(cluster_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return BriefOut.from_row(brief)


@router.post("/api/opportunities/{opportunity_id}/brief", response_model=BriefOut, status_code=201)
def brief_from_opportunity(opportunity_id: int, db: Session = Depends(get_session)):
    try:
        brief = BriefService(db).from_opportunity(opportunity_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return BriefOut.from_row(brief)


@router.get("/api/projects/{project_id}/briefs", response_model=list[BriefOut])
def list_briefs(project_id: int, db: Session = Depends(get_session)):
    rows = db.exec(
        select(ContentBrief)
        .where(ContentBrief.project_id == project_id)
        .order_by(ContentBrief.created_at.desc())
    ).all()
    return [BriefOut.from_row(b) for b in rows]


@router.get("/api/briefs/{brief_id}", response_model=BriefOut)
def get_brief(brief_id: int, db: Session = Depends(get_session)):
    b = db.get(ContentBrief, brief_id)
    if not b:
        raise HTTPException(404, "Brief not found")
    return BriefOut.from_row(b)


@router.put("/api/briefs/{brief_id}", response_model=BriefOut)
def update_brief(brief_id: int, patch: BriefPatch, db: Session = Depends(get_session)):
    try:
        brief = BriefService(db).update(brief_id, patch.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(404, str(e))
    return BriefOut.from_row(brief)
