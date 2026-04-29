from pipeline.ads.step import AdsStep
from pipeline.analyze.step import AnalyzeStep
from pipeline.clean.step import CleanStep
from pipeline.color.step import ColorStep
from pipeline.enhance.step import EnhanceStep
from pipeline.metadata.step import MetadataStep
from pipeline.overlay.step import OverlayStep
from pipeline.transitions.step import TransitionsStep
from pipeline.zoom.step import ZoomStep


def build_steps() -> list:
    return [
        AnalyzeStep(),
        EnhanceStep(),
        CleanStep(),
        ColorStep(),
        ZoomStep(),
        TransitionsStep(),
        AdsStep(),
        OverlayStep(),
        MetadataStep(),
    ]

