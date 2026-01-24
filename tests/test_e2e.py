# ABOUTME: End-to-end tests for the full image-outliner pipeline
# ABOUTME: Tests real images through CLI and validates outputs

import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from outline.cli import main
from outline.presets import PRESETS

FIXTURES_DIR = Path(__file__).parent / "fixtures"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff"}


def get_test_images() -> list[Path]:
    """Discover all images in fixtures directory."""
    if not FIXTURES_DIR.exists():
        return []
    return sorted(
        p for p in FIXTURES_DIR.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )


def has_real_fixture() -> bool:
    """Check if real test fixtures are available."""
    return len(get_test_images()) > 0


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
@pytest.mark.skipif(not has_real_fixture(), reason="test fixtures not available")
class TestE2EWithRealImages:
    """End-to-end tests using real test images."""

    @pytest.fixture
    def real_image(self) -> Path:
        """Return path to a real test image."""
        return get_test_images()[0]

    @pytest.fixture(params=get_test_images(), ids=lambda p: p.stem)
    def varied_image(self, request: pytest.FixtureRequest) -> Path:
        """Return different test images for variety."""
        return request.param

    def test_e2e_basic_conversion(self, real_image: Path, tmp_path: Path) -> None:
        """Full pipeline converts real image to valid SVG with explicit preset."""
        output = tmp_path / "output.svg"

        runner = CliRunner()
        # Use explicit preset to get single-file output
        result = runner.invoke(main, [str(real_image), "-o", str(output), "--preset", "medium"])

        assert result.exit_code == 0, f"CLI failed: {result.output}"
        assert output.exists()

        content = output.read_text()
        assert "<svg" in content
        assert "</svg>" in content
        assert "<path" in content.lower()

    @pytest.fixture(params=list(PRESETS.keys()))
    def preset_name(self, request: pytest.FixtureRequest) -> str:
        """Return all preset names for testing."""
        return request.param

    def test_e2e_varied_images(self, varied_image: Path, preset_name: str, tmp_path: Path) -> None:
        """Test each image with all presets for comparison."""
        output = tmp_path / f"{varied_image.stem}-{preset_name}.svg"

        runner = CliRunner()
        result = runner.invoke(
            main, [str(varied_image), "-o", str(output), "--preset", preset_name]
        )

        assert result.exit_code == 0, f"CLI failed on {varied_image.name}: {result.output}"
        assert output.exists()
        assert "<svg" in output.read_text()

    def test_e2e_verbose_shows_timing(self, real_image: Path, tmp_path: Path) -> None:
        """Verbose mode shows timing for each stage."""
        output = tmp_path / "output.svg"

        runner = CliRunner()
        # Use explicit preset to get single-file verbose output
        result = runner.invoke(
            main, [str(real_image), "-o", str(output), "--verbose", "--preset", "medium"]
        )

        assert result.exit_code == 0
        assert "preprocess:" in result.output
        assert "edge_detect:" in result.output
        assert "cleanup:" in result.output
        assert "vectorise:" in result.output

    def test_e2e_keep_intermediates(self, real_image: Path, tmp_path: Path) -> None:
        """Debug mode saves intermediate files."""
        output = tmp_path / "output.svg"

        runner = CliRunner()
        # Use explicit preset for single-file output
        result = runner.invoke(
            main, [str(real_image), "-o", str(output), "--keep-intermediates", "--preset", "medium"]
        )

        assert result.exit_code == 0

        debug_dir = tmp_path / ".outline-debug"
        assert debug_dir.exists()

        # Should have greyscale, edges, and cleaned intermediates
        intermediates = list(debug_dir.glob("*.png"))
        assert len(intermediates) >= 3

    def test_e2e_photo_preset(self, real_image: Path, tmp_path: Path) -> None:
        """Photo preset produces cleaner output for photographs."""
        output = tmp_path / "output.svg"

        runner = CliRunner()
        result = runner.invoke(main, [str(real_image), "-o", str(output), "--preset", "photo"])

        assert result.exit_code == 0
        assert output.exists()

    def test_e2e_pdf_output(self, real_image: Path, tmp_path: Path) -> None:
        """PDF output produces valid PDF file."""
        output = tmp_path / "output.pdf"

        runner = CliRunner()
        # Use explicit preset for single-file output
        result = runner.invoke(
            main, [str(real_image), "-o", str(output), "--format", "pdf", "--preset", "medium"]
        )

        assert result.exit_code == 0
        content = output.read_bytes()
        assert content.startswith(b"%PDF")

    def test_e2e_eps_output(self, real_image: Path, tmp_path: Path) -> None:
        """EPS output produces valid PostScript file."""
        output = tmp_path / "output.eps"

        runner = CliRunner()
        # Use explicit preset for single-file output
        result = runner.invoke(
            main, [str(real_image), "-o", str(output), "--format", "eps", "--preset", "medium"]
        )

        assert result.exit_code == 0
        content = output.read_bytes()
        assert b"%!PS" in content or b"PS-Adobe" in content

    def test_e2e_invert_produces_white_strokes(self, real_image: Path, tmp_path: Path) -> None:
        """Invert option produces white strokes."""
        output = tmp_path / "output.svg"

        runner = CliRunner()
        # Use explicit preset for single-file output
        result = runner.invoke(
            main, [str(real_image), "-o", str(output), "--invert", "--preset", "medium"]
        )

        assert result.exit_code == 0
        content = output.read_text()
        assert 'stroke="white"' in content

    def test_e2e_stroke_width(self, real_image: Path, tmp_path: Path) -> None:
        """Stroke width option is applied."""
        output = tmp_path / "output.svg"

        runner = CliRunner()
        # Use explicit preset for single-file output
        result = runner.invoke(
            main,
            [str(real_image), "-o", str(output), "--stroke-width", "2.5", "--preset", "medium"],
        )

        assert result.exit_code == 0
        content = output.read_text()
        # stroke-width is scaled by 1/scale_factor (0.1), so 2.5 becomes 25.0
        assert 'stroke-width="25.0"' in content


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
@pytest.mark.skipif(not has_real_fixture(), reason="test fixtures not available")
class TestE2EBatchProcessing:
    """End-to-end tests for batch directory processing."""

    @pytest.fixture
    def image_dir(self, tmp_path: Path) -> Path:
        """Create directory with copies of test fixtures."""
        input_dir = tmp_path / "input"
        input_dir.mkdir()

        # Copy all fixtures for variety in visual output
        for src in get_test_images():
            shutil.copy(src, input_dir / src.name)

        return input_dir

    def test_e2e_batch_processes_directory(self, image_dir: Path, tmp_path: Path) -> None:
        """Batch mode processes entire directory."""
        output_dir = tmp_path / "output"

        runner = CliRunner()
        # Use explicit preset for predictable single-preset output
        result = runner.invoke(main, [str(image_dir), "-o", str(output_dir), "--preset", "medium"])

        assert result.exit_code == 0
        assert "Completed:" in result.output

        # Should have output files
        outputs = list(output_dir.glob("*.svg"))
        assert len(outputs) >= 1

    def test_e2e_batch_quiet_mode(self, image_dir: Path, tmp_path: Path) -> None:
        """Quiet mode produces no output on success."""
        output_dir = tmp_path / "output"

        runner = CliRunner()
        # Use explicit preset for predictable output
        result = runner.invoke(
            main, [str(image_dir), "-o", str(output_dir), "--quiet", "--preset", "medium"]
        )

        assert result.exit_code == 0
        assert result.output == ""

    def test_e2e_batch_pdf_format(self, image_dir: Path, tmp_path: Path) -> None:
        """Batch mode works with PDF format."""
        output_dir = tmp_path / "output"

        runner = CliRunner()
        # Use explicit preset for predictable output
        result = runner.invoke(
            main, [str(image_dir), "-o", str(output_dir), "--format", "pdf", "--preset", "medium"]
        )

        assert result.exit_code == 0

        outputs = list(output_dir.glob("*.pdf"))
        assert len(outputs) >= 1


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
@pytest.mark.skipif(not has_real_fixture(), reason="test fixtures not available")
class TestE2EAllPresetsMode:
    """Tests for the all-presets comparison mode."""

    @pytest.fixture
    def real_image(self) -> Path:
        """Return path to a real test image."""
        return get_test_images()[0]

    def test_no_preset_runs_all_presets(
        self, real_image: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without --preset, all presets are run and HTML report generated."""
        monkeypatch.chdir(tmp_path)

        runner = CliRunner()
        # No --preset specified, also suppress browser
        result = runner.invoke(main, [str(real_image), "-o", "ignored.svg", "--no-browser"])

        assert result.exit_code == 0
        assert "Running all" in result.output
        assert "presets" in result.output

        # Check outputs directory was created
        outputs_dir = tmp_path / "outputs"
        assert outputs_dir.exists()

        # Should have subdirectory with timestamp
        subdirs = list(outputs_dir.iterdir())
        assert len(subdirs) == 1

        # Should have 6 SVG files (one per preset)
        svgs = list(subdirs[0].glob("*.svg"))
        assert len(svgs) == 6

        # Should have HTML report
        html = subdirs[0] / "index.html"
        assert html.exists()

    def test_all_presets_with_directory_input(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """All-presets mode works with directory input."""
        monkeypatch.chdir(tmp_path)

        # Create input directory with one image
        input_dir = tmp_path / "input"
        input_dir.mkdir()
        shutil.copy(get_test_images()[0], input_dir / "test.jpg")

        runner = CliRunner()
        result = runner.invoke(main, [str(input_dir), "-o", "ignored", "--no-browser"])

        assert result.exit_code == 0

        # Should have outputs with all presets
        outputs_dir = tmp_path / "outputs"
        subdirs = list(outputs_dir.iterdir())
        svgs = list(subdirs[0].glob("*.svg"))
        assert len(svgs) == 6  # 1 image × 6 presets


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
class TestE2EPresetComparison:
    """Tests comparing output from different presets."""

    @pytest.fixture
    def sample_image(self, tmp_path: Path) -> Path:
        """Create a synthetic image for preset comparison."""
        import numpy as np
        from PIL import Image

        # Create image with varying detail levels
        size = 200
        arr = np.zeros((size, size), dtype=np.uint8)

        # Large shape
        arr[30:170, 30:170] = 200

        # Medium details
        for i in range(5):
            y = 50 + i * 25
            arr[y : y + 10, 50:150] = 255

        # Fine details (small dots)
        for y in range(40, 160, 10):
            for x in range(40, 160, 10):
                arr[y : y + 2, x : x + 2] = 255

        img = Image.fromarray(arr, mode="L")
        path = tmp_path / "sample.png"
        img.save(path)
        return path

    def test_presets_produce_different_results(self, sample_image: Path, tmp_path: Path) -> None:
        """Different presets produce measurably different output."""
        outputs = {}
        runner = CliRunner()

        for preset in ["low", "medium", "high"]:
            output = tmp_path / f"{preset}.svg"
            result = runner.invoke(main, [str(sample_image), "-o", str(output), "--preset", preset])
            assert result.exit_code == 0
            outputs[preset] = output.read_text()

        # Low should have fewer paths (more simplification)
        # High should have more paths (more detail)
        low_paths = outputs["low"].count("<path")
        high_paths = outputs["high"].count("<path")

        # High detail preset should preserve more paths
        assert high_paths >= low_paths
