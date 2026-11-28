import pytest
from app.core.config import settings
from app.workers.queue import enqueue_job


def test_enqueue_job_disabled_mode(monkeypatch):
    monkeypatch.setattr(settings, "QUEUE_MODE", "disabled")
    result = enqueue_job("test-job-id")
    assert result is False


def test_enqueue_job_auto_mode_offline_redis(monkeypatch):
    monkeypatch.setattr(settings, "QUEUE_MODE", "auto")
    monkeypatch.setattr(settings, "REDIS_URL", "redis://localhost:9999/0")
    result = enqueue_job("test-job-id")
    assert result is False


def test_enqueue_job_redis_mode_offline_redis_raises(monkeypatch):
    monkeypatch.setattr(settings, "QUEUE_MODE", "redis")
    monkeypatch.setattr(settings, "REDIS_URL", "redis://localhost:9999/0")
    with pytest.raises(Exception):
        enqueue_job("test-job-id")
