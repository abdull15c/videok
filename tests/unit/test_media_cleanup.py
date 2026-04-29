from pathlib import Path

from pipeline.utils.media import cleanup_temp_files


def test_cleanup_temp_files_respects_keep(tmp_path):
    remove_me = tmp_path / "a.tmp"
    keep_me = tmp_path / "b.tmp"
    remove_me.write_text("x", encoding="utf-8")
    keep_me.write_text("y", encoding="utf-8")

    context = {"artifacts": {"temp_files": [str(remove_me), str(keep_me)]}}
    cleanup_temp_files(context, keep={str(keep_me)})

    assert not Path(remove_me).exists()
    assert Path(keep_me).exists()
