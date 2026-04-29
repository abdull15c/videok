from pathlib import Path

import pytest

from backend.services.media_validation_service import MediaValidationError, MediaValidationService


def test_media_validation_rejects_extension(tmp_path: Path):
    svc = MediaValidationService()
    p = tmp_path / "bad.exe"
    p.write_bytes(b"x")
    with pytest.raises(MediaValidationError) as exc:
        svc.validate_uploaded_video(str(p))
    assert exc.value.status_code == 415


def test_media_validation_uses_ffprobe(monkeypatch, tmp_path: Path):
    svc = MediaValidationService()
    p = tmp_path / "ok.mp4"
    p.write_bytes(b"x")

    monkeypatch.setattr(
        "backend.services.media_validation_service.ffprobe_json",
        lambda _: {
            "format": {"duration": "10.2"},
            "streams": [
                {"codec_type": "video", "width": 1920, "height": 1080, "codec_name": "h264"},
                {"codec_type": "audio", "codec_name": "aac"},
            ],
        },
    )
    result = svc.validate_uploaded_video(str(p))
    assert result["duration_seconds"] == 10.2
    assert result["has_audio"] is True
