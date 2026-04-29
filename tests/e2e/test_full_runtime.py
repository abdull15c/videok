import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest


API_BASE = os.getenv("VIDOM_API_BASE", "http://localhost:8080/api/v1")
API_USER = os.getenv("VIDOM_API_USER", "admin")
API_PASSWORD = os.getenv("VIDOM_API_PASSWORD", "admin")
E2E_TIMEOUT_SECONDS = int(os.getenv("VIDOM_E2E_TIMEOUT_SECONDS", "180"))


def _http_json(method: str, url: str, payload: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, method=method, data=data)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    if payload is not None:
        req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        parsed = json.loads(body) if body else {}
        return exc.code, parsed


def _auth_token() -> str:
    status, body = _http_json(
        "POST",
        f"{API_BASE}/auth/token",
        {"username": API_USER, "password": API_PASSWORD},
    )
    if status != 200:
        raise RuntimeError(f"Auth failed: {status} {body}")
    return body["access_token"]


def _create_sample_video(path: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc=size=640x360:rate=24",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=1000:sample_rate=44100",
        "-t",
        "6",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(path),
    ]
    subprocess.run(cmd, check=True)


def _upload_file(token: str, file_path: Path) -> dict:
    boundary = "----vidomE2EBoundary"
    file_bytes = file_path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"\r\n'
        "Content-Type: video/mp4\r\n\r\n"
    ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(f"{API_BASE}/upload", method="POST", data=body)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


@pytest.mark.e2e
def test_full_runtime_processing():
    if not shutil_which("ffmpeg"):
        pytest.skip("ffmpeg is required for e2e test")

    try:
        urllib.request.urlopen(f"{API_BASE}/../health", timeout=5)
    except Exception:
        pytest.skip("API is not running; start docker compose first")

    token = _auth_token()
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample.mp4"
        _create_sample_video(sample)

        uploaded = _upload_file(token, sample)
        input_path = uploaded["input_path"]
        status, created = _http_json(
            "POST",
            f"{API_BASE}/jobs",
            {"input_path": input_path, "config": {"zoom": True, "ads": True, "style": "cinematic"}},
            {"Authorization": f"Bearer {token}"},
        )
        assert status == 200, created
        job_id = created["job_id"]

        deadline = time.time() + E2E_TIMEOUT_SECONDS
        last_status = "pending"
        while time.time() < deadline:
            s, state = _http_json(
                "GET",
                f"{API_BASE}/jobs/{job_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert s == 200, state
            last_status = state["status"]
            if last_status in {"done", "failed"}:
                break
            time.sleep(2)

        assert last_status == "done", f"job ended with status={last_status}"
        output_path = state.get("output_path")
        assert output_path, "output_path is missing"
        assert Path(output_path).exists(), f"output does not exist: {output_path}"


def shutil_which(name: str) -> str | None:
    return subprocess.run(
        ["bash", "-lc", f"command -v {name}"],
        capture_output=True,
        text=True,
    ).stdout.strip() or None
