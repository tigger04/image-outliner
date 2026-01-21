# ABOUTME: Unit tests for image preprocessing module
# ABOUTME: Tests greyscale conversion and blur operations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from outline.preprocess import preprocess


@pytest.fixture
def sample_rgb_image(tmp_path: Path) -> Path:
    """Create a sample RGB image for testing."""
    img = Image.new("RGB", (100, 100), color=(255, 128, 64))
    path = tmp_path / "sample.png"
    img.save(path)
    return path


@pytest.fixture
def sample_gradient_image(tmp_path: Path) -> Path:
    """Create a gradient image for blur testing."""
    arr = np.zeros((100, 100), dtype=np.uint8)
    # Create vertical gradient
    for i in range(100):
        arr[i, :] = int(i * 255 / 99)
    img = Image.fromarray(arr, mode="L")
    path = tmp_path / "gradient.png"
    img.save(path)
    return path


def test_preprocess_returns_single_channel_array(sample_rgb_image: Path) -> None:
    """Preprocessing converts RGB to single-channel greyscale."""
    result = preprocess(sample_rgb_image, blur_radius=1)

    assert isinstance(result, np.ndarray)
    assert result.ndim == 2
    assert result.dtype == np.uint8


def test_preprocess_output_dimensions_match_input(sample_rgb_image: Path) -> None:
    """Output array has same dimensions as input image."""
    result = preprocess(sample_rgb_image, blur_radius=1)

    assert result.shape == (100, 100)


def test_preprocess_applies_blur(sample_gradient_image: Path) -> None:
    """Blur smooths sharp transitions."""
    no_blur = preprocess(sample_gradient_image, blur_radius=1)
    with_blur = preprocess(sample_gradient_image, blur_radius=5)

    # Test that arrays are different (blur was applied)
    assert not np.array_equal(no_blur, with_blur)


def test_preprocess_handles_even_blur_radius(sample_rgb_image: Path) -> None:
    """Even blur radius is converted to odd (GaussianBlur requirement)."""
    # Should not raise - even radius should be adjusted internally
    result = preprocess(sample_rgb_image, blur_radius=4)
    assert result is not None


def test_preprocess_missing_file_raises_error(tmp_path: Path) -> None:
    """Missing file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        preprocess(tmp_path / "nonexistent.png")


def test_preprocess_greyscale_conversion(sample_rgb_image: Path) -> None:
    """RGB values are converted to greyscale."""
    result = preprocess(sample_rgb_image, blur_radius=1)

    # Original was RGB(255, 128, 64), greyscale should be ~170-180
    # (standard luminosity formula: 0.299*R + 0.587*G + 0.114*B)
    mean_value = np.mean(result)
    assert 150 < mean_value < 200
