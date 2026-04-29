from pathlib import Path
from uuid import uuid4

from backend.core.config import get_settings


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        for path in (
            self.settings.storage_root,
            self.settings.input_dir,
            self.settings.temp_dir,
            self.settings.proxy_dir,
            self.settings.timelines_dir,
            self.settings.renders_dir,
            self.settings.output_dir,
        ):
            Path(path).mkdir(parents=True, exist_ok=True)

    def get_input_path(self, filename: str) -> Path:
        return Path(self.settings.input_dir) / filename

    def get_output_path(self, job_id: str) -> Path:
        return Path(self.settings.output_dir) / f"{job_id}.mp4"

    def get_proxy_path(self, job_id: str) -> Path:
        return Path(self.settings.proxy_dir) / f"{job_id}.mp4"

    def get_timeline_path(self, job_id: str) -> Path:
        return Path(self.settings.timelines_dir) / f"{job_id}.json"

    def get_render_path(self, job_id: str) -> Path:
        return Path(self.settings.renders_dir) / f"{job_id}.mp4"

    def create_safe_input_path(self, original_filename: str) -> Path:
        suffix = Path(original_filename).suffix.lower()
        safe_name = f"{uuid4().hex}{suffix}"
        return self.get_input_path(safe_name)

    def is_within_input_dir(self, candidate: str) -> bool:
        candidate_path = Path(candidate).resolve()
        input_root = Path(self.settings.input_dir).resolve()
        try:
            candidate_path.relative_to(input_root)
            return True
        except ValueError:
            return False

