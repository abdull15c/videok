from pipeline.utils.media import ensure_exists, register_temp_path, run_ffmpeg, temp_video_path


class MetadataStep:
    name = "metadata"

    def run(self, video_path: str, context: dict) -> str:
        profile = context["config"].get("metadata_profile", "iphone")
        profile_map = {
            "iphone": {"make": "Apple", "model": "iPhone 14"},
            "samsung": {"make": "Samsung", "model": "Galaxy S24"},
        }
        metadata = profile_map.get(profile, profile_map["iphone"])
        output_path = temp_video_path(".meta.mp4")
        register_temp_path(context, output_path)
        run_ffmpeg(
            [
                "-i",
                video_path,
                "-c",
                "copy",
                "-metadata",
                f"make={metadata['make']}",
                "-metadata",
                f"model={metadata['model']}",
                output_path,
            ]
        )
        ensure_exists(output_path)
        context["metadata"] = {**metadata, "output_path": output_path}
        return output_path

