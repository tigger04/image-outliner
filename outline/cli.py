# ABOUTME: CLI entry point for image-outliner
# ABOUTME: Parses arguments and orchestrates the processing pipeline

import sys
from pathlib import Path

import click

from outline import __version__
from outline.pipeline import process
from outline.presets import PRESETS, get_config

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".tif"}


def validate_image_path(path: Path) -> bool:
    """Check if path has a supported image extension."""
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


@click.command()
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "-o",
    "--output",
    "output_path",
    type=click.Path(path_type=Path),
    required=True,
    help="Output file path (must end in .svg)",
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
    "--verbose",
    is_flag=True,
    help="Print processing details",
)
@click.version_option(version=__version__, prog_name="image-outliner")
def main(
    input_path: Path,
    output_path: Path,
    preset: str | None,
    canny_low: int | None,
    canny_high: int | None,
    blur: int | None,
    despeckle: int | None,
    close_gaps: int | None,
    stroke_width: float,
    simplify: float | None,
    invert: bool,
    verbose: bool,
) -> None:
    """Convert bitmap images to monochrome vector outlines.

    INPUT_PATH is the source image file (jpg, png, webp, gif, bmp, tiff).
    """
    if not validate_image_path(input_path):
        click.echo(f"Error: Unsupported image format: {input_path.suffix}", err=True)
        click.echo(f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}", err=True)
        sys.exit(1)

    if output_path.suffix.lower() != ".svg":
        click.echo("Error: Output file must have .svg extension", err=True)
        sys.exit(1)

    config = get_config(
        preset,
        canny_low=canny_low,
        canny_high=canny_high,
        blur=blur,
        despeckle=despeckle,
        close_gaps=close_gaps,
        simplify=simplify,
    )

    if verbose:
        click.echo(f"Using preset: {preset or 'medium'}")
        click.echo(f"  canny_low={config.canny_low}, canny_high={config.canny_high}")
        click.echo(f"  blur={config.blur}, despeckle={config.despeckle}")
        click.echo(f"  close_gaps={config.close_gaps}, simplify={config.simplify}")

    try:
        process(
            input_path,
            output_path,
            config=config,
            stroke_width=stroke_width,
            invert=invert,
            verbose=verbose,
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
