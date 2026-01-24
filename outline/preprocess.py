# ABOUTME: Image preprocessing - greyscale conversion, blur, normalisation
# ABOUTME: Prepares images for edge detection

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from outline.saliency import isolate_subject


def preprocess(
    image_path: Path,
    blur_radius: int = 3,
    enhance_contrast: bool = False,
    denoise: bool = False,
    isolate_subject_flag: bool = False,
) -> np.ndarray:
    """Load image, convert to greyscale, apply preprocessing.

    Args:
        image_path: Path to input image file
        blur_radius: Gaussian blur kernel size (must be odd, default 3)
        enhance_contrast: Apply CLAHE for local contrast enhancement (default False)
        denoise: Apply bilateral filter to reduce texture noise (default False)
        isolate_subject_flag: Apply saliency-guided background suppression (default False)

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

    # Apply saliency-guided subject isolation for photos
    # Suppresses background noise while preserving subject edges
    if isolate_subject_flag:
        arr = isolate_subject(arr)

    # Apply CLAHE for local contrast enhancement
    # Helps with low-contrast regions that would otherwise produce no edges
    if enhance_contrast:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        arr = clahe.apply(arr)

    # Apply bilateral filter to reduce texture noise while preserving edges
    # Helps with busy patterns (fabric, grass, etc.) that create too many edges
    if denoise:
        arr = cv2.bilateralFilter(arr, d=9, sigmaColor=75, sigmaSpace=75)

    # Ensure blur_radius is odd (required by GaussianBlur)
    if blur_radius % 2 == 0:
        blur_radius += 1

    if blur_radius > 1:
        blurred = cv2.GaussianBlur(arr, (blur_radius, blur_radius), 0)
        return blurred

    return arr
