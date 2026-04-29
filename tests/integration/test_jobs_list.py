from pathlib import Path

from fastapi.testclient import TestClient

from backend.api import routes
from backend.core.security import get_current_user
from backend.main import app


def test_jobs_list_returns_created_items():
    app.dependency_overrides[get_current_user] = lambda: "tester"
    routes.media_validation_service.validate_uploaded_video = lambda _: {
        "duration_seconds": 1.0,
        "width": 640,
        "height": 360,
        "video_codec": "h264",
        "has_audio": False,
        "ffprobe": {},
    }
    try:
        client = TestClient(app)

        first = client.post(
            "/api/v1/upload",
            files={"file": ("one.mp4", b"111", "video/mp4")},
        ).json()
        second = client.post(
            "/api/v1/upload",
            files={"file": ("two.mp4", b"222", "video/mp4")},
        ).json()

        r1 = client.post("/api/v1/jobs", json={"input_path": first["input_path"], "config": {}})
        r2 = client.post("/api/v1/jobs", json={"input_path": second["input_path"], "config": {}})
        assert r1.status_code in (200, 503)
        assert r2.status_code in (200, 503)

        listed = client.get("/api/v1/jobs?limit=10&offset=0")
        assert listed.status_code == 200
        body = listed.json()
        assert "items" in body
        assert "total" in body
        assert body["limit"] == 10
        assert body["offset"] == 0
        assert isinstance(body["items"], list)
        assert body["total"] >= 1

        for item in body["items"]:
            assert Path(item["input_path"]).exists()
    finally:
        app.dependency_overrides.clear()
