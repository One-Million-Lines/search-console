"""Google Search Console endpoints: connect, list properties, import."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlmodel import Session, select

from ..db import get_session
from ..models import GscImportRun, Project
from ..schemas import ImportRunOut
from ..services.gsc_service import GSCService

router = APIRouter(prefix="/api/projects/{project_id}/gsc", tags=["gsc"])


class ConnectBody(BaseModel):
    auth_type: str = "api"              # api | oauth | service_account
    property_url: str | None = None
    credentials_json: str | None = None


@router.post("/connect")
def connect(project_id: int, body: ConnectBody, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    try:
        cred = GSCService(db).connect(
            project_id, body.auth_type, body.property_url, body.credentials_json
        )
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return {"status": cred.status, "auth_type": cred.auth_type, "property_url": cred.property_url}


@router.get("/status")
def status(project_id: int, db: Session = Depends(get_session)):
    cred = GSCService(db).get_credential(project_id)
    if not cred:
        return {"status": "disconnected", "auth_type": None, "property_url": None}
    return {"status": cred.status, "auth_type": cred.auth_type, "property_url": cred.property_url}


@router.get("/properties")
def properties(project_id: int, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    try:
        return {"properties": GSCService(db).list_properties(project_id)}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, str(e)) from e


@router.post("/import", response_model=ImportRunOut)
async def import_data(
    project_id: int,
    source: str = Form("api"),
    date_from: str = Form(""),
    date_to: str = Form(""),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_session),
):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    csv_content = await file.read() if file is not None else None
    run = GSCService(db).import_data(
        project_id, source=source, date_from=date_from, date_to=date_to, csv_content=csv_content
    )
    return ImportRunOut.from_row(run)


@router.get("/imports", response_model=list[ImportRunOut])
def list_imports(project_id: int, db: Session = Depends(get_session)):
    rows = db.exec(
        select(GscImportRun)
        .where(GscImportRun.project_id == project_id)
        .order_by(GscImportRun.created_at.desc())
    ).all()
    return [ImportRunOut.from_row(r) for r in rows]
