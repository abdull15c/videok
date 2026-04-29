from pathlib import Path

from backend.services.storage_service import StorageService


def test_safe_input_path_drops_user_filename():
    storage = StorageService()
    generated = storage.create_safe_input_path("../../etc/passwd.mp4")
    assert generated.parent == Path(storage.settings.input_dir)
    assert ".." not in generated.name
    assert generated.suffix == ".mp4"


def test_is_within_input_dir_validation():
    storage = StorageService()
    valid = storage.get_input_path("video.mp4")
    invalid = "/etc/hosts"
    assert storage.is_within_input_dir(str(valid)) is True
    assert storage.is_within_input_dir(invalid) is False
