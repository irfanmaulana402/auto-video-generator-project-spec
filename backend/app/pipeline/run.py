import logging
import os
from pathlib import Path
import sys
import uuid
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.models.job import Job, Scene, JobStatus
from app.pipeline.script import generate_script
from app.pipeline.tts import generate_voiceover
from app.pipeline.visuals import fetch_visual
from app.pipeline.subtitle import generate_subtitles
from app.pipeline.render import render_video

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("pipeline")


def execute_pipeline(job: Job, db: Session) -> str:
    """Executes the full video generation pipeline for a Job record."""
    job_id = job.id
    logger.info("Executing pipeline for Job %s ('%s')", job_id, job.topic)

    storage_root = Path(settings.STORAGE_DIR)
    audio_dir = storage_root / "audio" / job_id
    assets_dir = storage_root / "assets" / job_id
    output_dir = storage_root / "output"

    audio_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Check cancellation
    db.refresh(job)
    if job.status == JobStatus.cancelled.value:
        logger.info("Job %s was cancelled", job_id)
        return ""

    # -------------------------------------------------------------
    # 1. Script Generation (Progress: 20%)
    # -------------------------------------------------------------
    logger.info("Phase 1/5: Generating script...")
    job.status = JobStatus.scripting.value
    job.progress = 20
    db.commit()

    # Reuse existing scenes if retrying, or generate new ones
    existing_scenes = db.query(Scene).filter(Scene.job_id == job_id).order_by(Scene.order).all()
    if existing_scenes:
        scenes_data: List[Dict[str, Any]] = [
            {
                "id": s.id,
                "order": s.order,
                "narration": s.narration,
                "visual_query": s.visual_query,
                "audio_path": s.audio_path,
                "clip_path": s.clip_path,
            }
            for s in existing_scenes
        ]
        logger.info("Reusing %d existing scenes from database", len(scenes_data))
    else:
        raw_scenes = generate_script(
            topic=job.topic,
            style=job.style,
            language=job.language,
            duration_sec=job.duration_sec,
        )
        scenes_data = []
        for s in raw_scenes:
            db_scene = Scene(
                job_id=job_id,
                order=s["order"],
                narration=s["narration"],
                visual_query=s["visual_query"],
            )
            db.add(db_scene)
            db.commit()
            db.refresh(db_scene)
            scenes_data.append({
                "id": db_scene.id,
                "order": db_scene.order,
                "narration": db_scene.narration,
                "visual_query": db_scene.visual_query,
                "audio_path": None,
                "clip_path": None,
            })

    # Check cancellation
    db.refresh(job)
    if job.status == JobStatus.cancelled.value:
        return ""

    # -------------------------------------------------------------
    # 2. Voice-over TTS (Progress: 40%)
    # -------------------------------------------------------------
    logger.info("Phase 2/5: Synthesizing voiceovers...")
    job.status = JobStatus.voicing.value
    job.progress = 40
    db.commit()

    for item in scenes_data:
        order = item["order"]
        audio_file = str(audio_dir / f"scene_{order:03d}.mp3")

        # Resume if audio already exists on disk
        if not (Path(audio_file).exists() and Path(audio_file).stat().st_size > 0):
            duration = generate_voiceover(
                narration=item["narration"],
                language=job.language,
                output_path=audio_file,
            )
        else:
            from app.pipeline.tts import get_media_duration
            duration = get_media_duration(audio_file)

        item["audio_path"] = audio_file
        item["duration_sec"] = duration

        # Update Scene in DB
        db_scene = db.query(Scene).filter(Scene.id == item["id"]).first()
        if db_scene:
            db_scene.audio_path = audio_file
            db.commit()

    # Check cancellation
    db.refresh(job)
    if job.status == JobStatus.cancelled.value:
        return ""

    # -------------------------------------------------------------
    # 3. Visual Footage / Clip Generation (Progress: 60%)
    # -------------------------------------------------------------
    logger.info("Phase 3/5: Generating visual clips...")
    job.status = JobStatus.visuals.value
    job.progress = 60
    db.commit()

    for item in scenes_data:
        order = item["order"]
        clip_file = str(assets_dir / f"scene_{order:03d}.mp4")

        # Reuse clip if already generated
        if not (Path(clip_file).exists() and Path(clip_file).stat().st_size > 0):
            fetch_visual(
                visual_query=item["visual_query"],
                aspect_ratio=job.aspect_ratio,
                target_duration_sec=item["duration_sec"],
                output_path=clip_file,
            )

        item["clip_path"] = clip_file

        # Update Scene in DB
        db_scene = db.query(Scene).filter(Scene.id == item["id"]).first()
        if db_scene:
            db_scene.clip_path = clip_file
            db.commit()

    # Check cancellation
    db.refresh(job)
    if job.status == JobStatus.cancelled.value:
        return ""

    # -------------------------------------------------------------
    # 4. Subtitle Generation (.srt)
    # -------------------------------------------------------------
    logger.info("Phase 4/5: Generating subtitles...")
    srt_path = str(output_dir / f"{job_id}.srt")
    generate_subtitles(scenes_data, srt_path)

    # -------------------------------------------------------------
    # 5. FFmpeg Assembly & Rendering (Progress: 80% -> 100%)
    # -------------------------------------------------------------
    logger.info("Phase 5/5: Rendering final video...")
    job.status = JobStatus.rendering.value
    job.progress = 80
    db.commit()

    final_output_mp4 = str(output_dir / f"{job_id}.mp4")
    render_video(
        scenes=scenes_data,
        subtitle_path=srt_path,
        aspect_ratio=job.aspect_ratio,
        output_path=final_output_mp4,
    )

    # -------------------------------------------------------------
    # 6. Mark Job Completed
    # -------------------------------------------------------------
    job.status = JobStatus.done.value
    job.progress = 100
    job.output_path = final_output_mp4
    job.error = None
    db.commit()

    logger.info("Video generation completed successfully: %s", final_output_mp4)
    return final_output_mp4


def run_pipeline(job_id_or_topic: str, db: Optional[Session] = None) -> Optional[str]:
    """Runs the pipeline by job ID, or creates a new job if given a topic string."""
    init_db()
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # Check if job_id_or_topic is an existing job ID
        job = db.query(Job).filter(Job.id == job_id_or_topic).first()
        if not job:
            # If not a valid existing ID, treat as a new topic prompt from CLI
            logger.info("No job found with ID '%s'. Creating new Job with this topic...", job_id_or_topic)
            job = Job(
                topic=job_id_or_topic,
                style="edukasi",
                language="id",
                duration_sec=30,
                aspect_ratio="9:16",
                status=JobStatus.queued.value,
            )
            db.add(job)
            db.commit()
            db.refresh(job)

        output_path = execute_pipeline(job, db)
        return output_path
    except Exception as e:
        logger.exception("Pipeline failed: %s", e)
        if "job" in locals() and job:
            job.status = JobStatus.failed.value
            job.error = str(e)
            db.commit()
        raise
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = " ".join(sys.argv[1:])
        print(f"Running pipeline for: {target}")
        result = run_pipeline(target)
        print(f"Result: {result}")
    else:
        print("Usage: python -m app.pipeline.run \"<topik atau job_id>\"")
