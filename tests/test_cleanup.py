# ABOUTME: Unit tests for cleanup operations module
# ABOUTME: Tests morphological closing and despeckle functions

import numpy as np

from outline.cleanup import close_gaps, despeckle


class TestCloseGaps:
    """Tests for morphological closing function."""

    def test_close_gaps_zero_kernel_returns_unchanged(self) -> None:
        """Kernel size 0 returns input unchanged."""
        edges = np.array([[0, 255, 0, 255, 0]], dtype=np.uint8)
        result = close_gaps(edges, kernel_size=0)
        np.testing.assert_array_equal(result, edges)

    def test_close_gaps_negative_kernel_returns_unchanged(self) -> None:
        """Negative kernel size returns input unchanged."""
        edges = np.array([[0, 255, 0, 255, 0]], dtype=np.uint8)
        result = close_gaps(edges, kernel_size=-1)
        np.testing.assert_array_equal(result, edges)

    def test_close_gaps_fills_small_gaps(self) -> None:
        """Small gaps in contiguous regions are filled by closing."""
        # Create a shape with a small internal gap
        # Closing (dilation then erosion) fills small holes
        edges = np.zeros((10, 10), dtype=np.uint8)
        # Create a 5x5 block with a 1-pixel hole in centre
        edges[2:7, 2:7] = 255
        edges[4, 4] = 0  # Hole in the middle

        result = close_gaps(edges, kernel_size=3)

        # The internal hole should be filled
        assert result[4, 4] == 255

    def test_close_gaps_preserves_edges(self) -> None:
        """Existing edge pixels are preserved."""
        edges = np.array(
            [
                [0, 255, 0],
                [255, 255, 255],
                [0, 255, 0],
            ],
            dtype=np.uint8,
        )
        result = close_gaps(edges, kernel_size=3)
        # Original edges still present
        assert result[1, 1] == 255
        assert result[0, 1] == 255
        assert result[2, 1] == 255

    def test_close_gaps_output_shape_unchanged(self) -> None:
        """Output has same shape as input."""
        edges = np.zeros((100, 150), dtype=np.uint8)
        result = close_gaps(edges, kernel_size=5)
        assert result.shape == edges.shape


class TestDespeckle:
    """Tests for connected component filtering."""

    def test_despeckle_zero_min_size_returns_unchanged(self) -> None:
        """Min size 0 returns input unchanged."""
        edges = np.array([[255, 0, 0, 0, 255]], dtype=np.uint8)
        result = despeckle(edges, min_size=0)
        np.testing.assert_array_equal(result, edges)

    def test_despeckle_negative_min_size_returns_unchanged(self) -> None:
        """Negative min size returns input unchanged."""
        edges = np.array([[255, 0, 0, 0, 255]], dtype=np.uint8)
        result = despeckle(edges, min_size=-1)
        np.testing.assert_array_equal(result, edges)

    def test_despeckle_removes_small_components(self) -> None:
        """Components smaller than min_size are removed."""
        edges = np.zeros((10, 10), dtype=np.uint8)
        # Small speck (1 pixel)
        edges[2, 2] = 255
        # Larger region (9 pixels)
        edges[5:8, 5:8] = 255

        result = despeckle(edges, min_size=5)

        # Small speck removed
        assert result[2, 2] == 0
        # Large region preserved
        assert result[6, 6] == 255

    def test_despeckle_preserves_large_components(self) -> None:
        """Components >= min_size are preserved."""
        edges = np.zeros((20, 20), dtype=np.uint8)
        # Create a 10x10 square (100 pixels)
        edges[5:15, 5:15] = 255

        result = despeckle(edges, min_size=50)

        # All pixels preserved
        assert np.sum(result[5:15, 5:15] == 255) == 100

    def test_despeckle_handles_multiple_components(self) -> None:
        """Multiple components handled correctly."""
        edges = np.zeros((20, 20), dtype=np.uint8)
        # Small component (4 pixels)
        edges[2:4, 2:4] = 255
        # Medium component (9 pixels)
        edges[2:5, 10:13] = 255
        # Large component (16 pixels)
        edges[10:14, 10:14] = 255

        result = despeckle(edges, min_size=8)

        # Small removed
        assert result[2, 2] == 0
        # Medium preserved (9 >= 8)
        assert result[3, 11] == 255
        # Large preserved
        assert result[12, 12] == 255

    def test_despeckle_boundary_exact_match(self) -> None:
        """Component exactly at min_size is preserved."""
        edges = np.zeros((10, 10), dtype=np.uint8)
        # Exactly 4 pixels
        edges[2:4, 2:4] = 255

        result = despeckle(edges, min_size=4)

        # Should be preserved (4 >= 4)
        assert np.sum(result == 255) == 4

    def test_despeckle_boundary_one_below(self) -> None:
        """Component one below min_size is removed."""
        edges = np.zeros((10, 10), dtype=np.uint8)
        # Exactly 4 pixels
        edges[2:4, 2:4] = 255

        result = despeckle(edges, min_size=5)

        # Should be removed (4 < 5)
        assert np.sum(result == 255) == 0

    def test_despeckle_empty_image(self) -> None:
        """Empty image returns empty image."""
        edges = np.zeros((50, 50), dtype=np.uint8)
        result = despeckle(edges, min_size=10)
        assert np.sum(result) == 0

    def test_despeckle_output_binary(self) -> None:
        """Output contains only 0 and 255 values."""
        edges = np.zeros((20, 20), dtype=np.uint8)
        edges[5:15, 5:15] = 255

        result = despeckle(edges, min_size=10)

        unique = set(np.unique(result))
        assert unique.issubset({0, 255})
