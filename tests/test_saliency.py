# ABOUTME: Tests for saliency detection and subject isolation
# ABOUTME: Validates compute_saliency_mask, suppress_background, isolate_subject

import numpy as np
import pytest

from outline.saliency import compute_saliency_mask, isolate_subject, suppress_background


class TestComputeSaliencyMask:
    """Tests for compute_saliency_mask function."""

    def test_returns_same_shape_as_input(self) -> None:
        """Saliency mask has same dimensions as input."""
        image = np.random.randint(0, 256, (100, 150), dtype=np.uint8)
        mask = compute_saliency_mask(image)
        assert mask.shape == image.shape

    def test_returns_uint8_array(self) -> None:
        """Saliency mask is uint8 type."""
        image = np.zeros((50, 50), dtype=np.uint8)
        mask = compute_saliency_mask(image)
        assert mask.dtype == np.uint8

    def test_mask_values_in_valid_range(self) -> None:
        """Saliency values are in 0-255 range."""
        image = np.random.randint(0, 256, (100, 100), dtype=np.uint8)
        mask = compute_saliency_mask(image)
        assert mask.min() >= 0
        assert mask.max() <= 255

    def test_uniform_image_produces_low_saliency(self) -> None:
        """Uniform image has low saliency variance."""
        image = np.ones((100, 100), dtype=np.uint8) * 128
        mask = compute_saliency_mask(image)
        # Uniform images should have low variance in saliency
        assert mask.std() < 50

    def test_high_contrast_region_has_higher_saliency(self) -> None:
        """High contrast areas should have higher saliency."""
        image = np.ones((100, 100), dtype=np.uint8) * 50
        # Add a bright square in the center
        image[40:60, 40:60] = 200
        mask = compute_saliency_mask(image)
        # Center region should have higher average saliency than corners
        center_saliency = mask[40:60, 40:60].mean()
        corner_saliency = mask[0:20, 0:20].mean()
        assert center_saliency > corner_saliency


class TestSuppressBackground:
    """Tests for suppress_background function."""

    def test_returns_same_shape_as_input(self) -> None:
        """Output has same dimensions as input."""
        image = np.random.randint(0, 256, (100, 100), dtype=np.uint8)
        mask = np.ones((100, 100), dtype=np.uint8) * 128
        result = suppress_background(image, mask)
        assert result.shape == image.shape

    def test_returns_uint8_array(self) -> None:
        """Output is uint8 type."""
        image = np.zeros((50, 50), dtype=np.uint8)
        mask = np.ones((50, 50), dtype=np.uint8) * 255
        result = suppress_background(image, mask)
        assert result.dtype == np.uint8

    def test_high_saliency_preserves_original(self) -> None:
        """Areas with high saliency retain original pixel values."""
        image = np.random.randint(100, 200, (50, 50), dtype=np.uint8)
        # High saliency everywhere
        mask = np.ones((50, 50), dtype=np.uint8) * 255
        result = suppress_background(image, mask, threshold=0.0)
        # Result should be very similar to original
        diff = np.abs(result.astype(int) - image.astype(int))
        assert diff.mean() < 5

    def test_low_saliency_applies_blur(self) -> None:
        """Areas with low saliency get blurred."""
        # Create image with sharp edges
        image = np.zeros((50, 50), dtype=np.uint8)
        image[20:30, 20:30] = 255
        # Low saliency everywhere
        mask = np.zeros((50, 50), dtype=np.uint8)
        result = suppress_background(image, mask, threshold=0.1)
        # Edge sharpness should be reduced
        original_edge = np.abs(np.diff(image[25, :].astype(int))).max()
        result_edge = np.abs(np.diff(result[25, :].astype(int))).max()
        assert result_edge < original_edge


class TestIsolateSubject:
    """Tests for isolate_subject function."""

    def test_returns_same_shape_as_input(self) -> None:
        """Output has same dimensions as input."""
        image = np.random.randint(0, 256, (100, 100), dtype=np.uint8)
        result = isolate_subject(image)
        assert result.shape == image.shape

    def test_returns_uint8_array(self) -> None:
        """Output is uint8 type."""
        image = np.zeros((50, 50), dtype=np.uint8)
        result = isolate_subject(image)
        assert result.dtype == np.uint8

    def test_preserves_high_contrast_subject(self) -> None:
        """High contrast subjects are preserved better than background."""
        # Create image with subject on uniform background
        image = np.ones((100, 100), dtype=np.uint8) * 100
        # Add a distinct subject
        image[30:70, 30:70] = 200
        result = isolate_subject(image)
        # Subject region should retain more contrast
        subject_variance = result[30:70, 30:70].std()
        assert subject_variance > 0
