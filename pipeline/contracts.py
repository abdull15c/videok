from typing import Protocol


class PipelineStep(Protocol):
    name: str

    def run(self, video_path: str, context: dict) -> str:
        ...

