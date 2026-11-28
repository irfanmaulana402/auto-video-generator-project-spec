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

---

## Phase 2 — Pipeline

1. **LLM & Script Generation (`script.py`)**:
   - Implemented Gemini API client via REST (`gemini-1.5-flash`) when `GEMINI_API_KEY` is present in `.env`.
   - Added a built-in deterministic scene generator for offline/local development that structures engaging intro, bullet points, and outro according to target duration and language (`id` / `en`). This allows end-to-end tests and local workflows to run without mandatory paid API keys.

2. **TTS Voiceover (`tts.py`)**:
   - Chosen **Edge-TTS** (`id-ID-GadisNeural` for Indonesian, `en-US-JennyNeural` for English) for natural, high-fidelity neural speech without requiring paid API keys.
   - Included an FFmpeg-based synthetic audio fallback (`anullsrc`) for isolated unit testing and extreme offline scenarios.
   - Audio duration is measured using FFmpeg/ffprobe.

3. **Visuals & Footage Generation (`visuals.py`)**:
   - Integrated Pexels Video API for stock footage downloads when `PEXELS_API_KEY` is configured.
   - Built a dynamic visual generator using Pillow + FFmpeg that generates styled scene cards (with deterministic color palettes derived from scene query MD5 hashes) scaled to exact aspect ratio dimensions (`1080x1920` for 9:16, `1920x1080` for 16:9, `1080x1080` for 1:1) and duration.

4. **Subtitles (`subtitle.py`)**:
   - Implemented standard `.srt` format generation with precise millisecond timestamps (`00:00:00,000 --> 00:00:00,000`).
   - Long narrations (>10 words) are split into balanced subtitle chunks for mobile readability.

5. **Assembly & Video Rendering (`render.py`)**:
   - Merges audio and visual clips per scene using FFmpeg `-shortest`.
   - Concatenates scene videos using the FFmpeg concat demuxer (using relative file entries in the concat list).
   - Burns styled subtitles onto the MP4 with white font, high-contrast dark outline, and responsive vertical margins adjusted for vertical (9:16) vs horizontal formats.
   - Cleans up temporary artifacts automatically after final MP4 generation.

6. **Orchestrator & CLI Runner (`run.py`)**:
   - Pipeline stages: `scripting` (20%) -> `voicing` (40%) -> `visuals` (60%) -> `rendering` (80%) -> `done` (100%).
   - Persists all intermediate `Scene` records with audio paths and clip paths into the database.
   - Resume & retry capability: reuses existing audio and visual files on disk if retrying a failed or paused job.
   - CLI usage: `python -m app.pipeline.run "<topic or job_id>"`. If passed a prompt topic, creates a new Job record and processes it end-to-end.

7. **Phase 2 Verification**:
   - 29 unit and integration tests passing (`pytest backend/tests`), covering every pipeline module independently and end-to-end job execution.
