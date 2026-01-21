# ABOUTME: CLI entry point for image-outliner
# ABOUTME: Parses arguments and orchestrates the processing pipeline

import sys
from pathlib import Path

import click

from outline import __version__
from outline.pipeline import process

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
    "--verbose",
    is_flag=True,
    help="Print processing details",
)
@click.version_option(version=__version__, prog_name="image-outliner")
def main(input_path: Path, output_path: Path, verbose: bool) -> None:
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

    try:
        process(input_path, output_path, verbose=verbose)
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
