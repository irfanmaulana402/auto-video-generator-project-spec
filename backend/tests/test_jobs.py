import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.job import Job, JobStatus


def test_create_job_success(client: TestClient):
    payload = {
        "topic": "5 tips produktivitas harian",
        "style": "motivasi",
        "language": "id",
        "duration_sec": 60,
        "aspect_ratio": "9:16",
    }
    response = client.post("/api/jobs", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["topic"] == payload["topic"]
    assert data["style"] == payload["style"]
    assert data["language"] == payload["language"]
    assert data["duration_sec"] == 60
    assert data["aspect_ratio"] == "9:16"
    assert data["status"] == "queued"
    assert data["progress"] == 0
    assert "id" in data
    assert "created_at" in data


def test_create_job_validation_errors(client: TestClient):
    # Topic too short
    res_short = client.post("/api/jobs", json={"topic": "ab"})
    assert res_short.status_code == 422

    # Invalid aspect ratio
    res_ratio = client.post(
        "/api/jobs",
        json={"topic": "Topik valid", "aspect_ratio": "4:3"},
    )
    assert res_ratio.status_code == 422

    # Duration out of bounds
    res_dur = client.post(
        "/api/jobs",
        json={"topic": "Topik valid", "duration_sec": 10},
    )
    assert res_dur.status_code == 422


def test_list_jobs(client: TestClient):
    # Initially empty
    res = client.get("/api/jobs")
    assert res.status_code == 200
    assert res.json()["total"] == 0
    assert res.json()["jobs"] == []

    # Create two jobs
    client.post("/api/jobs", json={"topic": "Job 1"})
    client.post("/api/jobs", json={"topic": "Job 2"})

    res2 = client.get("/api/jobs")
    assert res2.status_code == 200
    data = res2.json()
    assert data["total"] == 2
    assert len(data["jobs"]) == 2
    # Check descending order
    assert data["jobs"][0]["topic"] == "Job 2"
    assert data["jobs"][1]["topic"] == "Job 1"


def test_list_jobs_filter_by_status(client: TestClient, db_session: Session):
    j1 = Job(topic="Done job", status=JobStatus.done.value)
    j2 = Job(topic="Queued job", status=JobStatus.queued.value)
    db_session.add_all([j1, j2])
    db_session.commit()

    res_done = client.get("/api/jobs?status=done")
    assert res_done.status_code == 200
    data = res_done.json()
    assert data["total"] == 1
    assert data["jobs"][0]["topic"] == "Done job"


def test_get_job_detail(client: TestClient):
    create_res = client.post("/api/jobs", json={"topic": "Detailed Job"})
    job_id = create_res.json()["id"]

    res = client.get(f"/api/jobs/{job_id}")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == job_id
    assert data["topic"] == "Detailed Job"
    assert data["scenes"] == []


def test_get_job_not_found(client: TestClient):
    res = client.get("/api/jobs/non-existent-uuid")
    assert res.status_code == 404


def test_cancel_job(client: TestClient):
    create_res = client.post("/api/jobs", json={"topic": "Job to cancel"})
    job_id = create_res.json()["id"]

    res = client.post(f"/api/jobs/{job_id}/cancel")
    assert res.status_code == 200
    assert res.json()["status"] == "cancelled"

    # Cancelling again returns current status cleanly
    res2 = client.post(f"/api/jobs/{job_id}/cancel")
    assert res2.status_code == 200
    assert res2.json()["status"] == "cancelled"


def test_retry_job(client: TestClient, db_session: Session):
    # Failed job can be retried
    job = Job(topic="Failed job", status=JobStatus.failed.value, error="Render timeout", progress=50)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    res = client.post(f"/api/jobs/{job.id}/retry")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "queued"
    assert data["progress"] == 0
    assert data["error"] is None


def test_retry_non_failed_job_rejected(client: TestClient, db_session: Session):
    job = Job(topic="Active job", status=JobStatus.scripting.value)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    res = client.post(f"/api/jobs/{job.id}/retry")
    assert res.status_code == 400
