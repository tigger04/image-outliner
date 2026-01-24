# ABOUTME: Tests for HTML report generation
# ABOUTME: Verifies report generator creates valid HTML with correct structure

from pathlib import Path

import pytest

from outline.report import create_output_dir, generate_report


class TestCreateOutputDir:
    """Tests for create_output_dir function."""

    def test_creates_timestamped_directory(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Output directory is created with timestamp format."""
        monkeypatch.chdir(tmp_path)
        output_dir = create_output_dir()

        assert output_dir.exists()
        assert output_dir.is_dir()
        assert output_dir.parent.name == "outputs"
        # Format: YYYYMMDD_HHMMSS
        assert len(output_dir.name) == 15
        assert "_" in output_dir.name

    def test_creates_parent_outputs_directory(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Parent outputs/ directory is created if missing."""
        monkeypatch.chdir(tmp_path)
        output_dir = create_output_dir()

        outputs_dir = tmp_path / "outputs"
        assert outputs_dir.exists()
        # output_dir is relative, so check its parent name matches
        assert output_dir.parent.name == "outputs"


class TestGenerateReport:
    """Tests for generate_report function."""

    @pytest.fixture
    def sample_files(self, tmp_path: Path) -> list[Path]:
        """Create sample SVG files for testing."""
        files = []
        for preset in ["photo", "artwork", "sketch"]:
            f = tmp_path / f"image1-{preset}.svg"
            f.write_text(f"<svg>{preset}</svg>")
            files.append(f)
        for preset in ["low", "medium", "high"]:
            f = tmp_path / f"image2-{preset}.svg"
            f.write_text(f"<svg>{preset}</svg>")
            files.append(f)
        return files

    def test_creates_index_html(self, tmp_path: Path, sample_files: list[Path]) -> None:
        """Report creates index.html in output directory."""
        report_path = generate_report(tmp_path, sample_files)

        assert report_path.exists()
        assert report_path.name == "index.html"
        assert report_path.parent == tmp_path

    def test_html_contains_doctype(self, tmp_path: Path, sample_files: list[Path]) -> None:
        """Generated HTML has proper doctype."""
        report_path = generate_report(tmp_path, sample_files)
        content = report_path.read_text()

        assert content.startswith("<!DOCTYPE html>")

    def test_html_contains_all_files(self, tmp_path: Path, sample_files: list[Path]) -> None:
        """Generated HTML references all input files."""
        report_path = generate_report(tmp_path, sample_files)
        content = report_path.read_text()

        for f in sample_files:
            assert f.name in content

    def test_html_groups_by_source(self, tmp_path: Path, sample_files: list[Path]) -> None:
        """Generated HTML groups files by source image name."""
        report_path = generate_report(tmp_path, sample_files)
        content = report_path.read_text()

        # Should have groups for image1 and image2
        assert "image1" in content
        assert "image2" in content

    def test_html_shows_preset_labels(self, tmp_path: Path, sample_files: list[Path]) -> None:
        """Generated HTML shows preset names as labels."""
        report_path = generate_report(tmp_path, sample_files)
        content = report_path.read_text()

        for preset in ["photo", "artwork", "sketch", "low", "medium", "high"]:
            assert preset in content

    def test_html_contains_statistics(self, tmp_path: Path, sample_files: list[Path]) -> None:
        """Generated HTML shows file and image counts."""
        report_path = generate_report(tmp_path, sample_files)
        content = report_path.read_text()

        assert "6" in content  # 6 total files
        assert "2" in content  # 2 source images

    def test_empty_file_list(self, tmp_path: Path) -> None:
        """Report handles empty file list gracefully."""
        report_path = generate_report(tmp_path, [])
        content = report_path.read_text()

        assert "0" in content  # 0 files
        assert report_path.exists()
