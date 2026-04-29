from pathlib import Path

from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class OverlayStep:
    name = "overlay"

    def run(self, video_path: str, context: dict) -> str:
        logo = context["config"].get("logo", None)
        text = context["config"].get("overlay_text", None)
        position = context["config"].get("position", "bottom-right")
        opacity = float(context["config"].get("opacity", 0.8))

        overlay_expr = {
            "bottom-right": "W-w-10:H-h-10",
            "bottom-left": "10:H-h-10",
            "top-right": "W-w-10:10",
            "top-left": "10:10",
        }.get(position, "W-w-10:H-h-10")

        cmd: list[str] = ["-i", video_path]
        filter_chain: list[str] = []
        input_label = "[0:v]"
        if logo and Path(logo).exists():
            cmd.extend(["-i", logo])
            filter_chain.append(f"[1:v]format=rgba,colorchannelmixer=aa={opacity}[logo]")
            filter_chain.append(f"{input_label}[logo]overlay={overlay_expr}[v0]")
            input_label = "[v0]"

        if text:
            text_escaped = str(text).replace(":", r"\:").replace("'", r"\'")
            drawtext = (
                "drawtext="
                f"text='{text_escaped}':"
                "fontcolor=white:fontsize=30:"
                "box=1:boxcolor=black@0.4:boxborderw=8:"
                "x=(w-text_w)-20:y=(h-text_h)-20"
            )
            filter_chain.append(f"{input_label}{drawtext}[v1]")
            input_label = "[v1]"

        output_path = temp_video_path(".overlay.mp4")
        register_temp_path(context, output_path)
        if filter_chain:
            cmd.extend(
                [
                    "-filter_complex",
                    ";".join(filter_chain),
                    "-map",
                    input_label,
                    "-map",
                    "0:a?",
                ]
            )

        cmd.extend(["-c:v", "libx264", "-preset", "medium", "-c:a", "aac", output_path])
        run_ffmpeg(cmd)
        ensure_exists(output_path)

        context["overlay"] = {
            "logo": logo,
            "text": text,
            "subtitles": context["config"].get("subtitles", False),
            "position": position,
            "opacity": opacity,
            "output_path": output_path,
        }
        return output_path

