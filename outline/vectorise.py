# ABOUTME: Wrapper for potrace bitmap-to-vector conversion
# ABOUTME: Converts binary edge map to SVG/PDF/EPS paths

import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np


def write_pbm(edges: np.ndarray, path: Path) -> None:
    """Write binary numpy array to PBM (Portable Bitmap) file.

    PBM P4 format: binary, 1=black, 0=white
    Potrace expects black pixels to be traced.

    Args:
        edges: Binary numpy array (0 or 255)
        path: Output file path
    """
    height, width = edges.shape
    # Convert to binary: 255 (edge) -> 1 (black in PBM), 0 -> 0 (white)
    binary = (edges > 127).astype(np.uint8)

    # PBM P4 stores 8 pixels per byte, MSB first
    # Pad width to multiple of 8
    padded_width = (width + 7) // 8 * 8
    padded = np.zeros((height, padded_width), dtype=np.uint8)
    padded[:, :width] = binary

    # Pack bits into bytes
    packed = np.packbits(padded, axis=1)

    with open(path, "wb") as f:
        f.write(f"P4\n{width} {height}\n".encode("ascii"))
        f.write(packed.tobytes())


def check_vectoriser() -> str:
    """Return name of available vectoriser.

    Returns:
        'potrace' or 'vtracer'

    Raises:
        RuntimeError: If no vectoriser is available
    """
    if shutil.which("potrace"):
        return "potrace"
    if shutil.which("vtracer"):
        return "vtracer"
    raise RuntimeError(
        "No vectoriser found. Install one of:\n"
        "  potrace: brew install potrace (macOS) / apt install potrace (Ubuntu)\n"
        "  vtracer: cargo install vtracer"
    )


def vectorise_potrace(
    edges: np.ndarray,
    turdsize: int = 2,
    simplify: float = 0,
    output_format: str = "svg",
) -> str | bytes:
    """Convert binary bitmap to vector using potrace.

    Args:
        edges: Binary numpy array with edges (0 or 255)
        turdsize: Suppress speckles of up to this size (default 2)
        simplify: Path optimisation tolerance (default 0 = no simplification)
        output_format: Output format (svg, pdf, eps)

    Returns:
        Vector content as string (SVG) or bytes (PDF/EPS)
    """
    with tempfile.NamedTemporaryFile(suffix=".pbm", delete=False) as f:
        pbm_path = Path(f.name)

    try:
        write_pbm(edges, pbm_path)

        # Format-specific flags
        format_flags = {
            "svg": ["-s"],
            "pdf": ["-b", "pdf"],
            "eps": ["-b", "eps"],
        }

        cmd = [
            "potrace",
            str(pbm_path),
            *format_flags[output_format],
            "-t",
            str(turdsize),
            "-o",
            "-",
        ]

        # Add path optimisation if requested
        if simplify > 0:
            cmd.extend(["-O", str(simplify)])

        result = subprocess.run(
            cmd,
            capture_output=True,
            check=True,
        )

        # Return string for SVG, bytes for binary formats
        if output_format == "svg":
            return result.stdout.decode("utf-8")
        return result.stdout

    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode("utf-8") if e.stderr else "unknown error"
        raise RuntimeError(f"potrace failed: {stderr}") from e
    finally:
        pbm_path.unlink(missing_ok=True)


def vectorise_vtracer(edges: np.ndarray) -> str:
    """Convert binary bitmap to SVG using vtracer (fallback).

    Args:
        edges: Binary numpy array with edges (0 or 255)

    Returns:
        SVG content as string

    Note:
        vtracer only supports SVG output.
    """
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        png_path = Path(f.name)

    try:
        cv2.imwrite(str(png_path), edges)

        result = subprocess.run(
            [
                "vtracer",
                "--input",
                str(png_path),
                "--output",
                "/dev/stdout",
                "--mode",
                "polygon",
                "--colormode",
                "binary",
            ],
            capture_output=True,
            check=True,
        )
        return result.stdout.decode("utf-8")

    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode("utf-8") if e.stderr else "unknown error"
        raise RuntimeError(f"vtracer failed: {stderr}") from e
    finally:
        png_path.unlink(missing_ok=True)


def vectorise(
    edges: np.ndarray,
    turdsize: int = 2,
    simplify: float = 0,
    output_format: str = "svg",
) -> str | bytes:
    """Convert binary bitmap to vector format.

    Uses potrace if available, falls back to vtracer for SVG output.

    Args:
        edges: Binary numpy array with edges (0 or 255)
        turdsize: Suppress speckles of up to this size (default 2)
        simplify: Path optimisation tolerance (default 0 = no simplification)
        output_format: Output format (svg, pdf, eps)

    Returns:
        Vector content as string (SVG) or bytes (PDF/EPS)

    Raises:
        RuntimeError: If no vectoriser is available, or if vtracer is used
            with non-SVG format
    """
    vectoriser = check_vectoriser()

    if vectoriser == "potrace":
        return vectorise_potrace(edges, turdsize, simplify, output_format)

    # vtracer fallback - only supports SVG
    if output_format != "svg":
        raise RuntimeError(
            f"vtracer does not support {output_format} output. Install potrace for PDF/EPS support."
        )

    return vectorise_vtracer(edges)
