import shutil
import json
from pathlib import Path
from uuid import UUID
from typing import Callable

from backend.services.storage_service import StorageService
from pipeline.analyze.video_analysis import VideoAnalyzer
from pipeline.context import PipelineContext
from pipeline.planning.timeline import TimelinePlanner
from pipeline.planning.validation import validate_timeline_v3
from pipeline.render.final_render import FinalRenderer
from pipeline.render.proxy_render import ProxyRenderer
from pipeline.utils.media import cleanup_temp_files, ffprobe_json


class PipelineService:
    def __init__(self) -> None:
        self.storage = StorageService()
        self.proxy_renderer = ProxyRenderer()
        self.video_analyzer = VideoAnalyzer()
        self.timeline_planner = TimelinePlanner()
        self.final_renderer = FinalRenderer()

    def run(
        self,
        input_path: str,
        config: dict,
        job_id: UUID,
        existing_context: dict | None = None,
        progress_callback: Callable[[str, int, dict], None] | None = None,
    ) -> tuple[str, dict]:
        def update_progress(phase: str, percent: int, payload: dict | None = None) -> None:
            context["progress"] = {"phase": phase, "percent": percent}
            if progress_callback:
                progress_callback(phase, percent, payload or {})

        context = PipelineContext(config=config).to_dict()
        if existing_context:
            context.update(existing_context)
            context["config"] = config
        checkpoints = context.setdefault("checkpoints", {})
        job = str(job_id)
        proxy_path = str(self.storage.get_proxy_path(job))
        timeline_path = str(self.storage.get_timeline_path(job))
        render_path = str(self.storage.get_render_path(job))
        final_output = self.storage.get_output_path(job)

        update_progress("validate", 5, {"input_path": input_path})
        ffprobe_json(input_path)

        if checkpoints.get("proxy") and Path(proxy_path).exists():
            context["progress"] = {"phase": "proxy-resume", "percent": 20}
            update_progress("proxy-resume", 20, {"proxy_path": proxy_path})
        else:
            update_progress("proxy", 10, {"proxy_path": proxy_path})
            self.proxy_renderer.render(input_path, proxy_path)
            checkpoints["proxy"] = True

        if checkpoints.get("analyze") and context.get("analysis_result"):
            update_progress("analyze-resume", 45, {})
            analysis = context["analysis_result"]
        else:
            update_progress("analyze", 35, {})
            analysis = self.video_analyzer.run(proxy_path, context)
            context["analysis_result"] = analysis
            checkpoints["analyze"] = True

        if checkpoints.get("planning") and Path(timeline_path).exists():
            update_progress("planning-resume", 65, {"timeline_path": timeline_path})
            with open(timeline_path, "r", encoding="utf-8") as fh:
                timeline = json.load(fh)
            validate_timeline_v3(timeline)
            context["timeline_path"] = timeline_path
            context["timeline"] = timeline
        else:
            update_progress("planning", 55, {"timeline_path": timeline_path})
            timeline = self.timeline_planner.build(
                source_path=input_path,
                proxy_path=proxy_path,
                timeline_path=timeline_path,
                analysis=analysis,
                config=config,
            )
            context["timeline_path"] = timeline_path
            context["timeline"] = timeline
            checkpoints["planning"] = True
        planning_stats = {
            "clip_count": len(timeline.get("clips", [])),
            "cut_count": len(timeline.get("cuts", [])),
            "chapter_count": len(timeline.get("chapters", [])),
            "highlight_count": len(timeline.get("tracks", {}).get("highlights", [{}])[0].get("items", []))
            if timeline.get("tracks", {}).get("highlights")
            else 0,
            "subtitle_count": len(timeline.get("tracks", {}).get("subtitles", [{}])[0].get("items", []))
            if timeline.get("tracks", {}).get("subtitles")
            else 0,
        }
        context["timeline_stats"] = planning_stats
        update_progress("planning-done", 70, {"timeline_path": timeline_path, "timeline_stats": planning_stats})

        if checkpoints.get("render") and Path(render_path).exists():
            update_progress("render-resume", 90, {"render_path": render_path})
            pipeline_output = render_path
        else:
            update_progress("render", 80, {"render_path": render_path})
            pipeline_output = self.final_renderer.render(timeline, render_path)
            checkpoints["render"] = True

        update_progress("finalize", 95, {"output_path": str(final_output)})
        pipeline_out_path = Path(pipeline_output)
        if not pipeline_out_path.exists():
            raise RuntimeError(f"Pipeline step did not produce output: {pipeline_output}")

        shutil.copy2(pipeline_out_path, final_output)
        update_progress("done", 100, {"output_path": str(final_output)})
        cleanup_temp_files(context, keep={str(final_output)})

        return str(final_output), context

