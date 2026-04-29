from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class ZoomStep:
    name = "zoom"

    def __init__(
        self,
        emotion_threshold: float = 0.8,
        max_zoom: float = 1.3,
        min_interval_seconds: float = 5.0,
    ) -> None:
        self.emotion_threshold = emotion_threshold
        self.max_zoom = max_zoom
        self.min_interval_seconds = min_interval_seconds

    def run(self, video_path: str, context: dict) -> str:
        if not context["config"].get("zoom", True):
            context["zoom_events"] = []
            return video_path

        zoom_events: list[dict] = []
        last_event_time = -10_000.0
        for emotion in context.get("emotions", []):
            if emotion["score"] <= self.emotion_threshold:
                continue
            if emotion["time"] - last_event_time < self.min_interval_seconds:
                continue
            zoom_events.append(
                {
                    "start": max(0.0, emotion["time"] - 0.5),
                    "end": emotion["time"] + 1.0,
                    "scale": min(1.2, self.max_zoom),
                }
            )
            last_event_time = emotion["time"]

        context["zoom_events"] = zoom_events
        if not zoom_events:
            return video_path

        expr_parts = ["1"]
        for event in zoom_events:
            start = event["start"]
            end = event["end"]
            scale = event["scale"]
            duration = max(end - start, 0.01)
            # Smooth ease-in/out curve inside the zoom interval.
            smooth = (
                f"if(between(t,{start},{end}),"
                f"(1-cos(2*PI*(t-{start})/{duration}))/2,0)"
            )
            expr_parts.append(f"({scale - 1.0})*{smooth}")

        zoom_expr = "+".join(expr_parts)
        fps = int(context["config"].get("fps", 30))
        vf = (
            "zoompan="
            f"z='min({self.max_zoom},{zoom_expr})':"
            "x='iw/2-(iw/zoom/2)':"
            "y='ih/2-(ih/zoom/2)':"
            f"d=1:s=iwxih:fps={fps}"
        )
        output_path = temp_video_path(".zoom.mp4")
        register_temp_path(context, output_path)
        run_ffmpeg(
            [
                "-i",
                video_path,
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-c:a",
                "copy",
                output_path,
            ]
        )
        ensure_exists(output_path)
        return output_path

