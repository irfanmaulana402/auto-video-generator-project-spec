import sys
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.job import Job, JobStatus

logger = logging.getLogger(__name__)


def run_pipeline(job_id: str, db: Optional[Session] = None) -> None:
    """Entry point for running the video generation pipeline for a given job."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            logger.error("Job %s not found", job_id)
            return

        if job.status == JobStatus.cancelled.value:
            logger.info("Job %s was cancelled before execution", job_id)
            return

        logger.info("Starting pipeline execution for job %s (topic: %s)", job_id, job.topic)
        # In Phase 1 foundation, pipeline execution steps will be fully connected in Phase 2
        job.status = JobStatus.scripting.value
        job.progress = 10
        db.commit()

        # Placeholder: Phase 2 will execute script -> voiceover -> visuals -> subtitle -> render
        logger.info("Job %s processed through Phase 1 queue foundation", job_id)
    except Exception as e:
        logger.exception("Pipeline failed for job %s: %s", job_id, str(e))
        if job:
            job.status = JobStatus.failed.value
            job.error = str(e)
            db.commit()
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pipeline(sys.argv[1])
    else:
        print("Usage: python -m app.pipeline.run <job_id>")
