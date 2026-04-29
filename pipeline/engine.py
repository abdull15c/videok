from pipeline.contracts import PipelineStep


class Pipeline:
    def __init__(self, steps: list[PipelineStep]) -> None:
        self.steps = steps

    def run(self, video: str, context: dict) -> str:
        current_video = video
        for step in self.steps:
            current_video = step.run(current_video, context)
        return current_video

