from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class TransitionsStep:
    name = "transitions"

    def run(self, video_path: str, context: dict) -> str:
        scenes = context.get("scenes", [])
        transitions = []
        for idx in range(len(scenes) - 1):
            transitions.append(
                {
                    "after_scene": idx,
                    "type": "fade",
                    "duration": 0.25,
                }
            )
        context["transitions"] = transitions
        if not transitions:
            return video_path

        vf_parts: list[str] = []
        for tr in transitions:
            scene_end = float(scenes[tr["after_scene"]]["end"])
            duration = float(tr["duration"])
            out_start = max(scene_end - duration, 0.0)
            vf_parts.append(f"fade=t=out:st={out_start}:d={duration}")
            vf_parts.append(f"fade=t=in:st={scene_end}:d={duration}")

        output_path = temp_video_path(".transitions.mp4")
        register_temp_path(context, output_path)
        run_ffmpeg(
            [
                "-i",
                video_path,
                "-vf",
                ",".join(vf_parts),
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

