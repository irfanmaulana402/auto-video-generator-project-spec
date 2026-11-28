import logging
import sys
from redis import Redis
from rq import Worker, Queue, Connection

from app.core.config import settings
from app.core.database import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("worker")


def start_worker() -> None:
    """Starts RQ worker listening to configured queue."""
    logger.info("Initializing database before starting worker...")
    init_db()

    logger.info("Connecting worker to Redis at %s...", settings.REDIS_URL)
    redis_conn = Redis.from_url(settings.REDIS_URL)

    with Connection(redis_conn):
        queue = Queue(settings.QUEUE_NAME)
        logger.info("Worker listening to queue: %s", settings.QUEUE_NAME)
        worker = Worker([queue], connection=redis_conn)
        worker.work(with_scheduler=True)


if __name__ == "__main__":
    start_worker()
