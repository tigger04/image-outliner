# ABOUTME: Wrapper for potrace bitmap-to-vector conversion
# ABOUTME: Converts binary edge map to SVG paths

import shutil
import subprocess
import tempfile
from pathlib import Path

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


def vectorise(edges: np.ndarray, turdsize: int = 2, simplify: float = 0) -> str:
    """Convert binary bitmap to SVG using potrace.

    Args:
        edges: Binary numpy array with edges (0 or 255)
        turdsize: Suppress speckles of up to this size (default 2)
        simplify: Path optimisation tolerance (default 0 = no simplification)

    Returns:
        SVG content as string

    Raises:
        RuntimeError: If potrace is not installed or fails
    """
    if not shutil.which("potrace"):
        raise RuntimeError(
            "potrace not found. Install via:\n"
            "  macOS:  brew install potrace\n"
            "  Ubuntu: sudo apt install potrace\n"
            "  Fedora: sudo dnf install potrace"
        )

    with tempfile.NamedTemporaryFile(suffix=".pbm", delete=False) as f:
        pbm_path = Path(f.name)

    try:
        write_pbm(edges, pbm_path)

        cmd = [
            "potrace",
            str(pbm_path),
            "-s",  # SVG output
            "-t",
            str(turdsize),  # Despeckle threshold
            "-o",
            "-",  # Output to stdout
        ]

        # Add path optimisation if requested
        if simplify > 0:
            cmd.extend(["-O", str(simplify)])

        result = subprocess.run(
            cmd,
            capture_output=True,
            check=True,
        )
        return result.stdout.decode("utf-8")
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode("utf-8") if e.stderr else "unknown error"
        raise RuntimeError(f"potrace failed: {stderr}") from e
    finally:
        pbm_path.unlink(missing_ok=True)
