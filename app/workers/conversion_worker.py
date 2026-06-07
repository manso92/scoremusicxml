from __future__ import annotations

import logging
import shutil
import traceback
import uuid
from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from app.config import AppConfig, get_temp_dir
from app.services.audiveris_runner import AudiverisExecutionError, run_audiveris
from app.services.image_preprocess import preprocess_for_omr
from app.services.musicxml_validator import validate_musicxml


class ConversionWorker(QObject):
    progress_changed = Signal(int)
    status_changed = Signal(str)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, input_path: Path, output_path: Path, config: AppConfig):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.config = config
        self.logger = logging.getLogger(__name__)

    @Slot()
    def run(self) -> None:
        session_dir = get_temp_dir() / uuid.uuid4().hex
        session_dir.mkdir(parents=True, exist_ok=True)
        preprocessing_dir = session_dir / "preprocessed"
        audiveris_output_dir = session_dir / "audiveris-output"

        try:
            self._update(5, "Preparing conversion...")
            if not self.config.audiveris_path:
                raise ValueError("Configure the Audiveris executable path before converting.")

            self._update(20, "Preprocessing image...")
            prepared_input = preprocess_for_omr(self.input_path, preprocessing_dir, self.logger)

            self._update(55, "Running Audiveris OMR...")
            result = run_audiveris(Path(self.config.audiveris_path), prepared_input, audiveris_output_dir, self.logger)

            self._update(80, "Validating generated MusicXML...")
            is_valid, validation_message = validate_musicxml(result.output_musicxml)
            if not is_valid:
                raise ValueError(validation_message)

            final_output = self._normalize_output_path(self.output_path, result.output_musicxml)
            final_output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(result.output_musicxml, final_output)

            self._update(100, f"Conversion completed: {final_output}")
            self.finished.emit(str(final_output))
        except (AudiverisExecutionError, FileNotFoundError, ValueError, OSError) as exc:
            self.logger.exception("Conversion failed")
            self.failed.emit(str(exc))
        except Exception as exc:
            self.logger.error("Unexpected conversion failure: %s", traceback.format_exc())
            self.failed.emit(f"Unexpected error: {exc}")
        finally:
            shutil.rmtree(session_dir, ignore_errors=True)

    def _normalize_output_path(self, desired_path: Path, generated_path: Path) -> Path:
        if desired_path.suffix.lower() in {".musicxml", ".xml", ".mxl"}:
            return desired_path
        return desired_path.with_suffix(generated_path.suffix or ".musicxml")

    def _update(self, progress: int, status: str) -> None:
        self.progress_changed.emit(progress)
        self.status_changed.emit(status)
