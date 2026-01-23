# ABOUTME: CLI entry point for image-outliner
# ABOUTME: Parses arguments and orchestrates the processing pipeline

import sys
from pathlib import Path

import click

from outline import __version__
from outline.pipeline import find_images, get_output_path, process
from outline.presets import PRESETS, get_config

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".tif"}


def validate_image_path(path: Path) -> bool:
    """Check if path has a supported image extension."""
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def process_directory(
    input_dir: Path,
    output_dir: Path,
    config,
    stroke_width: float,
    invert: bool,
    output_format: str,
    quiet: bool,
    verbose: bool,
    keep_intermediates: bool,
) -> int:
    """Process all images in a directory.

    Returns exit code: 0=all success, 1=some failed, 2=all failed.
    """
    images = find_images(input_dir)
    total = len(images)

    if total == 0:
        click.echo(f"No supported images found in {input_dir}", err=True)
        return 2

    if not quiet:
        click.echo(f"Found {total} images")

    succeeded = 0
    failed = 0
    failures: list[tuple[Path, str]] = []

    for i, image in enumerate(images, 1):
        if not quiet:
            click.echo(f"[{i}/{total}] {image.name}", nl=False)

        output = get_output_path(image, input_dir, output_dir, output_format)

        try:
            process(
                image,
                output,
                config=config,
                stroke_width=stroke_width,
                invert=invert,
                output_format=output_format,
                verbose=False,
                keep_intermediates=keep_intermediates,
            )
            if not quiet:
                click.echo(" done")
            succeeded += 1
        except Exception as e:
            if not quiet:
                click.echo(f" FAILED: {e}")
            failed += 1
            failures.append((image, str(e)))

    if not quiet:
        click.echo(f"\nCompleted: {succeeded}/{total}")
        if failed:
            click.echo(f"Failed: {failed}")

    if failures and not quiet:
        click.echo("\nFailed files:", err=True)
        for path, error in failures:
            click.echo(f"  {path}: {error}", err=True)

    if failed == total:
        return 2
    elif failed > 0:
        return 1
    return 0


@click.command()
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "-o",
    "--output",
    "output_path",
    type=click.Path(path_type=Path),
    required=True,
    help="Output file or directory",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["svg", "pdf", "eps"]),
    default="svg",
    help="Output format (default: svg)",
)
@click.option(
    "--preset",
    type=click.Choice(list(PRESETS.keys())),
    default=None,
    help="Preset configuration (default: medium)",
)
@click.option(
    "--canny-low",
    type=int,
    default=None,
    help="Canny low threshold (default: 50)",
)
@click.option(
    "--canny-high",
    type=int,
    default=None,
    help="Canny high threshold (default: 150)",
)
@click.option(
    "--blur",
    type=int,
    default=None,
    help="Gaussian blur radius in pixels (default: 3)",
)
@click.option(
    "--despeckle",
    type=int,
    default=None,
    help="Remove regions smaller than N pixels (default: 4)",
)
@click.option(
    "--close-gaps",
    type=int,
    default=None,
    help="Morphological closing kernel size (default: 0)",
)
@click.option(
    "--stroke-width",
    type=float,
    default=1.0,
    help="SVG stroke width (default: 1.0)",
)
@click.option(
    "--simplify",
    type=float,
    default=None,
    help="Path simplification tolerance (default: 0)",
)
@click.option(
    "--invert",
    is_flag=True,
    help="Invert output (white lines on transparent)",
)
@click.option(
    "--enhance-contrast/--no-enhance-contrast",
    default=None,
    help="Apply CLAHE for local contrast enhancement",
)
@click.option(
    "--denoise/--no-denoise",
    default=None,
    help="Apply bilateral filter to reduce texture noise",
)
@click.option(
    "-q",
    "--quiet",
    is_flag=True,
    help="Suppress progress output",
)
@click.option(
    "--keep-intermediates",
    is_flag=True,
    help="Save intermediate files for debugging",
)
@click.option(
    "--verbose",
    is_flag=True,
    help="Print processing details",
)
@click.version_option(version=__version__, prog_name="image-outliner")
def main(
    input_path: Path,
    output_path: Path,
    output_format: str,
    preset: str | None,
    canny_low: int | None,
    canny_high: int | None,
    blur: int | None,
    despeckle: int | None,
    close_gaps: int | None,
    stroke_width: float,
    simplify: float | None,
    invert: bool,
    enhance_contrast: bool | None,
    denoise: bool | None,
    quiet: bool,
    keep_intermediates: bool,
    verbose: bool,
) -> None:
    """Convert bitmap images to monochrome vector outlines.

    INPUT_PATH can be a single image file or a directory of images.
    When processing a directory, output must also be a directory.
    """
    config = get_config(
        preset,
        canny_low=canny_low,
        canny_high=canny_high,
        blur=blur,
        despeckle=despeckle,
        close_gaps=close_gaps,
        simplify=simplify,
        enhance_contrast=enhance_contrast,
        denoise=denoise,
    )

    if verbose and not quiet:
        click.echo(f"Using preset: {preset or 'medium'}")
        click.echo(f"  canny_low={config.canny_low}, canny_high={config.canny_high}")
        click.echo(f"  blur={config.blur}, despeckle={config.despeckle}")
        click.echo(f"  close_gaps={config.close_gaps}, simplify={config.simplify}")
        click.echo(f"  enhance_contrast={config.enhance_contrast}, denoise={config.denoise}")

    # Directory mode
    if input_path.is_dir():
        exit_code = process_directory(
            input_path,
            output_path,
            config,
            stroke_width,
            invert,
            output_format,
            quiet,
            verbose,
            keep_intermediates,
        )
        sys.exit(exit_code)

    # Single file mode
    if not validate_image_path(input_path):
        click.echo(f"Error: Unsupported image format: {input_path.suffix}", err=True)
        click.echo(f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}", err=True)
        sys.exit(1)

    # Determine output extension
    expected_ext = f".{output_format}"
    if output_path.suffix.lower() != expected_ext:
        click.echo(f"Error: Output file must have {expected_ext} extension", err=True)
        sys.exit(1)

    try:
        process(
            input_path,
            output_path,
            config=config,
            stroke_width=stroke_width,
            invert=invert,
            output_format=output_format,
            verbose=verbose,
            keep_intermediates=keep_intermediates,
        )
        if verbose:
            click.echo(f"Created: {output_path}")
    except FileNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except RuntimeError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
