import uuid
from datetime import datetime
from enum import Enum
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.core.database import Base


class JobStatus(str, Enum):
    queued = "queued"
    scripting = "scripting"
    voicing = "voicing"
    visuals = "visuals"
    rendering = "rendering"
    done = "done"
    failed = "failed"
    cancelled = "cancelled"


class AspectRatio(str, Enum):
    ar_9_16 = "9:16"
    ar_16_9 = "16:9"
    ar_1_1 = "1:1"


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    topic = Column(Text, nullable=False)
    style = Column(String(64), nullable=False, default="edukasi")
    language = Column(String(16), nullable=False, default="id")
    duration_sec = Column(Integer, nullable=False, default=60)
    aspect_ratio = Column(String(16), nullable=False, default=AspectRatio.ar_9_16.value)
    status = Column(String(32), nullable=False, default=JobStatus.queued.value, index=True)
    progress = Column(Integer, nullable=False, default=0)
    output_path = Column(String(255), nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    scenes = relationship("Scene", back_populates="job", cascade="all, delete-orphan", order_by="Scene.order")


class Scene(Base):
    __tablename__ = "scenes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    order = Column(Integer, nullable=False, default=0)
    narration = Column(Text, nullable=False)
    visual_query = Column(Text, nullable=False)
    audio_path = Column(String(255), nullable=True)
    clip_path = Column(String(255), nullable=True)

    job = relationship("Job", back_populates="scenes")
