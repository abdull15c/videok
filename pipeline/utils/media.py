from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path


def temp_video_path(suffix: str = ".mp4") -> str:
    handle = tempfile.NamedTemporaryFile(prefix="vidom_", suffix=suffix, delete=False)
    handle.close()
    return handle.name


def run_command(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{stderr}")


def run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    run_command(cmd)


def ffprobe_json(path: str) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        raise RuntimeError(f"ffprobe failed for {path}\n{stderr}")
    return json.loads(proc.stdout)


def video_duration_seconds(path: str) -> float:
    data = ffprobe_json(path)
    fmt = data.get("format", {})
    return float(fmt.get("duration", 0.0))


def ensure_exists(path: str) -> None:
    if not Path(path).exists():
        raise RuntimeError(f"Expected output does not exist: {path}")


def video_stream_info(path: str) -> dict:
    data = ffprobe_json(path)
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            return stream
    raise RuntimeError(f"No video stream found in {path}")


def register_temp_path(context: dict, path: str) -> None:
    artifacts = context.setdefault("artifacts", {})
    temp_files = artifacts.setdefault("temp_files", [])
    temp_files.append(path)


def cleanup_temp_files(context: dict, keep: set[str] | None = None) -> None:
    keep_paths = keep or set()
    artifacts = context.get("artifacts", {})
    for path in artifacts.get("temp_files", []):
        if path in keep_paths:
            continue
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            continue
