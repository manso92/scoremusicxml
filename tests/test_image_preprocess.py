from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.services.image_preprocess import preprocess_for_omr


def test_preprocess_for_omr_creates_output_file(tmp_path: Path) -> None:
    image = np.full((240, 640, 3), 255, dtype=np.uint8)
    for offset in range(30, 200, 40):
        cv2.line(image, (40, offset), (600, offset + 6), (0, 0, 0), 2)

    input_path = tmp_path / "score.png"
    assert cv2.imwrite(str(input_path), image)

    output_path = preprocess_for_omr(input_path, tmp_path / "work")
    processed = cv2.imread(str(output_path), cv2.IMREAD_GRAYSCALE)

    assert output_path.exists()
    assert processed is not None
    assert processed.shape == (240, 640)
