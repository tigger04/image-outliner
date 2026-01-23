# ABOUTME: Main processing pipeline orchestration
# ABOUTME: Coordinates all stages from input image to output SVG

from pathlib import Path

import click

from outline.cleanup import close_gaps, despeckle
from outline.edge import detect_edges
from outline.postprocess import convert_to_strokes
from outline.preprocess import preprocess
from outline.presets import Preset, get_config
from outline.vectorise import vectorise


def process(
    input_path: Path,
    output_path: Path,
    config: Preset | None = None,
    stroke_width: float = 1.0,
    invert: bool = False,
    verbose: bool = False,
) -> None:
    """Process single image through the full pipeline.

    Args:
        input_path: Path to input image
        output_path: Path to output SVG
        config: Preset configuration (defaults to medium preset)
        stroke_width: SVG stroke width
        invert: Invert colours (white lines on transparent)
        verbose: Print processing details
    """
    if config is None:
        config = get_config()

    if verbose:
        click.echo(f"Processing: {input_path}")

    if verbose:
        click.echo("  Preprocessing (greyscale, blur)...")
    grey = preprocess(input_path, blur_radius=config.blur)

    if verbose:
        click.echo("  Detecting edges (Canny)...")
    edges = detect_edges(grey, low=config.canny_low, high=config.canny_high)

    if verbose:
        click.echo("  Cleaning up (close gaps, despeckle)...")
    edges = close_gaps(edges, kernel_size=config.close_gaps)
    edges = despeckle(edges, min_size=config.despeckle)

    if verbose:
        click.echo("  Vectorising (potrace)...")
    svg = vectorise(edges, simplify=config.simplify)

    if verbose:
        click.echo("  Converting to strokes...")
    final_svg = convert_to_strokes(svg, stroke_width=stroke_width, invert=invert)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(final_svg)
