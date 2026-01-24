# ABOUTME: Main processing pipeline orchestration
# ABOUTME: Coordinates all stages from input image to output SVG

import re
import time
from contextlib import contextmanager
from pathlib import Path

import click
import cv2

from outline.cleanup import close_gaps, despeckle
from outline.edge import detect_edges
from outline.postprocess import convert_to_strokes
from outline.preprocess import preprocess
from outline.presets import Preset, get_config
from outline.vectorise import vectorise

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".tif"}


def sanitize_filename(name: str) -> str:
    """Sanitize a filename by replacing special characters with underscores.

    Args:
        name: Original filename (without extension)

    Returns:
        Sanitized filename safe for URLs and filesystems
    """
    # Replace any character that's not alphanumeric, dash, or underscore
    sanitized = re.sub(r"[^a-zA-Z0-9_-]", "_", name)
    # Collapse multiple underscores
    sanitized = re.sub(r"_+", "_", sanitized)
    # Strip leading/trailing underscores
    return sanitized.strip("_")


@contextmanager
def timed(name: str, verbose: bool):
    """Context manager for timing pipeline stages."""
    start = time.perf_counter()
    yield
    if verbose:
        elapsed = time.perf_counter() - start
        click.echo(f"    {name}: {elapsed:.3f}s")


def find_images(directory: Path) -> list[Path]:
    """Find all supported image files in directory (recursive).

    Args:
        directory: Root directory to search

    Returns:
        Sorted list of image file paths
    """
    images = []
    for ext in SUPPORTED_EXTENSIONS:
        images.extend(directory.rglob(f"*{ext}"))
        images.extend(directory.rglob(f"*{ext.upper()}"))
    return sorted(set(images))


def get_output_path(
    input_file: Path, input_dir: Path, output_dir: Path, output_format: str = "svg"
) -> Path:
    """Compute output path maintaining directory structure.

    Args:
        input_file: Source image file
        input_dir: Root input directory
        output_dir: Root output directory
        output_format: Output format (svg, pdf, eps)

    Returns:
        Output file path with correct extension and sanitized filename
    """
    relative = input_file.relative_to(input_dir)
    # Sanitize the filename stem
    sanitized_stem = sanitize_filename(relative.stem)
    # Reconstruct path with sanitized name
    sanitized_relative = relative.parent / f"{sanitized_stem}.{output_format}"
    output_file = output_dir / sanitized_relative
    output_file.parent.mkdir(parents=True, exist_ok=True)
    return output_file


def process(
    input_path: Path,
    output_path: Path,
    config: Preset | None = None,
    stroke_width: float = 1.0,
    invert: bool = False,
    output_format: str = "svg",
    verbose: bool = False,
    keep_intermediates: bool = False,
) -> None:
    """Process single image through the full pipeline.

    Args:
        input_path: Path to input image
        output_path: Path to output file
        config: Preset configuration (defaults to medium preset)
        stroke_width: SVG stroke width
        invert: Invert colours (white lines on transparent)
        output_format: Output format (svg, pdf, eps)
        verbose: Print processing details with timings
        keep_intermediates: Save intermediate files for debugging
    """
    if config is None:
        config = get_config()

    if verbose:
        click.echo(f"Processing: {input_path}")

    debug_dir = None
    if keep_intermediates:
        debug_dir = output_path.parent / ".outline-debug"
        debug_dir.mkdir(exist_ok=True)

    with timed("preprocess", verbose):
        if verbose:
            extras = []
            if config.isolate_subject:
                extras.append("subject isolation")
            if config.enhance_contrast:
                extras.append("CLAHE")
            if config.denoise:
                extras.append("denoise")
            extra_str = f", {', '.join(extras)}" if extras else ""
            click.echo(f"  Preprocessing (greyscale, blur{extra_str})...")
        grey = preprocess(
            input_path,
            blur_radius=config.blur,
            enhance_contrast=config.enhance_contrast,
            denoise=config.denoise,
            isolate_subject_flag=config.isolate_subject,
        )

    if keep_intermediates and debug_dir:
        cv2.imwrite(str(debug_dir / f"{output_path.stem}_1_grey.png"), grey)

    with timed("edge_detect", verbose):
        if verbose:
            click.echo("  Detecting edges (Canny)...")
        edges = detect_edges(grey, low=config.canny_low, high=config.canny_high)

    if keep_intermediates and debug_dir:
        cv2.imwrite(str(debug_dir / f"{output_path.stem}_2_edges.png"), edges)

    with timed("cleanup", verbose):
        if verbose:
            click.echo("  Cleaning up (close gaps, despeckle)...")
        edges = close_gaps(edges, kernel_size=config.close_gaps)
        edges = despeckle(edges, min_size=config.despeckle)

    if keep_intermediates and debug_dir:
        cv2.imwrite(str(debug_dir / f"{output_path.stem}_3_cleaned.png"), edges)

    with timed("vectorise", verbose):
        if verbose:
            click.echo("  Vectorising (potrace)...")
        output_content = vectorise(edges, simplify=config.simplify, output_format=output_format)

    # Only apply stroke conversion for SVG output
    if output_format == "svg":
        with timed("postprocess", verbose):
            if verbose:
                click.echo("  Converting to strokes...")
            output_content = convert_to_strokes(
                output_content, stroke_width=stroke_width, invert=invert
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Write output (binary for PDF/EPS, text for SVG)
    if output_format in ("pdf", "eps"):
        output_path.write_bytes(output_content)
    else:
        output_path.write_text(output_content)
