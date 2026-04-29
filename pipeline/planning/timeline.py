import json

from pipeline.utils.media import video_duration_seconds


class TimelinePlanner:
    VERSION = 3

    def build(
        self,
        *,
        source_path: str,
        proxy_path: str,
        timeline_path: str,
        analysis: dict,
        config: dict,
    ) -> dict:
        duration = video_duration_seconds(source_path)
        scenes = self._normalize_scenes(analysis.get("scenes", []), duration)
        emotion_peaks = analysis.get("peaks", [])

        clips = self._build_clips(source_path=source_path, scenes=scenes, config=config)
        cuts = self._build_cuts(clips)
        highlights = self._build_highlights(emotion_peaks, duration)
        subtitles = self._build_subtitles(highlights)
        crop_keyframes = self._build_crop_keyframes(analysis.get("faces", []))
        chapters = self._build_chapters(clips)
        exports = self._build_exports(config)

        timeline = {
            "version": self.VERSION,
            "schema": "timeline.v3",
            "project": {
                "source": source_path,
                "proxy": proxy_path,
                "duration": duration,
            },
            "analysis": analysis,
            "tracks": {
                "video": [{"id": "v1", "clips": clips}],
                "audio": [{"id": "a1", "clips": cuts}],
                "subtitles": [{"id": "s1", "items": subtitles}],
                "highlights": [{"id": "h1", "items": highlights}],
                "smart_crop": [{"id": "c1", "keyframes": crop_keyframes}],
            },
            "chapters": chapters,
            "cuts": cuts,
            "clips": clips,
            "exports": exports,
            "render_plan": {
                "mode": "single_pass_concat",
                "target_fps": int(config.get("fps", 30)),
                "bitrate": config.get("bitrate", "15M"),
            },
        }
        with open(timeline_path, "w", encoding="utf-8") as fh:
            json.dump(timeline, fh, ensure_ascii=True, indent=2)
        return timeline

    def _normalize_scenes(self, scenes: list[dict], duration: float) -> list[dict]:
        normalized: list[dict] = []
        for scene in scenes:
            start = max(float(scene.get("start", 0.0)), 0.0)
            end = min(float(scene.get("end", start)), duration)
            if end - start >= 0.2:
                normalized.append({"start": round(start, 3), "end": round(end, 3)})
        if not normalized:
            normalized = [{"start": 0.0, "end": round(duration, 3)}]
        return normalized

    def _build_clips(self, *, source_path: str, scenes: list[dict], config: dict) -> list[dict]:
        clips: list[dict] = []
        for idx, scene in enumerate(scenes):
            clips.append(
                {
                    "id": f"clip_{idx + 1}",
                    "source": source_path,
                    "in": scene["start"],
                    "out": scene["end"],
                    "filters": ["clean", "color", "enhance"],
                    "transition_in": "cut" if idx == 0 else "fade",
                    "transition_out": "cut",
                    "speed": 1.0,
                    "config": config,
                }
            )
        return clips

    def _build_cuts(self, clips: list[dict]) -> list[dict]:
        return [
            {
                "id": f"cut_{i + 1}",
                "from": clips[i]["id"],
                "to": clips[i + 1]["id"],
                "type": clips[i + 1].get("transition_in", "cut"),
                "duration": 0.2 if clips[i + 1].get("transition_in") == "fade" else 0.0,
            }
            for i in range(len(clips) - 1)
        ]

    def _build_highlights(self, peaks: list[dict], duration: float) -> list[dict]:
        highlights: list[dict] = []
        for idx, peak in enumerate(peaks[:50]):
            t = min(max(float(peak.get("time", 0.0)), 0.0), duration)
            start = max(t - 1.5, 0.0)
            end = min(t + 1.5, duration)
            highlights.append(
                {
                    "id": f"hl_{idx + 1}",
                    "start": round(start, 3),
                    "end": round(end, 3),
                    "score": round(float(peak.get("score", 0.0)), 3),
                    "reason": str(peak.get("type", "emotion_peak")),
                }
            )
        return highlights

    def _build_subtitles(self, highlights: list[dict]) -> list[dict]:
        subtitles: list[dict] = []
        for idx, item in enumerate(highlights[:20]):
            subtitles.append(
                {
                    "id": f"sub_{idx + 1}",
                    "start": item["start"],
                    "end": item["end"],
                    "text": f"Highlight: {item['reason']}",
                }
            )
        return subtitles

    def _build_crop_keyframes(self, faces: list[dict]) -> list[dict]:
        keyframes: list[dict] = []
        for idx, face in enumerate(faces[:200]):
            keyframes.append(
                {
                    "time": round(float(face.get("time", 0.0)), 3),
                    "bbox": face.get("bbox", [0, 0, 0, 0]),
                    "easing": "linear",
                }
            )
            if idx >= 199:
                break
        return keyframes

    def _build_chapters(self, clips: list[dict]) -> list[dict]:
        chapters: list[dict] = []
        cursor = 0.0
        for idx, clip in enumerate(clips):
            duration = max(float(clip["out"]) - float(clip["in"]), 0.0)
            chapters.append(
                {
                    "id": f"ch_{idx + 1}",
                    "title": f"Scene {idx + 1}",
                    "start": round(cursor, 3),
                    "end": round(cursor + duration, 3),
                }
            )
            cursor += duration
        return chapters

    def _build_exports(self, config: dict) -> list[dict]:
        target = config.get("target_resolution", "1920x1080")
        fps = int(config.get("fps", 30))
        bitrate = config.get("bitrate", "15M")
        return [
            {"profile": "master", "container": "mp4", "resolution": target, "fps": fps, "bitrate": bitrate},
            {"profile": "preview", "container": "mp4", "resolution": "1280x720", "fps": min(fps, 30), "bitrate": "4M"},
        ]
