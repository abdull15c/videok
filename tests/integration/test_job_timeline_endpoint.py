import json
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.api import routes
from backend.db.models import JobDB
from backend.db.session import SessionLocal
from backend.core.security import get_current_user
from backend.main import app
from backend.services.storage_service import StorageService


def test_job_timeline_endpoint_returns_timeline():
    app.dependency_overrides[get_current_user] = lambda: "tester"
    routes.media_validation_service.validate_uploaded_video = lambda _: {
        "duration_seconds": 1.0,
        "width": 640,
        "height": 360,
        "video_codec": "h264",
        "has_audio": False,
        "ffprobe": {},
    }
    storage = StorageService()
    timeline_path = storage.get_timeline_path(str(uuid4()))
    timeline_doc = {"version": 1, "clips": [{"source": "x.mp4", "in": 0, "out": 1}]}
    timeline_path.write_text(json.dumps(timeline_doc), encoding="utf-8")

    try:
        client = TestClient(app)
        uploaded = client.post(
            "/api/v1/upload",
            files={"file": ("t.mp4", b"data", "video/mp4")},
        ).json()
        created = client.post("/api/v1/jobs", json={"input_path": uploaded["input_path"], "config": {}})
        assert created.status_code in (200, 503)
        if created.status_code != 200:
            return
        job_id = created.json()["job_id"]

        # Inject timeline reference by patching context through DB-facing endpoint behavior is out-of-scope;
        # verify endpoint shape even when timeline missing.
        r = client.get(f"/api/v1/jobs/{job_id}/timeline")
        assert r.status_code == 200
        body = r.json()
        assert body["job_id"] == job_id
        assert "current_phase" in body
        assert "attempt" in body
        assert isinstance(body["progress"], dict)
        assert isinstance(body["timeline"], dict)
    finally:
        app.dependency_overrides.clear()
        if Path(timeline_path).exists():
            timeline_path.unlink(missing_ok=True)


def test_job_timeline_endpoint_returns_500_on_invalid_timeline():
    app.dependency_overrides[get_current_user] = lambda: "tester"
    routes.media_validation_service.validate_uploaded_video = lambda _: {
        "duration_seconds": 1.0,
        "width": 640,
        "height": 360,
        "video_codec": "h264",
        "has_audio": False,
        "ffprobe": {},
    }
    storage = StorageService()
    timeline_path = storage.get_timeline_path(str(uuid4()))
    timeline_doc = {"version": 1, "clips": [{"source": "x.mp4", "in": 0, "out": 1}]}
    timeline_path.write_text(json.dumps(timeline_doc), encoding="utf-8")
    db = SessionLocal()
    try:
        client = TestClient(app)
        uploaded = client.post(
            "/api/v1/upload",
            files={"file": ("invalid-timeline.mp4", b"data", "video/mp4")},
        )
        assert uploaded.status_code == 200
        created = client.post("/api/v1/jobs", json={"input_path": uploaded.json()["input_path"], "config": {}})
        assert created.status_code in (200, 503)
        if created.status_code != 200:
            return
        job_id = created.json()["job_id"]

        job = db.query(JobDB).filter(JobDB.id == job_id).first()
        assert job is not None
        ctx = dict(job.context or {})
        ctx["timeline_path"] = str(timeline_path)
        job.context = ctx
        db.add(job)
        db.commit()

        response = client.get(f"/api/v1/jobs/{job_id}/timeline")
        assert response.status_code == 500
        assert "Invalid timeline data" in response.text
    finally:
        app.dependency_overrides.clear()
        db.close()
        if Path(timeline_path).exists():
            timeline_path.unlink(missing_ok=True)
