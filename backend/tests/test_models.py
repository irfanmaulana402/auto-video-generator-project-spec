from sqlalchemy.orm import Session
from app.models.job import Job, Scene, JobStatus


def test_job_and_scene_relationship(db_session: Session):
    job = Job(
        topic="5 tips coding",
        status=JobStatus.queued.value,
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    scene1 = Scene(job_id=job.id, order=1, narration="Intro tips", visual_query="laptop coding")
    scene2 = Scene(job_id=job.id, order=2, narration="Tip 1", visual_query="clean code screen")
    db_session.add_all([scene1, scene2])
    db_session.commit()
    db_session.refresh(job)

    assert len(job.scenes) == 2
    assert job.scenes[0].order == 1
    assert job.scenes[1].order == 2

    # Cascade delete
    db_session.delete(job)
    db_session.commit()

    remaining_scenes = db_session.query(Scene).filter(Scene.job_id == job.id).all()
    assert len(remaining_scenes) == 0
