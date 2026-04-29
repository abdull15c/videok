from pipeline.analyze.step import AnalyzeStep


class VideoAnalyzer:
    def __init__(self) -> None:
        self.step = AnalyzeStep(scene_threshold=0.3, peak_threshold=0.8)

    def run(self, proxy_video_path: str, context: dict) -> dict:
        self.step.run(proxy_video_path, context)
        return {
            "scenes": context.get("scenes", []),
            "faces": context.get("faces", []),
            "emotions": context.get("emotions", []),
            "peaks": context.get("peaks", []),
        }
