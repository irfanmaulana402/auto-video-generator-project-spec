from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    topic: str = Field(..., min_length=3, max_length=500, description="Topik atau prompt video")
    style: str = Field(default="edukasi", max_length=64, description="Gaya video (edukasi, motivasi, promosi, dll)")
    language: str = Field(default="id", max_length=16, description="Bahasa narasi")
    duration_sec: int = Field(default=60, ge=15, le=300, description="Target durasi video dalam detik")
    aspect_ratio: Literal["9:16", "16:9", "1:1"] = Field(default="9:16", description="Format rasio video")


class SceneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str
    order: int
    narration: str
    visual_query: str
    audio_path: Optional[str] = None
    clip_path: Optional[str] = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    topic: str
    style: str
    language: str
    duration_sec: int
    aspect_ratio: str
    status: str
    progress: int
    output_path: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    scenes: List[SceneResponse] = []


class JobListResponse(BaseModel):
    jobs: List[JobResponse]
    total: int


class JobStatusUpdate(BaseModel):
    status: Optional[str] = None
    progress: Optional[int] = Field(default=None, ge=0, le=100)
    output_path: Optional[str] = None
    error: Optional[str] = None
