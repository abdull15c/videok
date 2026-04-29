from uuid import uuid4

from backend.db.session import SessionLocal
from backend.models.job import JobCreateRequest, VideoConfig
from backend.services.job_service import job_service


def test_claim_job_is_atomic():
    db = SessionLocal()
    try:
        payload = JobCreateRequest(input_path="storage/input/test.mp4", config=VideoConfig())
        job = job_service.create_job(db, payload)
        claimed = job_service.claim_job(db, job.id, "task-1")
        assert claimed is not None
        claimed_again = job_service.claim_job(db, job.id, "task-2")
        assert claimed_again is None
    finally:
        db.close()
