# ABOUTME: Unit tests for vectorisation module
# ABOUTME: Tests PBM writing and potrace wrapper

import shutil
from pathlib import Path

import numpy as np
import pytest

from outline.vectorise import vectorise, write_pbm


@pytest.fixture
def simple_edge_image() -> np.ndarray:
    """Create a simple binary image with a rectangle outline."""
    image = np.zeros((100, 100), dtype=np.uint8)
    # Draw rectangle outline
    image[20:80, 20] = 255  # Left edge
    image[20:80, 79] = 255  # Right edge
    image[20, 20:80] = 255  # Top edge
    image[79, 20:80] = 255  # Bottom edge
    return image


class TestWritePbm:
    """Tests for PBM file writing."""

    def test_write_pbm_creates_valid_file(self, tmp_path: Path) -> None:
        """PBM file is created with valid header."""
        image = np.zeros((50, 100), dtype=np.uint8)
        image[25, :] = 255  # Horizontal line

        pbm_path = tmp_path / "test.pbm"
        write_pbm(image, pbm_path)

        assert pbm_path.exists()

        content = pbm_path.read_bytes()
        header = content[:20].decode("ascii", errors="ignore")
        assert header.startswith("P4\n100 50\n")

    def test_write_pbm_correct_size(self, tmp_path: Path) -> None:
        """PBM file has expected size based on dimensions."""
        width, height = 80, 60
        image = np.zeros((height, width), dtype=np.uint8)

        pbm_path = tmp_path / "test.pbm"
        write_pbm(image, pbm_path)

        content = pbm_path.read_bytes()
        # Header is "P4\n80 60\n" = 10 bytes
        # Data is ceil(80/8) * 60 = 10 * 60 = 600 bytes
        expected_header = f"P4\n{width} {height}\n"
        expected_data_size = ((width + 7) // 8) * height
        assert len(content) == len(expected_header) + expected_data_size


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
class TestVectorise:
    """Tests for potrace vectorisation (requires potrace installed)."""

    def test_vectorise_returns_svg_string(self, simple_edge_image: np.ndarray) -> None:
        """Vectorise returns valid SVG content."""
        result = vectorise(simple_edge_image)

        assert isinstance(result, str)
        assert "<svg" in result
        assert "</svg>" in result

    def test_vectorise_svg_contains_paths(self, simple_edge_image: np.ndarray) -> None:
        """SVG output contains path elements."""
        result = vectorise(simple_edge_image)

        # Should contain at least one path from the rectangle
        assert "<path" in result or "path" in result.lower()

    def test_vectorise_respects_turdsize(self) -> None:
        """Turdsize parameter affects speckle removal."""
        # Create image with small speckles
        image = np.zeros((100, 100), dtype=np.uint8)
        # Large shape
        image[20:80, 20:80] = 255
        # Small speckle (should be removed with high turdsize)
        image[90:92, 90:92] = 255

        svg_low = vectorise(image, turdsize=1)
        svg_high = vectorise(image, turdsize=10)

        # Higher turdsize should produce simpler output
        # (fewer path elements or shorter paths)
        assert len(svg_high) <= len(svg_low)

    def test_vectorise_empty_image_produces_svg(self) -> None:
        """Empty image still produces valid SVG structure."""
        image = np.zeros((100, 100), dtype=np.uint8)
        result = vectorise(image)

        assert "<svg" in result
        assert "</svg>" in result


class TestVectoriseWithoutPotrace:
    """Test error handling when no vectoriser is available."""

    def test_vectorise_raises_when_no_vectoriser(
        self, simple_edge_image: np.ndarray, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Clear error when neither potrace nor vtracer is installed."""
        # Mock shutil.which to return None for all tools
        monkeypatch.setattr(shutil, "which", lambda x: None)

        with pytest.raises(RuntimeError) as exc_info:
            vectorise(simple_edge_image)

        assert "No vectoriser found" in str(exc_info.value)
        assert "brew install potrace" in str(exc_info.value)
