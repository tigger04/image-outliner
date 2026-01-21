# ABOUTME: Image preprocessing - greyscale conversion, blur, normalisation
# ABOUTME: Prepares images for edge detection

from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def preprocess(image_path: Path, blur_radius: int = 3) -> np.ndarray:
    """Load image, convert to greyscale, apply Gaussian blur.

    Args:
        image_path: Path to input image file
        blur_radius: Gaussian blur kernel size (must be odd, default 3)

    Returns:
        Greyscale numpy array (uint8, single channel)

    Raises:
        FileNotFoundError: If image file does not exist
        ValueError: If image cannot be loaded
    """
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    img = Image.open(image_path).convert("L")
    arr = np.array(img, dtype=np.uint8)

    # Ensure blur_radius is odd (required by GaussianBlur)
    if blur_radius % 2 == 0:
        blur_radius += 1

    if blur_radius > 1:
        blurred = cv2.GaussianBlur(arr, (blur_radius, blur_radius), 0)
        return blurred

    return arr
