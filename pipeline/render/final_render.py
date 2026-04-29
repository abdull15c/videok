from pipeline.render.ffmpeg_graph import build_filter_graph
from pipeline.planning.validation import validate_timeline_v3
from pipeline.utils.media import ensure_exists, ffprobe_json, run_ffmpeg


class FinalRenderer:
    def render(self, timeline: dict, render_path: str) -> str:
        validate_timeline_v3(timeline)
        clips = timeline.get("clips", [])
        if not clips:
            raise RuntimeError("Timeline does not contain clips")
        clip = clips[0]
        config = clip.get("config", {})
        source = timeline.get("project", {}).get("source", clip["source"])
        fps = int(config.get("fps", 30))
        bitrate = config.get("bitrate", "15M")
        vf = build_filter_graph(config)
        has_audio = self._has_audio_stream(source)

        cmd = ["-i", source]
        if len(clips) == 1:
            cmd.extend(["-vf", vf])
        else:
            cmd.extend(self._multi_clip_filter(clips, vf, has_audio))
        cmd.extend(
            [
                "-r",
                str(fps),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-b:v",
                bitrate,
            ]
        )
        if has_audio:
            cmd.extend(["-c:a", "aac"])
        else:
            cmd.append("-an")

        overlay_text = config.get("overlay_text")
        if overlay_text:
            txt = str(overlay_text).replace(":", r"\:").replace("'", r"\'")
            overlay_filter = (
                "drawtext="
                f"text='{txt}':fontcolor=white:fontsize=32:"
                "box=1:boxcolor=black@0.4:boxborderw=8:"
                "x=(w-text_w)-20:y=(h-text_h)-20"
            )
            if "-vf" in cmd:
                cmd[cmd.index("-vf") + 1] = cmd[cmd.index("-vf") + 1] + "," + overlay_filter

        profile = config.get("metadata_profile", "iphone")
        meta = {
            "iphone": {"make": "Apple", "model": "iPhone 14"},
            "samsung": {"make": "Samsung", "model": "Galaxy S24"},
        }.get(profile, {"make": "Apple", "model": "iPhone 14"})
        cmd.extend(["-metadata", f"make={meta['make']}", "-metadata", f"model={meta['model']}"])
        cmd.append(render_path)

        run_ffmpeg(cmd)
        ensure_exists(render_path)
        return render_path

    def _has_audio_stream(self, source_path: str) -> bool:
        probe = ffprobe_json(source_path)
        return any(stream.get("codec_type") == "audio" for stream in probe.get("streams", []))

    def _multi_clip_filter(self, clips: list[dict], vf: str, has_audio: bool) -> list[str]:
        parts: list[str] = []
        v_labels: list[str] = []
        a_labels: list[str] = []
        for idx, clip in enumerate(clips):
            start = float(clip.get("in", 0.0))
            end = float(clip.get("out", start))
            parts.append(
                f"[0:v]trim=start={start}:end={end},setpts=PTS-STARTPTS,{vf}[v{idx}]"
            )
            v_labels.append(f"[v{idx}]")
            if has_audio:
                parts.append(f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{idx}]")
                a_labels.append(f"[a{idx}]")
        if has_audio:
            parts.append(f"{''.join(v_labels)}{''.join(a_labels)}concat=n={len(clips)}:v=1:a=1[vout][aout]")
            return ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", "[aout]"]
        parts.append(f"{''.join(v_labels)}concat=n={len(clips)}:v=1:a=0[vout]")
        return ["-filter_complex", ";".join(parts), "-map", "[vout]"]
