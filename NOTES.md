# Technical Decisions & Notes

## Phase 1 — Fondasi

1. **Job Queue (`RQ` vs `Celery`)**:
   - Chosen **RQ (Redis Queue)** over Celery because `SPEC.md` explicitly allows RQ ("Celery + Redis (atau RQ biar simpel)"), and RQ requires minimal configuration and fits a lightweight Python/FastAPI MVP.
   - Added `QUEUE_MODE` setting (`auto` | `redis` | `disabled`):
     - `redis`: strictly enqueues onto Redis/RQ (used in `docker-compose.yml`).
     - `auto` (default for local dev): attempts to enqueue to Redis/RQ, and if Redis is unavailable locally, keeps the job in `queued` state with a warning log instead of failing job creation.
     - `disabled`: skips Redis enqueueing (useful for isolated API tests).

2. **Database & ORM (`SQLite` + `SQLAlchemy 2.0`)**:
   - Chosen SQLAlchemy 2.0 ORM with SQLite (`sqlite:///./storage/app.db` by default) and `check_same_thread=False` for FastAPI compatibility.
   - UUID primary keys are stored as 36-character strings (`String(36)`) for clean cross-compatibility between SQLite and future PostgreSQL migration.
   - `Job.status` uses a string column validated via a Python `StrEnum` (`JobStatus`: `queued`, `scripting`, `voicing`, `visuals`, `rendering`, `done`, `failed`, `cancelled`). Added `cancelled` to support `POST /api/jobs/{id}/cancel` cleanly.

3. **Authentication Deferral**:
   - Per `SPEC.md` Section 12 (Roadmap), JWT authentication (`POST /api/auth/login` and route guards) is scheduled for **Phase 4 — Remote & Keamanan**. Phase 1 leaves endpoints open for local foundation development and testing, while putting `JWT_SECRET_KEY` and `CORS_ORIGINS` scaffolding in `core/config.py`.

4. **Endpoints Implemented in Phase 1**:
   - Required by Phase 1: `POST /api/jobs`, `GET /api/jobs`.
   - Also included `GET /health`, `GET /api/jobs/{id}`, `POST /api/jobs/{id}/cancel`, and `POST /api/jobs/{id}/retry` so the full job lifecycle is testable from Phase 1 onward.

5. **Docker Compose & Container Setup**:
   - Containerized services: `api` (FastAPI + Uvicorn), `redis` (Redis 7 Alpine), and `worker` (RQ worker).
   - Healthcheck added to Redis container to ensure API and Worker services only start when Redis is responsive.
   - Volume mounts for `./backend/app` (enabling live code reload during development) and `./storage` for shared media & database files between host and containers.

6. **Phase 1 Verification**:
   - 17 unit and integration tests passing (`pytest backend/tests`), covering database models, job lifecycle transitions, validation rules, RQ enqueueing behaviors, and pipeline runner.
