# ABOUTME: Unit tests for edge detection module
# ABOUTME: Tests Canny edge detection on known inputs

import numpy as np

from outline.edge import detect_edges


def test_detect_edges_returns_binary_array() -> None:
    """Edge detection returns array with only 0 and 255 values."""
    # Create a simple greyscale image with a sharp edge
    image = np.zeros((100, 100), dtype=np.uint8)
    image[:, 50:] = 255  # Right half is white

    edges = detect_edges(image)

    unique_values = set(np.unique(edges))
    assert unique_values.issubset({0, 255})


def test_detect_edges_output_same_shape() -> None:
    """Output array has same shape as input."""
    image = np.zeros((100, 150), dtype=np.uint8)
    edges = detect_edges(image)

    assert edges.shape == image.shape


def test_detect_edges_finds_vertical_edge() -> None:
    """Canny detects a clear vertical edge."""
    image = np.zeros((100, 100), dtype=np.uint8)
    image[:, 50:] = 255  # Sharp edge at column 50

    edges = detect_edges(image)

    # Edge should be detected around column 50
    edge_column_sums = np.sum(edges, axis=0)
    max_edge_col = np.argmax(edge_column_sums)
    assert 45 <= max_edge_col <= 55


def test_detect_edges_finds_horizontal_edge() -> None:
    """Canny detects a clear horizontal edge."""
    image = np.zeros((100, 100), dtype=np.uint8)
    image[50:, :] = 255  # Sharp edge at row 50

    edges = detect_edges(image)

    # Edge should be detected around row 50
    edge_row_sums = np.sum(edges, axis=1)
    max_edge_row = np.argmax(edge_row_sums)
    assert 45 <= max_edge_row <= 55


def test_detect_edges_uniform_image_no_edges() -> None:
    """Uniform image produces no edges."""
    image = np.full((100, 100), 128, dtype=np.uint8)

    edges = detect_edges(image)

    assert np.sum(edges) == 0


def test_detect_edges_respects_thresholds() -> None:
    """Higher thresholds detect fewer edges."""
    # Create gradient image
    image = np.zeros((100, 100), dtype=np.uint8)
    for i in range(100):
        image[:, i] = int(i * 255 / 99)

    edges_low = detect_edges(image, low=10, high=30)
    edges_high = detect_edges(image, low=100, high=200)

    # Lower thresholds should detect more edges
    assert np.sum(edges_low) >= np.sum(edges_high)


def test_detect_edges_detects_circle() -> None:
    """Edge detection finds circular shape."""
    image = np.zeros((100, 100), dtype=np.uint8)

    # Draw a filled circle
    centre = (50, 50)
    radius = 30
    for y in range(100):
        for x in range(100):
            if (x - centre[0]) ** 2 + (y - centre[1]) ** 2 < radius**2:
                image[y, x] = 255

    edges = detect_edges(image)

    # Should have edges approximately at circle boundary
    assert np.sum(edges) > 0
    # Edge pixels should be roughly in a ring around centre
    edge_coords = np.where(edges > 0)
    distances = np.sqrt((edge_coords[0] - 50) ** 2 + (edge_coords[1] - 50) ** 2)
    mean_distance = np.mean(distances)
    assert 25 <= mean_distance <= 35
