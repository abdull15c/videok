from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    RETRYING = "retrying"
    DONE = "done"
    FAILED = "failed"


class VideoConfig(BaseModel):
    quality: str = "max"
    zoom: bool = True
    ads: bool = True
    style: str = "cinematic"
    target_resolution: str = "1920x1080"
    bitrate: str = "15M"
    fps: int = 30


class JobCreateRequest(BaseModel):
    input_path: str
    config: VideoConfig = Field(default_factory=VideoConfig)


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Job(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    input_path: str
    output_path: str | None = None
    status: JobStatus = JobStatus.PENDING
    error: str | None = None
    config: VideoConfig = Field(default_factory=VideoConfig)
    context: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UploadResponse(BaseModel):
    filename: str
    input_path: str


class JobCreateResponse(BaseModel):
    job_id: UUID
    status: JobStatus


class JobResponse(BaseModel):
    id: UUID
    input_path: str
    output_path: str | None = None
    status: JobStatus
    current_phase: str
    progress_percent: int = 0
    attempt: int
    phase_started_at: datetime | None = None
    phase_finished_at: datetime | None = None
    error: str | None = None
    config: dict[str, Any]
    context: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
    limit: int
    offset: int


class JobTimelineResponse(BaseModel):
    job_id: UUID
    current_phase: str
    attempt: int
    progress: dict[str, Any] = Field(default_factory=dict)
    timeline: dict[str, Any] = Field(default_factory=dict)


class JobTimelinePreviewResponse(BaseModel):
    job_id: UUID
    clips: list[dict[str, Any]] = Field(default_factory=list)
    cuts: list[dict[str, Any]] = Field(default_factory=list)
    highlights: list[dict[str, Any]] = Field(default_factory=list)
    subtitles: list[dict[str, Any]] = Field(default_factory=list)
    chapters: list[dict[str, Any]] = Field(default_factory=list)
    stats: dict[str, Any] = Field(default_factory=dict)


class JobEventResponse(BaseModel):
    id: int
    phase: str
    level: str
    message: str
    payload: dict[str, Any]
    created_at: datetime

