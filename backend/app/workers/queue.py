import logging
from typing import Optional
from redis import Redis
from rq import Queue

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis_conn: Optional[Redis] = None


def get_redis_connection() -> Optional[Redis]:
    global _redis_conn
    if settings.QUEUE_MODE == "disabled":
        return None
    try:
        if _redis_conn is None:
            _redis_conn = Redis.from_url(settings.REDIS_URL)
        _redis_conn.ping()
        return _redis_conn
    except Exception as e:
        logger.warning("Redis connection failed (%s): %s", settings.REDIS_URL, e)
        _redis_conn = None
        return None


def get_queue() -> Optional[Queue]:
    conn = get_redis_connection()
    if conn is None:
        return None
    return Queue(settings.QUEUE_NAME, connection=conn)


def enqueue_job(job_id: str) -> bool:
    """Enqueues job to RQ based on QUEUE_MODE setting."""
    if settings.QUEUE_MODE == "disabled":
        logger.info("Queue is disabled; skipping enqueue for job %s", job_id)
        return False

    try:
        q = get_queue()
        if q is not None:
            from app.pipeline.run import run_pipeline
            q.enqueue(run_pipeline, job_id, job_id=f"job_{job_id}")
            logger.info("Enqueued job %s to Redis queue '%s'", job_id, settings.QUEUE_NAME)
            return True
        elif settings.QUEUE_MODE == "redis":
            raise RuntimeError(f"Failed to connect to Redis at {settings.REDIS_URL}")
        else:
            logger.warning("Queue mode is auto and Redis is offline; job %s remains in queued state", job_id)
            return False
    except Exception as e:
        if settings.QUEUE_MODE == "redis":
            raise
        logger.warning("Could not enqueue job %s: %s", job_id, e)
        return False
