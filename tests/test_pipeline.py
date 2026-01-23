# ABOUTME: Integration tests for full processing pipeline
# ABOUTME: Tests end-to-end processing from image to SVG

import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from outline.pipeline import process
from outline.postprocess import convert_to_strokes
from outline.presets import get_config


@pytest.fixture
def sample_image(tmp_path: Path) -> Path:
    """Create a sample image with clear features for testing."""
    # Create an image with a circle - will produce clear edges
    size = 200
    arr = np.zeros((size, size), dtype=np.uint8)

    # Draw filled circle
    centre = (size // 2, size // 2)
    radius = 60
    for y in range(size):
        for x in range(size):
            if (x - centre[0]) ** 2 + (y - centre[1]) ** 2 < radius**2:
                arr[y, x] = 255

    img = Image.fromarray(arr, mode="L")
    path = tmp_path / "sample.png"
    img.save(path)
    return path


@pytest.fixture
def output_path(tmp_path: Path) -> Path:
    """Provide output path for SVG."""
    return tmp_path / "output.svg"


class TestConvertToStrokes:
    """Tests for SVG post-processing."""

    def test_convert_to_strokes_adds_stroke_attributes(self) -> None:
        """Stroke attributes are added to paths."""
        svg_input = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">
<path d="M10 10 L90 90" fill="black"/>
</svg>"""

        result = convert_to_strokes(svg_input, stroke_width=2.0)

        assert 'stroke="black"' in result
        assert 'stroke-width="2.0"' in result
        assert 'fill="none"' in result

    def test_convert_to_strokes_invert(self) -> None:
        """Invert option produces white strokes."""
        svg_input = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">
<path d="M10 10 L90 90" fill="black"/>
</svg>"""

        result = convert_to_strokes(svg_input, stroke_width=1.0, invert=True)

        assert 'stroke="white"' in result
        assert 'fill="none"' in result

    def test_convert_to_strokes_preserves_path_data(self) -> None:
        """Path d attribute is preserved."""
        svg_input = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">
<path d="M10 10 L90 90"/>
</svg>"""

        result = convert_to_strokes(svg_input)

        assert "M10 10 L90 90" in result


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
class TestPipeline:
    """Integration tests for full pipeline (requires potrace)."""

    def test_pipeline_creates_svg_file(self, sample_image: Path, output_path: Path) -> None:
        """Pipeline creates output SVG file."""
        process(sample_image, output_path)

        assert output_path.exists()

    def test_pipeline_svg_is_valid(self, sample_image: Path, output_path: Path) -> None:
        """Output is valid SVG."""
        process(sample_image, output_path)

        content = output_path.read_text()
        assert "<svg" in content
        assert "</svg>" in content
        # Should have stroke attributes from post-processing
        assert "stroke" in content

    def test_pipeline_svg_has_paths(self, sample_image: Path, output_path: Path) -> None:
        """Output SVG contains path elements."""
        process(sample_image, output_path)

        content = output_path.read_text()
        assert "<path" in content.lower()

    def test_pipeline_creates_parent_directories(self, sample_image: Path, tmp_path: Path) -> None:
        """Pipeline creates parent directories if needed."""
        nested_output = tmp_path / "nested" / "deep" / "output.svg"

        process(sample_image, nested_output)

        assert nested_output.exists()

    def test_pipeline_verbose_mode(
        self, sample_image: Path, output_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """Verbose mode produces output."""
        process(sample_image, output_path, verbose=True)

        captured = capsys.readouterr()
        assert "Processing" in captured.out
        assert "Preprocessing" in captured.out
        assert "Detecting edges" in captured.out

    def test_pipeline_with_jpg_input(self, tmp_path: Path, output_path: Path) -> None:
        """Pipeline handles JPEG input."""
        # Create JPEG with circle
        size = 100
        arr = np.zeros((size, size), dtype=np.uint8)
        for y in range(size):
            for x in range(size):
                if (x - 50) ** 2 + (y - 50) ** 2 < 30**2:
                    arr[y, x] = 255

        img = Image.fromarray(arr, mode="L")
        jpg_path = tmp_path / "sample.jpg"
        img.save(jpg_path, "JPEG")

        process(jpg_path, output_path)

        assert output_path.exists()
        content = output_path.read_text()
        assert "<svg" in content

    def test_pipeline_with_preset(self, sample_image: Path, output_path: Path) -> None:
        """Pipeline uses preset configuration."""
        config = get_config("photo")
        process(sample_image, output_path, config=config)

        assert output_path.exists()
        content = output_path.read_text()
        assert "<svg" in content

    def test_pipeline_with_custom_config(self, sample_image: Path, output_path: Path) -> None:
        """Pipeline uses custom configuration with overrides."""
        config = get_config("medium", blur=7, despeckle=20)
        process(sample_image, output_path, config=config)

        assert output_path.exists()

    def test_pipeline_invert_option(self, sample_image: Path, output_path: Path) -> None:
        """Pipeline produces inverted output."""
        process(sample_image, output_path, invert=True)

        content = output_path.read_text()
        assert 'stroke="white"' in content

    def test_pipeline_stroke_width_option(self, sample_image: Path, output_path: Path) -> None:
        """Pipeline applies stroke width."""
        process(sample_image, output_path, stroke_width=3.5)

        content = output_path.read_text()
        # stroke-width is scaled by 1/scale_factor (0.1), so 3.5 becomes 35.0
        assert 'stroke-width="35.0"' in content


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
class TestPipelinePresets:
    """Tests for different preset behaviours."""

    @pytest.fixture
    def real_photo(self) -> Path:
        """Return path to a real test photo if available."""
        fixture_path = Path(__file__).parent / "fixtures" / "remy-lamb.jpg"
        if fixture_path.exists():
            return fixture_path
        pytest.skip("Test fixture remy-lamb.jpg not found")

    def test_different_presets_produce_different_output(
        self, real_photo: Path, tmp_path: Path
    ) -> None:
        """Different presets produce measurably different SVG output."""
        outputs = {}
        for preset_name in ["photo", "artwork", "high"]:
            output = tmp_path / f"{preset_name}.svg"
            config = get_config(preset_name)
            process(real_photo, output, config=config)
            outputs[preset_name] = output.read_text()

        # Photo and artwork should differ (different blur, thresholds)
        assert outputs["photo"] != outputs["artwork"]
        # High and photo should differ (different simplification)
        assert outputs["high"] != outputs["photo"]
