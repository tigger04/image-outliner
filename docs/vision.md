# Image Outliner

## Project Summary

A CLI tool that converts bitmap images (photographs, artwork, scans) into clean monochrome vector outlines suitable for various use cases, such as
- artists
- childrens' colouring books
- and anything else you might think of!

The output should resemble hand-drawn line art: clear boundaries, no fills, appropriate line weights for printing or digital colouring.

## Goals

1. **Batch processing**: Accept a directory of images, output a directory of SVGs
2. **Minimal intervention**: Sensible defaults that work for 80% of inputs
3. **Tuneable**: Expose key parameters for edge cases
4. **Scriptable**: Pure CLI, no GUI dependencies
5. **Cross-platform**: macOS (Apple Silicon primary), Linux, Windows

## Non-Goals

- Colour preservation or colour-by-number output
- Interactive editing or preview
- Web interface
- AI-based artistic stylisation

## Roadmap

- A future version should consider a GUI or web interface to make this accessible to a wider audience. What parent wouldn't marvel at the prospet of turning their photos into colouring-in exercises for their kids!

## Technical Approach

### Pipeline Stages

```
INPUT (jpg/png/webp/etc)
    ↓
[1] Preprocessing
    - Greyscale conversion
    - Noise reduction (Gaussian blur)
    - Contrast normalisation
    ↓
[2] Edge Detection
    - Canny edge detection (configurable thresholds)
    - Optional: adaptive thresholding for already-clean artwork
    ↓
[3] Cleanup
    - Morphological operations (close small gaps)
    - Speckle removal (discard tiny isolated regions)
    ↓
[4] Vectorisation
    - Potrace for bitmap-to-vector conversion
    - Output as SVG with stroke-only paths (no fills)
    ↓
[5] Post-processing
    - Normalise stroke widths
    - Optional: simplify paths (reduce node count)
    - Set artboard/viewBox to sensible dimensions
    ↓
OUTPUT (svg)
```

### Core Dependencies

| Tool | Purpose | Install |
|------|---------|---------|
| OpenCV | Edge detection, preprocessing | `pip install opencv-python` |
| Potrace | Vectorisation | `brew install potrace` / system package |
| Pillow | Image I/O, format conversion | `pip install pillow` |

### Optional Dependencies

| Tool | Purpose | When needed |
|------|---------|-------------|
| VTracer | Alternative vectoriser | If Potrace unavailable or for comparison |
| ImageMagick | Format conversion fallback | Unusual input formats |

## CLI Interface

### Basic Usage

```bash
# Single file
outline photo.jpg -o outline.svg

# Batch processing
outline ./photos/ -o ./outlines/

# With options
outline photo.jpg -o outline.svg --detail high --stroke-width 2
```

### Key Options

```
Input/Output:
  INPUT                     File or directory
  -o, --output PATH         Output file or directory
  -f, --format FORMAT       Output format: svg (default), pdf, eps

Edge Detection:
  --preset PRESET           low|medium|high|photo|artwork (default: medium)
  --canny-low INT           Canny low threshold (default: 50)
  --canny-high INT          Canny high threshold (default: 150)
  --blur INT                Gaussian blur radius in pixels (default: 3)

Cleanup:
  --despeckle INT           Remove regions smaller than N pixels (default: 4)
  --close-gaps INT          Morphological closing kernel size (default: 0)

Output:
  --stroke-width FLOAT      SVG stroke width in pixels (default: 1.0)
  --simplify FLOAT          Path simplification tolerance (default: 0)
  --invert                  Invert output (white lines on transparent)

Debug:
  --keep-intermediates      Save intermediate PBM files
  --verbose                 Print processing details
```

### Presets

| Preset | Use case | Settings |
|--------|----------|----------|
| `photo` | Photographs with complex backgrounds | High blur, moderate thresholds, aggressive despeckle |
| `artwork` | Clean illustrations, logos | Low blur, tight thresholds, minimal cleanup |
| `sketch` | Pencil drawings, scans | Adaptive threshold, preserve fine detail |
| `low` | Bold outlines only | High thresholds, heavy simplification |
| `medium` | Balanced (default) | Standard Canny, moderate cleanup |
| `high` | Maximum detail | Low thresholds, minimal simplification |

## File Structure

```
outline/
├── README.md
├── pyproject.toml
├── outline/
│   ├── __init__.py
│   ├── cli.py              # Click-based CLI
│   ├── pipeline.py         # Main processing pipeline
│   ├── preprocess.py       # Image preprocessing (blur, normalise)
│   ├── edge.py             # Edge detection (Canny, adaptive)
│   ├── cleanup.py          # Morphological ops, despeckle
│   ├── vectorise.py        # Potrace wrapper
│   ├── postprocess.py      # SVG manipulation
│   └── presets.py          # Preset configurations
├── tests/
│   ├── test_pipeline.py
│   ├── test_edge.py
│   └── fixtures/           # Test images
└── examples/
    ├── photo.jpg
    ├── artwork.png
    └── expected/           # Expected outputs for comparison
```

## Implementation Notes

### Potrace Integration

Potrace expects PBM (portable bitmap) input. The wrapper should:

1. Accept numpy array from edge detection
2. Write temporary PBM file
3. Call potrace via subprocess
4. Parse SVG output
5. Clean up temporary files

```python
# Pseudocode
def vectorise(edges: np.ndarray, options: dict) -> str:
    with tempfile.NamedTemporaryFile(suffix='.pbm') as pbm:
        write_pbm(edges, pbm.name)
        result = subprocess.run([
            'potrace', pbm.name,
            '-s',  # SVG output
            '-t', str(options['turdsize']),
            '-o', '-'  # stdout
        ], capture_output=True)
        return result.stdout.decode()
```

### SVG Post-processing

The raw Potrace output uses filled paths. Convert to strokes:

1. Parse SVG (use xml.etree or svgpathtools)
2. Remove fill attributes
3. Add stroke attributes
4. Optionally simplify paths
5. Set consistent viewBox

### Error Handling

- Validate input formats before processing
- Graceful fallback if potrace unavailable (try vtracer)
- Clear error messages for common issues (corrupt image, permission denied)
- Non-zero exit codes for scripting

## Testing Strategy

1. **Unit tests**: Each pipeline stage in isolation
2. **Integration tests**: Full pipeline with fixture images
3. **Regression tests**: Compare output against known-good SVGs
4. **Performance tests**: Batch processing timing

## Future Considerations (Out of Scope for v1)

- Multiple detail levels in single output (thick outlines + fine detail)
- Region detection for selective processing
- Colour-by-number variant
- Direct PDF colouring book assembly
- Watch mode for live preview during parameter tuning

## Success Criteria

1. Process a directory of 100 mixed images without manual intervention
2. Output suitable for A4 printing at 300dpi
3. Processing time under 2 seconds per image on Apple Silicon
4. SVG file size under 500KB for typical photograph

## References

- [Potrace documentation](http://potrace.sourceforge.net/)
- [OpenCV Canny tutorial](https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html)
- [VTracer](https://github.com/visioncortex/vtracer)
- [ColouringBookML](https://github.com/BlueTurtle01/ColouringBookML) — prior art
