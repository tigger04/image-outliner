# ABOUTME: Cleanup operations for edge detection output
# ABOUTME: Removes noise and closes gaps in detected edges

import cv2
import numpy as np


def close_gaps(edges: np.ndarray, kernel_size: int) -> np.ndarray:
    """Apply morphological closing to connect nearby edges.

    Closing fills small gaps between edge segments, useful for
    images where edges are broken or discontinuous.

    Args:
        edges: Binary edge image (0 or 255)
        kernel_size: Size of elliptical kernel (0 = no closing)

    Returns:
        Edge image with gaps closed
    """
    if kernel_size <= 0:
        return edges

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    return cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)


def despeckle(edges: np.ndarray, min_size: int) -> np.ndarray:
    """Remove connected components smaller than min_size pixels.

    Useful for removing noise and isolated specks from edge detection
    output while preserving larger features.

    Args:
        edges: Binary edge image (0 or 255)
        min_size: Minimum component area in pixels (0 = no despeckle)

    Returns:
        Edge image with small components removed
    """
    if min_size <= 0:
        return edges

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(edges, connectivity=8)

    result = np.zeros_like(edges)
    for i in range(1, num_labels):  # Skip background (label 0)
        if stats[i, cv2.CC_STAT_AREA] >= min_size:
            result[labels == i] = 255

    return result
