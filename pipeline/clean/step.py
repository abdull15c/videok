from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class CleanStep:
    name = "clean"

    def run(self, video_path: str, context: dict) -> str:
        output_path = temp_video_path(".clean.mp4")
        register_temp_path(context, output_path)
        stabilization = bool(context["config"].get("stabilization", False))
        vf_parts = ["hqdn3d=1.5:1.5:6:6"]
        if stabilization:
            vf_parts.append("deshake=rx=32:ry=32:edge=mirror")
        vf = ",".join(vf_parts)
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

        context["clean"] = {
            "drop_corrupt_frames": True,
            "stabilization": stabilization,
            "denoise": True,
            "output_path": output_path,
        }
        return output_path

