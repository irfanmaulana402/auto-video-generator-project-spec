from app.models.job import Job, JobStatus
from app.pipeline.run import run_pipeline


def test_run_pipeline_job_not_found():
    # Should not crash if job is missing
    run_pipeline("non-existent-id")


def test_run_pipeline_cancelled_job(db_session):
    job = Job(topic="To be cancelled", status=JobStatus.cancelled.value)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    run_pipeline(job.id)

    db_session.refresh(job)
    assert job.status == JobStatus.cancelled.value


def test_run_pipeline_queued_job(db_session):
    job = Job(topic="Process me", status=JobStatus.queued.value)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    run_pipeline(job.id)

    db_session.refresh(job)
    assert job.status == JobStatus.scripting.value
    assert job.progress == 10
