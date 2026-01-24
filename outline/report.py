# ABOUTME: HTML report generator for comparing outline results
# ABOUTME: Creates visual galleries grouped by source image and preset

import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Image Outliner Results - {timestamp}</title>
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f5f5f5;
            padding: 2rem;
            line-height: 1.6;
        }}
        h1 {{
            margin-bottom: 0.5rem;
            color: #333;
        }}
        .meta {{
            color: #666;
            margin-bottom: 2rem;
            font-size: 0.9rem;
        }}
        .image-group {{
            background: white;
            border-radius: 8px;
            padding: 1.5rem;
            margin-bottom: 2rem;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .image-group h2 {{
            margin-bottom: 1rem;
            color: #444;
            font-size: 1.2rem;
            border-bottom: 1px solid #eee;
            padding-bottom: 0.5rem;
        }}
        .preset-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 1rem;
        }}
        .preset-item {{
            border: 1px solid #ddd;
            border-radius: 4px;
            overflow: hidden;
            background: white;
        }}
        .preset-item img {{
            width: 100%;
            height: 200px;
            object-fit: contain;
            background: #fafafa;
            border-bottom: 1px solid #eee;
        }}
        .preset-label {{
            padding: 0.5rem;
            text-align: center;
            font-weight: 500;
            color: #555;
            font-size: 0.9rem;
        }}
        .preset-label a {{
            color: #0066cc;
            text-decoration: none;
        }}
        .preset-label a:hover {{
            text-decoration: underline;
        }}
        .summary {{
            background: #e8f4e8;
            padding: 1rem;
            border-radius: 4px;
            margin-bottom: 2rem;
        }}
        .summary strong {{
            color: #2e7d32;
        }}
    </style>
</head>
<body>
    <h1>Image Outliner Results</h1>
    <div class="meta">Generated: {timestamp}</div>
    <div class="summary">
        <strong>{total_files}</strong> output files from <strong>{total_images}</strong> source images
    </div>
    {content}
</body>
</html>
"""

IMAGE_GROUP_TEMPLATE = """
<div class="image-group">
    <h2>{source_name}</h2>
    <div class="preset-grid">
        {items}
    </div>
</div>
"""

PRESET_ITEM_TEMPLATE = """
<div class="preset-item">
    <img src="{filename}" alt="{preset}">
    <div class="preset-label"><a href="{filename}">{preset}</a></div>
</div>
"""


def create_output_dir() -> Path:
    """Create a timestamped output directory under outputs/.

    Returns:
        Path to the created directory
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path("outputs") / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def generate_report(output_dir: Path, files: list[Path]) -> Path:
    """Generate an HTML report for the output files.

    Args:
        output_dir: Directory containing output files
        files: List of output file paths

    Returns:
        Path to generated index.html
    """
    # Group files by source image name
    groups: dict[str, list[tuple[str, Path]]] = {}

    for f in sorted(files):
        # Expected format: sourcename-preset.svg
        stem = f.stem
        if "-" in stem:
            # Find the last dash to separate source from preset
            parts = stem.rsplit("-", 1)
            if len(parts) == 2:
                source_name, preset = parts
            else:
                source_name = stem
                preset = "default"
        else:
            source_name = stem
            preset = "default"

        if source_name not in groups:
            groups[source_name] = []
        groups[source_name].append((preset, f))

    # Generate HTML content
    content_parts = []
    for source_name in sorted(groups.keys()):
        items = groups[source_name]
        items_html = []
        for preset, filepath in sorted(items, key=lambda x: x[0]):
            # Compute relative path from output_dir to file
            try:
                relative_path = filepath.relative_to(output_dir)
            except ValueError:
                # File not under output_dir, use absolute path
                relative_path = filepath
            items_html.append(
                PRESET_ITEM_TEMPLATE.format(
                    filename=str(relative_path),
                    preset=preset,
                )
            )
        content_parts.append(
            IMAGE_GROUP_TEMPLATE.format(
                source_name=source_name,
                items="\n".join(items_html),
            )
        )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    html = HTML_TEMPLATE.format(
        timestamp=timestamp,
        total_files=len(files),
        total_images=len(groups),
        content="\n".join(content_parts),
    )

    index_path = output_dir / "index.html"
    index_path.write_text(html)
    return index_path


def open_in_browser(path: Path) -> None:
    """Open a file in the default browser.

    Args:
        path: Path to file to open
    """
    system = platform.system()

    if system == "Darwin":
        subprocess.run(["open", str(path)], check=False)
    elif system == "Linux":
        subprocess.run(["xdg-open", str(path)], check=False)
    elif system == "Windows":
        subprocess.run(["start", str(path)], shell=True, check=False)
    else:
        # Fallback: print the path
        print(f"Open in browser: file://{path.absolute()}", file=sys.stderr)
