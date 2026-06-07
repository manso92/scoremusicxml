from __future__ import annotations

import json
import logging
import os
import sys
from dataclasses import asdict, dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path

APP_DIR_NAME = "score-to-musicxml"


@dataclass(slots=True)
class AppConfig:
    audiveris_path: str | None = None
    last_input_dir: str | None = None
    last_output_dir: str | None = None


def get_storage_dir(base_dir: Path | None = None) -> Path:
    if base_dir is not None:
        storage_dir = Path(base_dir)
    elif sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        storage_dir = root / "ScoreToMusicXML"
    elif sys.platform == "darwin":
        storage_dir = Path.home() / "Library" / "Application Support" / "ScoreToMusicXML"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        storage_dir = root / APP_DIR_NAME

    storage_dir.mkdir(parents=True, exist_ok=True)
    return storage_dir


def get_logs_dir(base_dir: Path | None = None) -> Path:
    logs_dir = get_storage_dir(base_dir) / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    return logs_dir


def get_temp_dir(base_dir: Path | None = None) -> Path:
    temp_dir = get_storage_dir(base_dir) / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    return temp_dir


def get_config_path(base_dir: Path | None = None) -> Path:
    return get_storage_dir(base_dir) / "config.json"


def load_config(base_dir: Path | None = None) -> AppConfig:
    config_path = get_config_path(base_dir)
    if not config_path.exists():
        return AppConfig()

    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return AppConfig(**data)


def save_config(config: AppConfig, base_dir: Path | None = None) -> Path:
    config_path = get_config_path(base_dir)
    with config_path.open("w", encoding="utf-8") as handle:
        json.dump(asdict(config), handle, indent=2)
    return config_path


def setup_logging(base_dir: Path | None = None) -> Path:
    logs_dir = get_logs_dir(base_dir)
    log_path = logs_dir / "app.log"

    root_logger = logging.getLogger()
    if any(isinstance(handler, RotatingFileHandler) for handler in root_logger.handlers):
        return log_path

    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root_logger.addHandler(stream_handler)
    return log_path
