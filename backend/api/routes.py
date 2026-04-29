import json
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from kombu.exceptions import OperationalError
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.core.config import get_settings
from backend.core.rate_limit import enforce_rate_limit
from backend.core.security import create_access_token, get_current_user
from backend.models.job import (
    JobCreateRequest,
    JobCreateResponse,
    JobListResponse,
    JobResponse,
    JobStatus,
    JobTimelineResponse,
    JobTimelinePreviewResponse,
    JobEventResponse,
    TokenRequest,
    TokenResponse,
    UploadResponse,
)
from backend.services.job_service import job_service
from backend.services.media_validation_service import MediaValidationError, MediaValidationService
from backend.services.storage_service import StorageService
from pipeline.planning.validation import validate_timeline_v3
from workers.worker import process_video

router = APIRouter()
storage = StorageService()
media_validation_service = MediaValidationService()
settings = get_settings()


@router.post("/auth/token", response_model=TokenResponse)
def issue_token(payload: TokenRequest, request: Request) -> TokenResponse:
    enforce_rate_limit(request, "auth-token")
    if payload.username != settings.api_token_user or payload.password != settings.api_token_password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(access_token=create_access_token(payload.username))


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    request: Request,
    file: UploadFile = File(...),
    _: str = Depends(get_current_user),
) -> UploadResponse:
    enforce_rate_limit(request, "upload")
    target = storage.create_safe_input_path(file.filename)
    chunk_size = 1024 * 1024
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    total = 0
    with target.open("wb") as fh:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                fh.close()
                target.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File too large")
            fh.write(chunk)
    try:
        media_validation_service.validate_uploaded_video(str(target))
    except MediaValidationError as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})
    return UploadResponse(filename=target.name, input_path=str(target))


@router.post("/jobs", response_model=JobCreateResponse)
def create_job(
    payload: JobCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> JobCreateResponse:
    enforce_rate_limit(request, "jobs-create")
    if not Path(payload.input_path).exists():
        raise HTTPException(status_code=404, detail="Input file not found")
    if not storage.is_within_input_dir(payload.input_path):
        raise HTTPException(status_code=400, detail="Input path must be inside storage/input")

    job = job_service.create_job(db, payload)
    try:
        process_video.delay(str(job.id))
    except OperationalError as exc:
        job_service.update_status(db, job.id, JobStatus.FAILED, error=f"Queue error: {exc}")
        raise HTTPException(status_code=503, detail="Queue unavailable") from exc
    except Exception:
        raise
    return JobCreateResponse(job_id=job.id, status=JobStatus(job.status))


@router.get("/jobs", response_model=JobListResponse)
def list_jobs(
    request: Request,
    status_filter: JobStatus | None = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> JobListResponse:
    enforce_rate_limit(request, "jobs-list")
    limit = max(1, min(limit, 200))
    offset = max(0, offset)
    items, total = job_service.list_jobs(
        db,
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    return JobListResponse(
        items=[job_service.to_response(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job_status(
    job_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> JobResponse:
    enforce_rate_limit(request, "jobs-get")
    job = job_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job_service.to_response(job)


@router.get("/jobs/{job_id}/timeline", response_model=JobTimelineResponse)
def get_job_timeline(
    job_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> JobTimelineResponse:
    enforce_rate_limit(request, "jobs-timeline")
    job = job_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    timeline: dict = {}
    timeline_path = str(job.context.get("timeline_path", ""))
    if timeline_path and Path(timeline_path).exists():
        with open(timeline_path, "r", encoding="utf-8") as fh:
            timeline = json.load(fh)
        try:
            validate_timeline_v3(timeline)
        except ValueError as exc:
            raise HTTPException(status_code=500, detail=f"Invalid timeline data: {exc}") from exc

    return JobTimelineResponse(
        job_id=job.id,
        current_phase=job.current_phase,
        attempt=job.attempt,
        progress=job.context.get("progress", {}),
        timeline=timeline,
    )


@router.get("/jobs/{job_id}/timeline/preview", response_model=JobTimelinePreviewResponse)
def get_job_timeline_preview(
    job_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> JobTimelinePreviewResponse:
    enforce_rate_limit(request, "jobs-timeline-preview")
    job = job_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    timeline: dict = {}
    timeline_path = str(job.context.get("timeline_path", ""))
    if timeline_path and Path(timeline_path).exists():
        with open(timeline_path, "r", encoding="utf-8") as fh:
            timeline = json.load(fh)
        try:
            validate_timeline_v3(timeline)
        except ValueError as exc:
            raise HTTPException(status_code=500, detail=f"Invalid timeline data: {exc}") from exc

    highlights = timeline.get("tracks", {}).get("highlights", [])
    subtitles = timeline.get("tracks", {}).get("subtitles", [])
    return JobTimelinePreviewResponse(
        job_id=job.id,
        clips=timeline.get("clips", []),
        cuts=timeline.get("cuts", []),
        highlights=highlights[0].get("items", []) if highlights else [],
        subtitles=subtitles[0].get("items", []) if subtitles else [],
        chapters=timeline.get("chapters", []),
        stats={
            "clip_count": len(timeline.get("clips", [])),
            "cut_count": len(timeline.get("cuts", [])),
            "highlight_count": len(highlights[0].get("items", [])) if highlights else 0,
            "subtitle_count": len(subtitles[0].get("items", [])) if subtitles else 0,
            "chapter_count": len(timeline.get("chapters", [])),
        },
    )


@router.get("/jobs/{job_id}/events", response_model=list[JobEventResponse])
def get_job_events(
    job_id: UUID,
    request: Request,
    limit: int = 200,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> list[JobEventResponse]:
    enforce_rate_limit(request, "jobs-events")
    job = job_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job_service.list_events(db, job_id, limit=max(1, min(limit, 1000)))

