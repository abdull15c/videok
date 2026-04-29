import pytest

from pipeline.planning.validation import validate_timeline_v3


def test_timeline_validation_rejects_wrong_version():
    with pytest.raises(ValueError):
        validate_timeline_v3({"version": 1})


def test_timeline_validation_accepts_minimal_v3():
    timeline = {
        "version": 3,
        "schema": "timeline.v3",
        "project": {"source": "x.mp4", "duration": 1.0},
        "clips": [{"id": "clip_1", "source": "x.mp4", "in": 0.0, "out": 1.0}],
        "tracks": {
            "video": [],
            "audio": [],
            "subtitles": [],
            "highlights": [],
            "smart_crop": [],
        },
    }
    assert validate_timeline_v3(timeline) == timeline


def test_timeline_validation_rejects_invalid_clip_range():
    timeline = {
        "version": 3,
        "schema": "timeline.v3",
        "project": {"source": "x.mp4", "duration": 1.0},
        "clips": [{"id": "clip_1", "source": "x.mp4", "in": 1.0, "out": 1.0}],
        "tracks": {
            "video": [],
            "audio": [],
            "subtitles": [],
            "highlights": [],
            "smart_crop": [],
        },
    }
    with pytest.raises(ValueError):
        validate_timeline_v3(timeline)
