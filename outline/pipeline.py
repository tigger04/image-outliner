# ABOUTME: Main processing pipeline orchestration
# ABOUTME: Coordinates all stages from input image to output SVG

from pathlib import Path

import click

from outline.edge import detect_edges
from outline.postprocess import convert_to_strokes
from outline.preprocess import preprocess
from outline.vectorise import vectorise


def process(
    input_path: Path,
    output_path: Path,
    verbose: bool = False,
    blur_radius: int = 3,
    canny_low: int = 50,
    canny_high: int = 150,
    stroke_width: float = 1.0,
) -> None:
    """Process single image through the full pipeline.

    Args:
        input_path: Path to input image
        output_path: Path to output SVG
        verbose: Print processing details
        blur_radius: Gaussian blur kernel size
        canny_low: Canny edge detection low threshold
        canny_high: Canny edge detection high threshold
        stroke_width: SVG stroke width
    """
    if verbose:
        click.echo(f"Processing: {input_path}")

    if verbose:
        click.echo("  Preprocessing (greyscale, blur)...")
    grey = preprocess(input_path, blur_radius=blur_radius)

    if verbose:
        click.echo("  Detecting edges (Canny)...")
    edges = detect_edges(grey, low=canny_low, high=canny_high)

    if verbose:
        click.echo("  Vectorising (potrace)...")
    svg = vectorise(edges)

    if verbose:
        click.echo("  Converting to strokes...")
    final_svg = convert_to_strokes(svg, stroke_width=stroke_width)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(final_svg)
