import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


@lru_cache(maxsize=1)
def _timeline_validator() -> Draft202012Validator:
    schema_path = Path(__file__).resolve().parent / "timeline.v3.schema.json"
    with schema_path.open("r", encoding="utf-8") as fh:
        schema = json.load(fh)
    return Draft202012Validator(schema)


def validate_timeline_v3(timeline: dict) -> dict:
    if not isinstance(timeline, dict):
        raise ValueError("Timeline must be an object")
    try:
        _timeline_validator().validate(timeline)
    except ValidationError as exc:
        path = ".".join(str(p) for p in exc.path)
        where = f" at {path}" if path else ""
        raise ValueError(f"Timeline schema validation failed{where}: {exc.message}") from exc

    for idx, clip in enumerate(timeline.get("clips", [])):
        if float(clip["out"]) <= float(clip["in"]):
            raise ValueError(f"Timeline clip at index {idx} has invalid in/out range")

    return timeline
