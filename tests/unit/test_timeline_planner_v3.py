import json
from pathlib import Path

from pipeline.planning.timeline import TimelinePlanner


def test_timeline_planner_builds_v3_schema(tmp_path: Path, monkeypatch):
    planner = TimelinePlanner()
    timeline_path = tmp_path / "timeline.json"
    source_path = tmp_path / "in.mp4"
    proxy_path = tmp_path / "proxy.mp4"
    source_path.write_bytes(b"vid")
    proxy_path.write_bytes(b"proxy")

    monkeypatch.setattr("pipeline.planning.timeline.video_duration_seconds", lambda _: 10.0)
    analysis = {
        "scenes": [{"start": 0.0, "end": 4.0}, {"start": 4.0, "end": 10.0}],
        "faces": [{"time": 2.0, "bbox": [10, 10, 100, 100]}],
        "peaks": [{"time": 3.0, "type": "happy", "score": 0.9}],
    }
    timeline = planner.build(
        source_path=str(source_path),
        proxy_path=str(proxy_path),
        timeline_path=str(timeline_path),
        analysis=analysis,
        config={"fps": 30, "bitrate": "8M", "target_resolution": "1280x720"},
    )

    assert timeline["version"] == 3
    assert timeline["schema"] == "timeline.v3"
    assert len(timeline["clips"]) == 2
    assert timeline["tracks"]["highlights"][0]["items"][0]["reason"] == "happy"
    assert timeline["tracks"]["smart_crop"][0]["keyframes"][0]["bbox"] == [10, 10, 100, 100]

    loaded = json.loads(timeline_path.read_text(encoding="utf-8"))
    assert loaded["version"] == 3
