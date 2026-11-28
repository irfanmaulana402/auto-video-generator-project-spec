from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.job import Job, JobStatus
from app.schemas.job import JobCreate, JobResponse, JobListResponse
from app.workers.queue import enqueue_job

router = APIRouter()


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreate, db: Session = Depends(get_db)) -> Job:
    """Create a new video generation job and enqueue it."""
    job = Job(
        topic=payload.topic,
        style=payload.style,
        language=payload.language,
        duration_sec=payload.duration_sec,
        aspect_ratio=payload.aspect_ratio,
        status=JobStatus.queued.value,
        progress=0,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    enqueue_job(job.id)
    return job


@router.get("", response_model=JobListResponse)
def list_jobs(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> JobListResponse:
    """List all video generation jobs with pagination and optional status filter."""
    query = db.query(Job)
    if status:
        query = query.filter(Job.status == status)

    total = query.count()
    jobs = query.order_by(Job.created_at.desc()).offset(offset).limit(limit).all()

    return JobListResponse(jobs=jobs, total=total)


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Session = Depends(get_db)) -> Job:
    """Get job detail and current progress."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job {job_id} not found")
    return job


@router.post("/{job_id}/cancel", response_model=JobResponse)
def cancel_job(job_id: str, db: Session = Depends(get_db)) -> Job:
    """Cancel a queued or running job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job {job_id} not found")

    if job.status in (JobStatus.done.value, JobStatus.cancelled.value):
        return job

    job.status = JobStatus.cancelled.value
    db.commit()
    db.refresh(job)
    return job


@router.post("/{job_id}/retry", response_model=JobResponse)
def retry_job(job_id: str, db: Session = Depends(get_db)) -> Job:
    """Retry a failed or cancelled job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job {job_id} not found")

    if job.status not in (JobStatus.failed.value, JobStatus.cancelled.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot retry job with status '{job.status}'. Only failed or cancelled jobs can be retried.",
        )

    job.status = JobStatus.queued.value
    job.progress = 0
    job.error = None
    db.commit()
    db.refresh(job)

    enqueue_job(job.id)
    return job
