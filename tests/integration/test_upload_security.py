from pathlib import Path

from fastapi.testclient import TestClient

from backend.api import routes
from backend.core.security import get_current_user
from backend.main import app


def test_upload_ignores_malicious_filename():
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
        response = client.post(
            "/api/v1/upload",
            files={"file": ("../../escape.mp4", b"data", "video/mp4")},
        )
        assert response.status_code == 200
        data = response.json()
        assert ".." not in data["filename"]
        assert data["filename"].endswith(".mp4")
        input_path = Path(data["input_path"])
        assert input_path.exists()
        assert input_path.parent == Path(routes.storage.settings.input_dir)
    finally:
        app.dependency_overrides.clear()
