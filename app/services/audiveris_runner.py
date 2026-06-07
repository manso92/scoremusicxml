from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path


class AudiverisExecutionError(RuntimeError):
    """Raised when the Audiveris CLI fails."""


@dataclass(slots=True)
class AudiverisResult:
    output_musicxml: Path
    command: list[str]
    stdout: str
    stderr: str


def run_audiveris(
    audiveris_executable: Path,
    input_path: Path,
    output_dir: Path,
    logger: logging.Logger | None = None,
    timeout_seconds: int = 900,
) -> AudiverisResult:
    logger = logger or logging.getLogger(__name__)

    if not audiveris_executable.exists():
        raise FileNotFoundError(f"Audiveris executable not found: {audiveris_executable}")

    output_dir.mkdir(parents=True, exist_ok=True)
    command = [
        str(audiveris_executable),
        "-batch",
        "-export",
        "-output",
        str(output_dir),
        str(input_path),
    ]

    logger.info("Executing Audiveris: %s", " ".join(command))

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )

    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip() or "Unknown Audiveris error"
        raise AudiverisExecutionError(message)

    output_musicxml = find_musicxml_output(output_dir)
    if output_musicxml is None:
        raise AudiverisExecutionError(
            "Audiveris finished without generating a MusicXML-compatible output file."
        )

    logger.info("Audiveris output detected at %s", output_musicxml)
    return AudiverisResult(
        output_musicxml=output_musicxml,
        command=command,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def find_musicxml_output(output_dir: Path) -> Path | None:
    candidates: list[Path] = []
    for pattern in ("*.musicxml", "*.xml", "*.mxl"):
        candidates.extend(output_dir.rglob(pattern))

    if not candidates:
        return None

    return sorted(candidates, key=lambda item: item.stat().st_mtime, reverse=True)[0]
