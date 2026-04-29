from ai.providers.base import AIProvider
from ai.providers.mock_provider import MockAIProvider
from pipeline.utils.media import (
    ensure_exists,
    run_ffmpeg,
    video_stream_info,
    register_temp_path,
    temp_video_path,
    video_duration_seconds,
)


class AdsStep:
    name = "ads"

    def __init__(self, provider: AIProvider | None = None) -> None:
        self.provider = provider or MockAIProvider()

    @staticmethod
    def _safe_fps(rate_raw: str | None) -> str:
        if not rate_raw:
            return "30"
        try:
            if "/" in rate_raw:
                num, den = rate_raw.split("/", 1)
                num_f = float(num)
                den_f = float(den)
                if den_f <= 0 or num_f <= 0:
                    return "30"
                return f"{num_f / den_f:.3f}"
            value = float(rate_raw)
            if value <= 0:
                return "30"
            return f"{value:.3f}"
        except Exception:
            return "30"

    def run(self, video_path: str, context: dict) -> str:
        if not context["config"].get("ads", True):
            context["ads"] = []
            return video_path

        peaks = context.get("peaks", [])
        ad_slots = []
        for idx in range(len(peaks) - 1):
            gap = peaks[idx + 1]["time"] - peaks[idx]["time"]
            if gap > 10:
                ad_slots.append({"time": peaks[idx]["time"] + gap / 2, "duration": 5})

        ad_payload = self.provider.generate_ad("короткая реклама 5 секунд")
        ad_text = ad_payload.get("text", "Реклама")
        ad_text_escaped = str(ad_text).replace(":", r"\:").replace("'", r"\'")
        if not ad_slots:
            context["ads"] = {"slots": [], "content": ad_payload}
            return video_path

        first_slot = ad_slots[0]
        start = max(float(first_slot["time"]), 0.0)
        duration = max(float(first_slot["duration"]), 1.0)
        total_duration = video_duration_seconds(video_path)
        start = min(start, max(total_duration - 1.0, 0.0))
        tail_start = min(start + duration, total_duration)

        pre_path = temp_video_path(".ads.pre.mp4")
        ad_clip_path = temp_video_path(".ads.clip.mp4")
        post_path = temp_video_path(".ads.post.mp4")
        out_path = temp_video_path(".ads.mp4")
        concat_list = temp_video_path(".ads.txt")
        for p in (pre_path, ad_clip_path, post_path, out_path, concat_list):
            register_temp_path(context, p)

        stream = video_stream_info(video_path)
        width = int(stream.get("width", 1280))
        height = int(stream.get("height", 720))
        fps_raw = self._safe_fps(stream.get("avg_frame_rate") or stream.get("r_frame_rate"))
        codec_profile = [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
        ]

        run_ffmpeg(
            [
                "-i",
                video_path,
                "-t",
                str(start),
                "-r",
                fps_raw,
                *codec_profile,
                pre_path,
            ]
        )
        run_ffmpeg(
            [
                "-f",
                "lavfi",
                "-i",
                f"color=c=black:s={width}x{height}:d={duration}",
                "-f",
                "lavfi",
                "-i",
                f"anullsrc=channel_layout=stereo:sample_rate=44100:d={duration}",
                "-r",
                fps_raw,
                "-vf",
                "drawtext="
                f"text='{ad_text_escaped}':fontcolor=white:fontsize=48:"
                "x=(w-text_w)/2:y=(h-text_h)/2",
                *codec_profile,
                "-shortest",
                ad_clip_path,
            ]
        )
        run_ffmpeg(
            [
                "-i",
                video_path,
                "-ss",
                str(tail_start),
                "-r",
                fps_raw,
                *codec_profile,
                post_path,
            ]
        )

        concat_payload = f"file '{pre_path}'\nfile '{ad_clip_path}'\nfile '{post_path}'\n"
        with open(concat_list, "w", encoding="utf-8") as fh:
            fh.write(concat_payload)

        run_ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                concat_list,
                *codec_profile,
                out_path,
            ]
        )
        ensure_exists(out_path)

        context["ads"] = {"slots": ad_slots, "content": ad_payload, "output_path": out_path}
        context["ad_slots"] = ad_slots
        return out_path

