# ABOUTME: SVG post-processing - convert fills to strokes
# ABOUTME: Transforms potrace output into line art

import re
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def convert_to_strokes(svg_content: str, stroke_width: float = 1.0, invert: bool = False) -> str:
    """Convert filled SVG paths to stroke-only paths.

    Potrace outputs filled paths with a scaling transform. This converts them
    to stroked outlines suitable for colouring book style output, compensating
    for the scale factor so stroke-width appears as intended.

    Args:
        svg_content: SVG content as string (from potrace)
        stroke_width: Width of strokes in output (default 1.0)
        invert: Use white strokes on transparent background (default False)

    Returns:
        Modified SVG content with stroke-only paths
    """
    root = ET.fromstring(svg_content)
    stroke_colour = "white" if invert else "black"

    # Find scale factor from potrace's transform and clean up <g> elements
    scale_factor = 1.0
    for g in root.iter(f"{{{SVG_NS}}}g"):
        transform = g.get("transform", "")
        match = re.search(r"scale\(([0-9.]+)", transform)
        if match:
            scale_factor = float(match.group(1))
        # Remove fill/stroke from parent <g> to avoid inheritance issues
        if "fill" in g.attrib:
            del g.attrib["fill"]
        if "stroke" in g.attrib:
            del g.attrib["stroke"]

    # Also check non-namespaced <g> elements
    for g in root.iter("g"):
        if g.tag == "g":
            transform = g.get("transform", "")
            match = re.search(r"scale\(([0-9.]+)", transform)
            if match:
                scale_factor = float(match.group(1))
            if "fill" in g.attrib:
                del g.attrib["fill"]
            if "stroke" in g.attrib:
                del g.attrib["stroke"]

    # Compensate stroke width for scale factor
    effective_stroke = stroke_width / scale_factor if scale_factor else stroke_width

    # Find all path elements and convert fills to strokes
    for path in root.iter(f"{{{SVG_NS}}}path"):
        path.set("fill", "none")
        path.set("stroke", stroke_colour)
        path.set("stroke-width", str(effective_stroke))

    # Also handle paths without namespace (potrace may output without ns)
    for path in root.iter("path"):
        if path.tag == "path":  # Not namespaced
            path.set("fill", "none")
            path.set("stroke", stroke_colour)
            path.set("stroke-width", str(effective_stroke))

    return ET.tostring(root, encoding="unicode")
