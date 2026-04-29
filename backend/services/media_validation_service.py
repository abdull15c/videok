from dataclasses import dataclass
from pathlib import Path

from pipeline.utils.media import ffprobe_json


@dataclass
class MediaValidationError(Exception):
    code: str
    message: str
    status_code: int


class MediaValidationService:
    allowed_extensions = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
    allowed_video_codecs = {
        "h264",
        "hevc",
        "vp9",
        "av1",
        "mpeg4",
    }

    def validate_uploaded_video(self, path: str) -> dict:
        p = Path(path)
        if p.suffix.lower() not in self.allowed_extensions:
            raise MediaValidationError("UNSUPPORTED_EXTENSION", "Unsupported file extension", 415)

        probe = ffprobe_json(path)
        streams = probe.get("streams", [])
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        if not v_stream:
            raise MediaValidationError("NO_VIDEO_STREAM", "Uploaded file has no video stream", 422)

        duration = float(probe.get("format", {}).get("duration", 0.0) or 0.0)
        if duration <= 0:
            raise MediaValidationError("INVALID_DURATION", "Video duration must be > 0", 422)

        width = int(v_stream.get("width", 0) or 0)
        height = int(v_stream.get("height", 0) or 0)
        if width <= 0 or height <= 0:
            raise MediaValidationError("INVALID_RESOLUTION", "Video resolution is invalid", 422)

        codec = str(v_stream.get("codec_name", "")).lower()
        if codec and codec not in self.allowed_video_codecs:
            raise MediaValidationError("UNSUPPORTED_CODEC", f"Unsupported codec: {codec}", 422)

        return {
            "duration_seconds": duration,
            "width": width,
            "height": height,
            "video_codec": codec,
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
            "ffprobe": probe,
        }
