from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from backend.db.models import JobDB, JobEventDB
from backend.models.job import JobCreateRequest, JobEventResponse, JobResponse, JobStatus


class JobService:
    def create_job(self, db: Session, payload: JobCreateRequest) -> JobDB:
        job = JobDB(
            input_path=payload.input_path,
            status=JobStatus.PENDING.value,
            current_phase="pending",
            progress_percent=0,
            attempt=0,
            config=payload.config.model_dump(),
            context={},
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def get_job(self, db: Session, job_id: UUID) -> JobDB | None:
        return db.query(JobDB).filter(JobDB.id == job_id).first()

    def list_jobs(
        self,
        db: Session,
        *,
        status: JobStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[JobDB], int]:
        query = db.query(JobDB)
        if status is not None:
            query = query.filter(JobDB.status == status.value)
        total = query.count()
        items = (
            query.order_by(JobDB.created_at.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )
        return items, total

    def update_status(
        self,
        db: Session,
        job_id: UUID,
        status: JobStatus,
        output_path: str | None = None,
        error: str | None = None,
        context: dict | None = None,
        current_phase: str | None = None,
        phase_started_at: datetime | None = None,
        phase_finished_at: datetime | None = None,
        attempt: int | None = None,
        progress_percent: int | None = None,
        celery_task_id: str | None = None,
    ) -> JobDB | None:
        job = self.get_job(db, job_id)
        if not job:
            return None
        job.status = status.value
        if output_path is not None:
            job.output_path = output_path
        if error is not None:
            job.error = error
        if context is not None:
            job.context = context
        if current_phase is not None:
            job.current_phase = current_phase
        if phase_started_at is not None:
            job.phase_started_at = phase_started_at
        if phase_finished_at is not None:
            job.phase_finished_at = phase_finished_at
        if attempt is not None:
            job.attempt = attempt
        if progress_percent is not None:
            job.progress_percent = max(0, min(100, int(progress_percent)))
        if celery_task_id is not None:
            job.celery_task_id = celery_task_id
        job.updated_at = datetime.now(timezone.utc)
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def to_response(self, job: JobDB) -> JobResponse:
        return JobResponse(
            id=job.id,
            input_path=job.input_path,
            output_path=job.output_path,
            status=JobStatus(job.status),
            current_phase=job.current_phase,
            progress_percent=job.progress_percent,
            attempt=job.attempt,
            phase_started_at=job.phase_started_at,
            phase_finished_at=job.phase_finished_at,
            error=job.error,
            config=job.config,
            context=job.context,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )

    def claim_job(self, db: Session, job_id: UUID, celery_task_id: str | None) -> JobDB | None:
        stmt = (
            update(JobDB)
            .where(
                JobDB.id == job_id,
                JobDB.status.in_([JobStatus.PENDING.value, JobStatus.RETRYING.value]),
            )
            .values(
                status=JobStatus.RUNNING.value,
                current_phase="running",
                updated_at=datetime.now(timezone.utc),
                phase_started_at=datetime.now(timezone.utc),
                celery_task_id=celery_task_id,
                attempt=JobDB.attempt + 1,
            )
            .returning(JobDB.id)
        )
        result = db.execute(stmt).first()
        if not result:
            db.rollback()
            return None
        db.commit()
        return self.get_job(db, job_id)

    def add_event(
        self,
        db: Session,
        *,
        job_id: UUID,
        phase: str,
        level: str,
        message: str,
        payload: dict | None = None,
    ) -> None:
        db.add(
            JobEventDB(
                job_id=job_id,
                phase=phase,
                level=level,
                message=message,
                payload=payload or {},
            )
        )
        db.commit()

    def list_events(self, db: Session, job_id: UUID, limit: int = 200) -> list[JobEventResponse]:
        rows = (
            db.query(JobEventDB)
            .filter(JobEventDB.job_id == job_id)
            .order_by(JobEventDB.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            JobEventResponse(
                id=row.id,
                phase=row.phase,
                level=row.level,
                message=row.message,
                payload=row.payload,
                created_at=row.created_at,
            )
            for row in rows
        ]


job_service = JobService()

