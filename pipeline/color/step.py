from pathlib import Path

from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class ColorStep:
    name = "color"

    LUT_BY_STYLE = {
        "cinematic": "LUT_1",
        "vlog": "LUT_2",
        "iphone": "LUT_3",
    }

    def run(self, video_path: str, context: dict) -> str:
        style = context["config"].get("style", "cinematic")
        contrast = float(context["config"].get("contrast", 1.08))
        saturation = float(context["config"].get("saturation", 1.12))
        gamma = float(context["config"].get("gamma", 1.0))

        vf_parts = [f"eq=contrast={contrast}:saturation={saturation}:gamma={gamma}"]
        lut_file = context["config"].get("lut_file")
        if lut_file and Path(lut_file).exists():
            vf_parts.insert(0, f"lut3d=file='{lut_file}'")
        vf = ",".join(vf_parts)

        output_path = temp_video_path(".color.mp4")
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
                "aac",
                output_path,
            ]
        )
        ensure_exists(output_path)

        context["color"] = {
            "style": style,
            "lut": self.LUT_BY_STYLE.get(style, "LUT_1"),
            "contrast": contrast,
            "saturation": saturation,
            "gamma": gamma,
            "output_path": output_path,
        }
        return output_path

