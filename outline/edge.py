# ABOUTME: Edge detection using Canny algorithm
# ABOUTME: Converts greyscale image to binary edge map

import cv2
import numpy as np


def detect_edges(image: np.ndarray, low: int = 50, high: int = 150) -> np.ndarray:
    """Apply Canny edge detection to greyscale image.

    Args:
        image: Greyscale numpy array (uint8, single channel)
        low: Canny low threshold (default 50)
        high: Canny high threshold (default 150)

    Returns:
        Binary numpy array with edges (0 or 255)
    """
    edges = cv2.Canny(image, low, high)
    return edges
