from __future__ import annotations

from pathlib import Path

from music21 import converter


def validate_musicxml(musicxml_path: Path) -> tuple[bool, str]:
    try:
        converter.parse(str(musicxml_path))
    except Exception as exc:
        return False, f"MusicXML validation failed: {exc}"

    return True, "MusicXML validated successfully."
