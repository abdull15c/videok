import logging
import time
from datetime import datetime, timezone

from celery import Celery

from backend.core.config import get_settings
from backend.core.logging import setup_logging
from backend.core.metrics import job_processing_duration_seconds, jobs_processed_total
from backend.db.session import SessionLocal
from backend.models.job import JobStatus
from backend.services.job_service import job_service
from backend.services.pipeline_service import PipelineService
from pipeline.utils.media import cleanup_temp_files

settings = get_settings()
setup_logging()
logger = logging.getLogger("vidom.worker")
celery_app = Celery(
    "vidom_worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

pipeline_service = PipelineService()


@celery_app.task(
    name="process_video",
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=settings.celery_task_max_retries,
)
def process_video(self, job_id: str) -> dict:
    from uuid import UUID

    uid = UUID(job_id)
    db = SessionLocal()
    started_at = time.perf_counter()
    context: dict = {}
    try:
        job = job_service.get_job(db, uid)
        if not job:
            jobs_processed_total.labels(status="not_found").inc()
            return {"ok": False, "error": f"Job {job_id} not found"}

        claimed = job_service.claim_job(db, uid, self.request.id)
        if not claimed:
            jobs_processed_total.labels(status="duplicate").inc()
            logger.info("job already claimed, skip duplicate task", extra={"job_id": job_id})
            return {"ok": True, "job_id": job_id, "skipped": "duplicate-claim"}
        job_service.add_event(
            db,
            job_id=uid,
            phase="running",
            level="info",
            message="Job claimed by worker",
            payload={"task_id": self.request.id},
        )
        logger.info("job processing started", extra={"job_id": job_id})

        def progress_callback(phase: str, percent: int, payload: dict) -> None:
            job_service.update_status(
                db,
                uid,
                JobStatus.RUNNING,
                current_phase=phase,
                progress_percent=percent,
            )
            job_service.add_event(
                db,
                job_id=uid,
                phase=phase,
                level="info",
                message=f"Progress {percent}%",
                payload=payload,
            )

        output_path, context = pipeline_service.run(
            input_path=job.input_path,
            config=job.config,
            job_id=uid,
            existing_context=job.context or {},
            progress_callback=progress_callback,
        )
        timeline_stats = context.get("timeline_stats", {})
        if timeline_stats:
            job_service.add_event(
                db,
                job_id=uid,
                phase="planning",
                level="info",
                message="Timeline build stats",
                payload=timeline_stats,
            )
        job_service.update_status(
            db,
            uid,
            JobStatus.DONE,
            output_path=output_path,
            context=context,
            current_phase=str(context.get("progress", {}).get("phase", "done")),
            phase_finished_at=datetime.now(timezone.utc),
            progress_percent=100,
        )
        job_service.add_event(
            db,
            job_id=uid,
            phase="done",
            level="info",
            message="Job completed",
            payload={"output_path": output_path},
        )
        logger.info("job processing done", extra={"job_id": job_id})
        jobs_processed_total.labels(status="done").inc()
        job_processing_duration_seconds.observe(time.perf_counter() - started_at)
        return {"ok": True, "job_id": job_id, "output_path": output_path}
    except Exception as exc:  # pragma: no cover
        logger.exception("job processing failed", extra={"job_id": job_id})
        if self.request.retries < settings.celery_task_max_retries:
            job_service.update_status(
                db,
                uid,
                JobStatus.RETRYING,
                error=str(exc),
                context=context,
                current_phase=str(context.get("progress", {}).get("phase", "retrying")),
                progress_percent=int(context.get("progress", {}).get("percent", 0) or 0),
            )
            job_service.add_event(
                db,
                job_id=uid,
                phase=str(context.get("progress", {}).get("phase", "retrying")),
                level="warn",
                message=f"Retry scheduled: {exc}",
                payload={},
            )
            jobs_processed_total.labels(status="retrying").inc()
        else:
            job_service.update_status(
                db,
                uid,
                JobStatus.FAILED,
                error=str(exc),
                context=context,
                current_phase=str(context.get("progress", {}).get("phase", "failed")),
                phase_finished_at=datetime.now(timezone.utc),
                progress_percent=int(context.get("progress", {}).get("percent", 0) or 0),
            )
            job_service.add_event(
                db,
                job_id=uid,
                phase=str(context.get("progress", {}).get("phase", "failed")),
                level="error",
                message=str(exc),
                payload={},
            )
            jobs_processed_total.labels(status="failed").inc()
        job_processing_duration_seconds.observe(time.perf_counter() - started_at)
        raise
    finally:
        cleanup_temp_files(context)
        db.close()

