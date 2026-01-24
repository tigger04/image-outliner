# ABOUTME: CLI entry point for image-outliner
# ABOUTME: Parses arguments and orchestrates the processing pipeline

import sys
from pathlib import Path

import click

from outline import __version__
from outline.pipeline import find_images, get_output_path, process, sanitize_filename
from outline.presets import PRESETS, get_config
from outline.report import create_output_dir, generate_report, open_in_browser

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".tif"}


def validate_image_path(path: Path) -> bool:
    """Check if path has a supported image extension."""
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def process_all_presets(
    input_path: Path,
    output_dir: Path,
    stroke_width: float,
    invert: bool,
    output_format: str,
    quiet: bool,
    verbose: bool,
    keep_intermediates: bool,
) -> list[Path]:
    """Process a single image with all presets.

    Args:
        input_path: Path to input image
        output_dir: Directory for output files
        stroke_width: SVG stroke width
        invert: Invert colours
        output_format: Output format (svg, pdf, eps)
        quiet: Suppress progress output
        verbose: Print processing details
        keep_intermediates: Save intermediate files

    Returns:
        List of generated output file paths
    """
    outputs = []
    preset_names = list(PRESETS.keys())

    if not quiet:
        click.echo(f"Processing {input_path.name} with {len(preset_names)} presets...")

    for preset_name in preset_names:
        config = get_config(preset_name)
        sanitized_stem = sanitize_filename(input_path.stem)
        output_file = output_dir / f"{sanitized_stem}-{preset_name}.{output_format}"

        if verbose and not quiet:
            click.echo(f"  {preset_name}...", nl=False)

        try:
            process(
                input_path,
                output_file,
                config=config,
                stroke_width=stroke_width,
                invert=invert,
                output_format=output_format,
                verbose=False,
                keep_intermediates=keep_intermediates,
            )
            outputs.append(output_file)
            if verbose and not quiet:
                click.echo(" done")
        except Exception as e:
            if not quiet:
                click.echo(f" FAILED: {e}")

    return outputs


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
    all_presets: bool = False,
) -> tuple[int, list[Path]]:
    """Process all images in a directory.

    Args:
        input_dir: Directory containing input images
        output_dir: Directory for output files
        config: Preset configuration (ignored if all_presets=True)
        stroke_width: SVG stroke width
        invert: Invert colours
        output_format: Output format
        quiet: Suppress progress output
        verbose: Print processing details
        keep_intermediates: Save intermediate files
        all_presets: Run all presets for each image

    Returns:
        Tuple of (exit_code, list of output files)
        Exit codes: 0=all success, 1=some failed, 2=all failed
    """
    images = find_images(input_dir)
    total = len(images)
    all_outputs: list[Path] = []

    if total == 0:
        click.echo(f"No supported images found in {input_dir}", err=True)
        return 2, []

    if not quiet:
        if all_presets:
            click.echo(f"Found {total} images, processing with all {len(PRESETS)} presets")
        else:
            click.echo(f"Found {total} images")

    succeeded = 0
    failed = 0
    failures: list[tuple[Path, str]] = []

    for i, image in enumerate(images, 1):
        if all_presets:
            if not quiet:
                click.echo(f"[{i}/{total}] {image.name}")
            outputs = process_all_presets(
                image,
                output_dir,
                stroke_width,
                invert,
                output_format,
                quiet=True,
                verbose=verbose,
                keep_intermediates=keep_intermediates,
            )
            if outputs:
                all_outputs.extend(outputs)
                succeeded += 1
            else:
                failed += 1
                failures.append((image, "All presets failed"))
        else:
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
                all_outputs.append(output)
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
        return 2, all_outputs
    elif failed > 0:
        return 1, all_outputs
    return 0, all_outputs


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
    help="Preset configuration (default: run all presets for comparison)",
)
@click.option(
    "--no-browser",
    is_flag=True,
    help="Don't open HTML report in browser",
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
    no_browser: bool,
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

    When no --preset is specified, all presets are run for comparison
    and results are saved to outputs/[timestamp]/ with an HTML viewer.
    """
    # Check if any parameter overrides are specified (implies single-preset mode)
    has_overrides = any(
        x is not None
        for x in [
            canny_low,
            canny_high,
            blur,
            despeckle,
            close_gaps,
            simplify,
            enhance_contrast,
            denoise,
        ]
    )

    # Determine if we should run all presets
    run_all_presets = preset is None and not has_overrides

    if run_all_presets:
        # Multi-preset comparison mode
        output_dir = create_output_dir()

        if not quiet:
            click.echo(f"Running all {len(PRESETS)} presets for comparison")
            click.echo(f"Output directory: {output_dir}")

        all_outputs: list[Path] = []

        if input_path.is_dir():
            exit_code, all_outputs = process_directory(
                input_path,
                output_dir,
                config=None,
                stroke_width=stroke_width,
                invert=invert,
                output_format=output_format,
                quiet=quiet,
                verbose=verbose,
                keep_intermediates=keep_intermediates,
                all_presets=True,
            )
        else:
            if not validate_image_path(input_path):
                click.echo(f"Error: Unsupported image format: {input_path.suffix}", err=True)
                click.echo(
                    f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}", err=True
                )
                sys.exit(1)

            all_outputs = process_all_presets(
                input_path,
                output_dir,
                stroke_width,
                invert,
                output_format,
                quiet,
                verbose,
                keep_intermediates,
            )
            exit_code = 0 if all_outputs else 2

        # Generate HTML report
        if all_outputs:
            report_path = generate_report(output_dir, all_outputs)
            if not quiet:
                click.echo(f"\nHTML report: {report_path}")
            if not no_browser:
                open_in_browser(report_path)

        sys.exit(exit_code)

    # Single preset mode (original behaviour)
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
        click.echo(f"  isolate_subject={config.isolate_subject}")

    # Directory mode
    if input_path.is_dir():
        exit_code, _ = process_directory(
            input_path,
            output_path,
            config,
            stroke_width,
            invert,
            output_format,
            quiet,
            verbose,
            keep_intermediates,
            all_presets=False,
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
