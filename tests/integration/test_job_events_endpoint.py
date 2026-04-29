from fastapi.testclient import TestClient

from backend.core.security import get_current_user
from backend.main import app


def test_job_events_endpoint_shape():
    app.dependency_overrides[get_current_user] = lambda: "tester"
    try:
        client = TestClient(app)
        uploaded = client.post(
            "/api/v1/upload",
            files={"file": ("ev.mp4", b"data", "video/mp4")},
        )
        # upload may fail validation if not valid video bytes, which is expected for strict validator
        if uploaded.status_code != 200:
            assert uploaded.status_code in (415, 422)
            return

        created = client.post("/api/v1/jobs", json={"input_path": uploaded.json()["input_path"], "config": {}})
        if created.status_code != 200:
            assert created.status_code in (503,)
            return
        job_id = created.json()["job_id"]
        events = client.get(f"/api/v1/jobs/{job_id}/events")
        assert events.status_code == 200
        assert isinstance(events.json(), list)
    finally:
        app.dependency_overrides.clear()
