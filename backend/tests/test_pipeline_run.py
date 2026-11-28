import tempfile
from pathlib import Path
from app.core.config import settings
from app.models.job import Job, JobStatus
from app.pipeline.run import run_pipeline


def test_run_pipeline_job_not_found(db_session):
    # Should not crash if job is missing, creates a new job with that topic string
    with tempfile.TemporaryDirectory() as td:
        orig = settings.STORAGE_DIR
        settings.STORAGE_DIR = td
        try:
            result = run_pipeline("Topik Baru Dari Test", db=db_session)
            assert result is not None
            assert Path(result).exists()
        finally:
            settings.STORAGE_DIR = orig


def test_run_pipeline_cancelled_job(db_session):
    job = Job(topic="To be cancelled", status=JobStatus.cancelled.value)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    run_pipeline(job.id, db=db_session)

    db_session.refresh(job)
    assert job.status == JobStatus.cancelled.value


def test_run_pipeline_queued_job_to_done(db_session):
    with tempfile.TemporaryDirectory() as td:
        orig = settings.STORAGE_DIR
        settings.STORAGE_DIR = td
        try:
            job = Job(
                topic="3 Tips Sehat",
                style="edukasi",
                language="id",
                duration_sec=20,
                status=JobStatus.queued.value,
            )
            db_session.add(job)
            db_session.commit()
            db_session.refresh(job)

            result = run_pipeline(job.id, db=db_session)

            db_session.refresh(job)
            assert job.status == JobStatus.done.value
            assert job.progress == 100
            assert job.output_path == result
            assert Path(result).exists()
            assert len(job.scenes) >= 3
        finally:
            settings.STORAGE_DIR = orig
