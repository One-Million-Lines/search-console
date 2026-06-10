"""Topic cluster endpoints: generate (job), list, get."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..db import get_session
from ..models import Project, TopicCluster
from ..schemas import ClusterOut, JobOut
from ..services.cluster_service import ClusterService
from ..services.job_service import JobService

router = APIRouter(tags=["clusters"])


@router.post("/api/projects/{project_id}/clusters/generate", response_model=JobOut)
def generate(project_id: int, db: Session = Depends(get_session)):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    jobs = JobService(db)
    job = jobs.create("topic_clustering", project_id)

    def work(ctx):
        n = ClusterService(ctx.db).generate(project_id, progress=lambda d, t: ctx.progress(d, t))
        return {"clusters": n, "message": f"Created {n} topic clusters"}

    jobs.run_async(job.id, work)
    return JobOut.from_row(job)


@router.get("/api/projects/{project_id}/clusters", response_model=list[ClusterOut])
def list_clusters(project_id: int, db: Session = Depends(get_session)):
    rows = db.exec(
        select(TopicCluster)
        .where(TopicCluster.project_id == project_id)
        .order_by(TopicCluster.created_at.desc())
    ).all()
    return [ClusterOut.from_row(c) for c in rows]


@router.get("/api/clusters/{cluster_id}", response_model=ClusterOut)
def get_cluster(cluster_id: int, db: Session = Depends(get_session)):
    c = db.get(TopicCluster, cluster_id)
    if not c:
        raise HTTPException(404, "Cluster not found")
    return ClusterOut.from_row(c)
