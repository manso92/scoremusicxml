from __future__ import annotations

from pathlib import Path

from app.config import AppConfig, get_config_path, get_logs_dir, get_temp_dir, load_config, save_config


def test_config_roundtrip(tmp_path: Path) -> None:
    config = AppConfig(audiveris_path="/tmp/audiveris", last_input_dir="/input", last_output_dir="/output")
    save_config(config, tmp_path)

    loaded = load_config(tmp_path)
    assert loaded == config
    assert get_config_path(tmp_path).exists()


def test_storage_directories_are_created(tmp_path: Path) -> None:
    assert get_logs_dir(tmp_path).exists()
    assert get_temp_dir(tmp_path).exists()
