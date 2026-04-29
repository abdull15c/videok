from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class EnhanceStep:
    name = "enhance"

    def run(self, video_path: str, context: dict) -> str:
        target_resolution = context["config"].get("target_resolution", "1920x1080")
        bitrate = context["config"].get("bitrate", "15M")
        fps = int(context["config"].get("fps", 30))
        width, height = target_resolution.split("x")

        output_path = temp_video_path(".enhance.mp4")
        register_temp_path(context, output_path)
        vf = f"scale={width}:{height}:flags=lanczos,unsharp=5:5:0.8:3:3:0.4"
        run_ffmpeg(
            [
                "-i",
                video_path,
                "-vf",
                vf,
                "-r",
                str(fps),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-b:v",
                bitrate,
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                output_path,
            ]
        )
        ensure_exists(output_path)

        context["enhance"] = {
            "target_resolution": target_resolution,
            "bitrate": bitrate,
            "fps": fps,
            "pipeline": "decode -> upscale -> denoise -> sharpen -> encode",
            "output_path": output_path,
        }
        return output_path

