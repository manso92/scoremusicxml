from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

SUPPORTED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
SUPPORTED_INPUT_SUFFIXES = SUPPORTED_IMAGE_SUFFIXES | {".pdf"}


def preprocess_for_omr(input_path: Path, work_dir: Path, logger: logging.Logger | None = None) -> Path:
    logger = logger or logging.getLogger(__name__)
    suffix = input_path.suffix.lower()

    if suffix == ".pdf":
        logger.info("Skipping raster preprocessing for PDF input: %s", input_path)
        return input_path

    if suffix not in SUPPORTED_IMAGE_SUFFIXES:
        raise ValueError(f"Unsupported input type: {input_path.suffix}")

    work_dir.mkdir(parents=True, exist_ok=True)
    source = cv2.imread(str(input_path), cv2.IMREAD_COLOR)
    if source is None:
        raise ValueError(f"Could not read input image: {input_path}")

    gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
    enhanced = _enhance_contrast(gray)
    binary = _binarize(enhanced)
    deskewed, angle = _deskew(binary)

    output_path = work_dir / f"{input_path.stem}_preprocessed.png"
    if not cv2.imwrite(str(output_path), deskewed):
        raise IOError(f"Could not write preprocessed image: {output_path}")

    logger.info("Preprocessed image saved to %s (deskew angle %.2f)", output_path, angle)
    return output_path


def _enhance_contrast(gray_image: np.ndarray) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    return clahe.apply(gray_image)


def _binarize(gray_image: np.ndarray) -> np.ndarray:
    blurred = cv2.GaussianBlur(gray_image, (3, 3), 0)
    _, thresholded = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresholded


def _deskew(binary_image: np.ndarray) -> tuple[np.ndarray, float]:
    non_white_pixels = np.column_stack(np.where(binary_image < 250))
    if len(non_white_pixels) < 25:
        return binary_image, 0.0

    angle = cv2.minAreaRect(non_white_pixels)[-1]
    if angle < -45:
        angle = 90 + angle
    if abs(angle) > 15:
        angle = 0.0

    height, width = binary_image.shape[:2]
    center = (width // 2, height // 2)
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        binary_image,
        rotation_matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )
    return rotated, angle
