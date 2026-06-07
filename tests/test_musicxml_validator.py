from __future__ import annotations

from pathlib import Path

from music21 import note, stream

from app.services.musicxml_validator import validate_musicxml


def test_validate_musicxml_accepts_valid_file(tmp_path: Path) -> None:
    score = stream.Score()
    part = stream.Part()
    part.append(note.Note("C4", quarterLength=4.0))
    score.append(part)

    output_path = tmp_path / "valid.musicxml"
    score.write("musicxml", fp=output_path)

    is_valid, message = validate_musicxml(output_path)
    assert is_valid is True
    assert "successfully" in message.lower()


def test_validate_musicxml_rejects_invalid_file(tmp_path: Path) -> None:
    output_path = tmp_path / "invalid.musicxml"
    output_path.write_text("<not-musicxml>", encoding="utf-8")

    is_valid, message = validate_musicxml(output_path)
    assert is_valid is False
    assert "failed" in message.lower()
