import json
from pathlib import Path
from uuid import uuid4

from backend.services.pipeline_service import PipelineService


def test_pipeline_resume_skips_proxy_and_analysis(monkeypatch):
    service = PipelineService()
    job_id = uuid4()
    job = str(job_id)
    proxy = service.storage.get_proxy_path(job)
    timeline = service.storage.get_timeline_path(job)
    render = service.storage.get_render_path(job)
    output = service.storage.get_output_path(job)

    proxy.write_bytes(b"proxy")
    timeline.write_text(
        json.dumps(
            {
                "version": 3,
                "schema": "timeline.v3",
                "project": {"source": "x.mp4", "proxy": str(proxy), "duration": 1.0},
                "analysis": {},
                "tracks": {
                    "video": [{"id": "v1", "clips": []}],
                    "audio": [{"id": "a1", "clips": []}],
                    "subtitles": [{"id": "s1", "items": []}],
                    "highlights": [{"id": "h1", "items": []}],
                    "smart_crop": [{"id": "c1", "keyframes": []}],
                },
                "cuts": [],
                "chapters": [],
                "clips": [{"id": "clip_1", "source": "x.mp4", "in": 0.0, "out": 1.0, "filters": [], "config": {}}],
            }
        ),
        encoding="utf-8",
    )
    render.write_bytes(b"rendered")

    monkeypatch.setattr(service.proxy_renderer, "render", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("proxy should not run")))
    monkeypatch.setattr(service.video_analyzer, "run", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("analyze should not run")))
    monkeypatch.setattr(service.timeline_planner, "build", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("planning should not run")))
    monkeypatch.setattr(service.final_renderer, "render", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("render should not run")))
    monkeypatch.setattr("backend.services.pipeline_service.ffprobe_json", lambda _: {"ok": True})

    final, ctx = service.run(
        input_path=str(proxy),
        config={},
        job_id=job_id,
        existing_context={
            "checkpoints": {"proxy": True, "analyze": True, "planning": True, "render": True},
            "analysis_result": {"scenes": []},
        },
    )

    assert Path(final) == output
    assert output.exists()
    assert ctx["progress"]["phase"] == "done"
