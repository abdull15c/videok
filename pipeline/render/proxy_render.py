from pipeline.utils.media import ensure_exists, run_ffmpeg


class ProxyRenderer:
    def render(self, input_path: str, proxy_path: str) -> str:
        run_ffmpeg(
            [
                "-i",
                input_path,
                "-vf",
                "scale=960:540:flags=lanczos",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "28",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                proxy_path,
            ]
        )
        ensure_exists(proxy_path)
        return proxy_path
