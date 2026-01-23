# ABOUTME: SVG post-processing - convert fills to strokes
# ABOUTME: Transforms potrace output into line art

import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def convert_to_strokes(svg_content: str, stroke_width: float = 1.0, invert: bool = False) -> str:
    """Convert filled SVG paths to stroke-only paths.

    Potrace outputs filled paths. This converts them to stroked outlines
    suitable for colouring book style output.

    Args:
        svg_content: SVG content as string (from potrace)
        stroke_width: Width of strokes in output (default 1.0)
        invert: Use white strokes on transparent background (default False)

    Returns:
        Modified SVG content with stroke-only paths
    """
    root = ET.fromstring(svg_content)

    stroke_colour = "white" if invert else "black"

    # Find all path elements and convert fills to strokes
    for path in root.iter(f"{{{SVG_NS}}}path"):
        path.set("fill", "none")
        path.set("stroke", stroke_colour)
        path.set("stroke-width", str(stroke_width))

    # Also handle paths without namespace (potrace may output without ns)
    for path in root.iter("path"):
        if path.tag == "path":  # Not namespaced
            path.set("fill", "none")
            path.set("stroke", stroke_colour)
            path.set("stroke-width", str(stroke_width))

    return ET.tostring(root, encoding="unicode")
