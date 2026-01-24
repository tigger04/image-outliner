# ABOUTME: Tests for batch processing and directory handling
# ABOUTME: Validates find_images, get_output_path, and CLI batch mode

import shutil
from pathlib import Path

import numpy as np
import pytest
from click.testing import CliRunner
from PIL import Image

from outline.cli import main
from outline.pipeline import find_images, get_output_path, sanitize_filename


def create_test_image(path: Path, size: int = 50) -> None:
    """Create a minimal test image with a circle."""
    arr = np.zeros((size, size), dtype=np.uint8)
    centre = size // 2
    radius = size // 4
    for y in range(size):
        for x in range(size):
            if (x - centre) ** 2 + (y - centre) ** 2 < radius**2:
                arr[y, x] = 255
    img = Image.fromarray(arr, mode="L")
    img.save(path)


class TestSanitizeFilename:
    """Tests for sanitize_filename() utility."""

    def test_sanitize_preserves_simple_names(self) -> None:
        """Simple alphanumeric names pass through unchanged."""
        assert sanitize_filename("simple_name") == "simple_name"
        assert sanitize_filename("test-file") == "test-file"
        assert sanitize_filename("Image123") == "Image123"

    def test_sanitize_replaces_parentheses(self) -> None:
        """Parentheses are replaced with underscores."""
        assert sanitize_filename("Kip_(Wikimedia)") == "Kip_Wikimedia"

    def test_sanitize_replaces_apostrophes(self) -> None:
        """Apostrophes are replaced with underscores."""
        assert sanitize_filename("His_Master's_Voice") == "His_Master_s_Voice"

    def test_sanitize_replaces_spaces(self) -> None:
        """Spaces are replaced with underscores."""
        assert sanitize_filename("my file name") == "my_file_name"

    def test_sanitize_collapses_multiple_underscores(self) -> None:
        """Multiple consecutive underscores are collapsed."""
        assert sanitize_filename("a__b___c") == "a_b_c"
        assert sanitize_filename("test (1)") == "test_1"

    def test_sanitize_strips_leading_trailing_underscores(self) -> None:
        """Leading and trailing underscores are stripped."""
        assert sanitize_filename("_leading") == "leading"
        assert sanitize_filename("trailing_") == "trailing"
        assert sanitize_filename("(wrapped)") == "wrapped"


class TestFindImages:
    """Tests for find_images() directory traversal."""

    def test_find_images_finds_jpg(self, tmp_path: Path) -> None:
        """Finds JPEG files."""
        create_test_image(tmp_path / "test.jpg")

        result = find_images(tmp_path)

        assert len(result) == 1
        assert result[0].name == "test.jpg"

    def test_find_images_finds_png(self, tmp_path: Path) -> None:
        """Finds PNG files."""
        create_test_image(tmp_path / "test.png")

        result = find_images(tmp_path)

        assert len(result) == 1
        assert result[0].name == "test.png"

    def test_find_images_finds_multiple_formats(self, tmp_path: Path) -> None:
        """Finds multiple image formats."""
        for ext in [".jpg", ".png", ".webp", ".bmp"]:
            create_test_image(tmp_path / f"test{ext}")

        result = find_images(tmp_path)

        assert len(result) == 4

    def test_find_images_recursive(self, tmp_path: Path) -> None:
        """Finds images in subdirectories."""
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        create_test_image(tmp_path / "root.jpg")
        create_test_image(subdir / "nested.jpg")

        result = find_images(tmp_path)

        assert len(result) == 2

    def test_find_images_empty_directory(self, tmp_path: Path) -> None:
        """Returns empty list for empty directory."""
        result = find_images(tmp_path)

        assert result == []

    def test_find_images_ignores_non_images(self, tmp_path: Path) -> None:
        """Ignores non-image files."""
        (tmp_path / "readme.txt").write_text("hello")
        (tmp_path / "data.json").write_text("{}")
        create_test_image(tmp_path / "image.jpg")

        result = find_images(tmp_path)

        assert len(result) == 1
        assert result[0].name == "image.jpg"

    def test_find_images_case_insensitive(self, tmp_path: Path) -> None:
        """Handles uppercase extensions."""
        create_test_image(tmp_path / "upper.JPG")
        create_test_image(tmp_path / "lower.jpg")

        result = find_images(tmp_path)

        assert len(result) == 2


class TestGetOutputPath:
    """Tests for get_output_path() path mapping."""

    def test_get_output_path_basic(self, tmp_path: Path) -> None:
        """Maps input to output with correct extension."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()
        input_file = input_dir / "image.jpg"

        result = get_output_path(input_file, input_dir, output_dir)

        assert result == output_dir / "image.svg"

    def test_get_output_path_preserves_structure(self, tmp_path: Path) -> None:
        """Preserves directory structure in output."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        nested = input_dir / "a" / "b"
        nested.mkdir(parents=True)
        input_file = nested / "deep.png"

        result = get_output_path(input_file, input_dir, output_dir)

        assert result == output_dir / "a" / "b" / "deep.svg"

    def test_get_output_path_creates_parent_dirs(self, tmp_path: Path) -> None:
        """Creates parent directories."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        nested = input_dir / "sub"
        nested.mkdir(parents=True)
        input_file = nested / "image.jpg"

        result = get_output_path(input_file, input_dir, output_dir)

        assert result.parent.exists()

    def test_get_output_path_pdf_format(self, tmp_path: Path) -> None:
        """Uses PDF extension when specified."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()
        input_file = input_dir / "image.jpg"

        result = get_output_path(input_file, input_dir, output_dir, output_format="pdf")

        assert result == output_dir / "image.pdf"

    def test_get_output_path_eps_format(self, tmp_path: Path) -> None:
        """Uses EPS extension when specified."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()
        input_file = input_dir / "image.jpg"

        result = get_output_path(input_file, input_dir, output_dir, output_format="eps")

        assert result == output_dir / "image.eps"


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
class TestCLIBatchProcessing:
    """Integration tests for CLI batch processing."""

    @pytest.fixture
    def input_dir(self, tmp_path: Path) -> Path:
        """Create input directory with test images."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        for name in ["one.jpg", "two.jpg", "three.png"]:
            create_test_image(input_path / name)
        return input_path

    @pytest.fixture
    def output_dir(self, tmp_path: Path) -> Path:
        """Create output directory."""
        output_path = tmp_path / "output"
        output_path.mkdir()
        return output_path

    def test_batch_processes_all_images(self, input_dir: Path, output_dir: Path) -> None:
        """All images in directory are processed."""
        runner = CliRunner()
        # Use explicit preset for predictable single-preset output
        result = runner.invoke(main, [str(input_dir), "-o", str(output_dir), "--preset", "medium"])

        assert result.exit_code == 0
        assert (output_dir / "one.svg").exists()
        assert (output_dir / "two.svg").exists()
        assert (output_dir / "three.svg").exists()

    def test_batch_reports_count(self, input_dir: Path, output_dir: Path) -> None:
        """Reports number of images found."""
        runner = CliRunner()
        result = runner.invoke(main, [str(input_dir), "-o", str(output_dir), "--preset", "medium"])

        assert "Found 3 images" in result.output

    def test_batch_reports_progress(self, input_dir: Path, output_dir: Path) -> None:
        """Shows progress during processing."""
        runner = CliRunner()
        result = runner.invoke(main, [str(input_dir), "-o", str(output_dir), "--preset", "medium"])

        assert "[1/3]" in result.output
        assert "[2/3]" in result.output
        assert "[3/3]" in result.output

    def test_batch_quiet_mode(self, input_dir: Path, output_dir: Path) -> None:
        """Quiet mode suppresses progress output."""
        runner = CliRunner()
        result = runner.invoke(
            main, [str(input_dir), "-o", str(output_dir), "--quiet", "--preset", "medium"]
        )

        assert result.exit_code == 0
        assert result.output == ""
        # Files should still be created
        assert (output_dir / "one.svg").exists()

    def test_batch_pdf_format(self, input_dir: Path, output_dir: Path) -> None:
        """Batch processes to PDF format."""
        runner = CliRunner()
        result = runner.invoke(
            main, [str(input_dir), "-o", str(output_dir), "--format", "pdf", "--preset", "medium"]
        )

        assert result.exit_code == 0
        assert (output_dir / "one.pdf").exists()

    def test_batch_preserves_nested_structure(self, tmp_path: Path) -> None:
        """Preserves directory structure in output."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        nested = input_dir / "subdir"
        nested.mkdir(parents=True)
        create_test_image(input_dir / "root.jpg")
        create_test_image(nested / "nested.jpg")

        runner = CliRunner()
        result = runner.invoke(main, [str(input_dir), "-o", str(output_dir), "--preset", "medium"])

        assert result.exit_code == 0
        assert (output_dir / "root.svg").exists()
        assert (output_dir / "subdir" / "nested.svg").exists()

    def test_batch_empty_directory_fails(self, tmp_path: Path) -> None:
        """Empty input directory returns exit code 2."""
        empty_input = tmp_path / "empty"
        empty_input.mkdir()
        output_dir = tmp_path / "output"

        runner = CliRunner()
        result = runner.invoke(main, [str(empty_input), "-o", str(output_dir)])

        assert result.exit_code == 2
        assert "No supported images found" in result.output

    def test_batch_completion_message(self, input_dir: Path, output_dir: Path) -> None:
        """Shows completion summary."""
        runner = CliRunner()
        result = runner.invoke(main, [str(input_dir), "-o", str(output_dir), "--preset", "medium"])

        assert "Completed: 3/3" in result.output


@pytest.mark.skipif(not shutil.which("potrace"), reason="potrace not installed")
class TestCLIFormats:
    """Tests for output format options."""

    @pytest.fixture
    def sample_image(self, tmp_path: Path) -> Path:
        """Create a sample image."""
        path = tmp_path / "sample.jpg"
        create_test_image(path)
        return path

    def test_svg_format_default(self, sample_image: Path, tmp_path: Path) -> None:
        """SVG is the default format with explicit preset."""
        output = tmp_path / "output.svg"
        runner = CliRunner()
        result = runner.invoke(main, [str(sample_image), "-o", str(output), "--preset", "medium"])

        assert result.exit_code == 0
        content = output.read_text()
        assert "<svg" in content

    def test_pdf_format(self, sample_image: Path, tmp_path: Path) -> None:
        """PDF format produces binary output."""
        output = tmp_path / "output.pdf"
        runner = CliRunner()
        result = runner.invoke(
            main, [str(sample_image), "-o", str(output), "--format", "pdf", "--preset", "medium"]
        )

        assert result.exit_code == 0
        content = output.read_bytes()
        assert content.startswith(b"%PDF")

    def test_eps_format(self, sample_image: Path, tmp_path: Path) -> None:
        """EPS format produces valid PostScript."""
        output = tmp_path / "output.eps"
        runner = CliRunner()
        result = runner.invoke(
            main, [str(sample_image), "-o", str(output), "--format", "eps", "--preset", "medium"]
        )

        assert result.exit_code == 0
        content = output.read_bytes()
        assert b"%!PS" in content or b"PS-Adobe" in content

    def test_wrong_extension_rejected(self, sample_image: Path, tmp_path: Path) -> None:
        """Mismatched extension and format is rejected."""
        output = tmp_path / "output.svg"
        runner = CliRunner()
        # Use explicit preset to trigger single-file mode
        result = runner.invoke(
            main, [str(sample_image), "-o", str(output), "--format", "pdf", "--preset", "medium"]
        )

        assert result.exit_code == 1
        assert ".pdf extension" in result.output
