# Image Outliner

A CLI tool that converts bitmap images into clean monochrome vector outlines, perfect for colouring books, line art, and artistic applications.

## Quickstart

```bash
# Install via Homebrew
brew install tigger04/tap/image-outliner

# Convert a single image
outline photo.jpg -o photo.svg

# Batch process a directory
outline ./photos/ -o ./outlines/
```

## Features

- **Batch processing**: Convert entire directories with a single command
- **Presets**: Optimised settings for photos, artwork, and sketches
- **Tuneable**: Fine-grained control over edge detection and cleanup
- **Scriptable**: Pure CLI with sensible exit codes
- **Cross-platform**: macOS, Linux, Windows

## Installation

### macOS (Homebrew)

```bash
brew install tigger04/tap/image-outliner
```

This installs all dependencies (Python, Potrace, OpenCV, Pillow) automatically.

### From source (other platforms)

```bash
git clone https://github.com/tigoss/image-outliner.git
cd image-outliner

# Install potrace via system package manager
# Ubuntu/Debian: sudo apt install potrace
# Fedora: sudo dnf install potrace
# Arch: sudo pacman -S potrace

# Set up Python environment (never install globally)
make install
```

The Makefile creates a virtual environment and installs Python dependencies there.

### Dependencies

| Tool | Purpose | Install |
|------|---------|---------|
| Python 3.12+ | Runtime | Via Homebrew or pyenv |
| Potrace | Vectorisation | System package |
| OpenCV | Edge detection | venv (automatic) |
| Pillow | Image I/O | venv (automatic) |

### Development Dependencies

| Tool | Purpose | Install |
|------|---------|---------|
| timg | Terminal image viewer | `brew install timg` |
| ImageMagick | SVG to PNG conversion | `brew install imagemagick` |

After tests run, sample outputs are converted to PNG and displayed in the terminal for visual verification.

## Usage

### Basic

```bash
# Single file
outline input.jpg -o output.svg

# Directory (maintains structure)
outline ./input/ -o ./output/

# With preset
outline photo.jpg -o outline.svg --preset photo
```

### Presets

| Preset | Best for |
|--------|----------|
| `photo` | Photographs with complex backgrounds |
| `artwork` | Clean illustrations, logos |
| `sketch` | Pencil drawings, scanned sketches |
| `low` | Bold outlines only |
| `medium` | Balanced (default) |
| `high` | Maximum detail retention |

### Options

```
Input/Output:
  INPUT                     File or directory
  -o, --output PATH         Output file or directory
  -f, --format FORMAT       svg (default), pdf, eps

Edge Detection:
  --preset PRESET           Preset configuration
  --canny-low INT           Low threshold (default: 50)
  --canny-high INT          High threshold (default: 150)
  --blur INT                Blur radius in pixels (default: 3)

Cleanup:
  --despeckle INT           Remove regions < N pixels (default: 4)
  --close-gaps INT          Morphological closing size (default: 0)

Output:
  --stroke-width FLOAT      SVG stroke width (default: 1.0)
  --simplify FLOAT          Path simplification tolerance (default: 0)
  --invert                  White lines on transparent background

Debug:
  --keep-intermediates      Save intermediate files
  --verbose                 Print processing details
  -h, --help                Show this help
```

## How It Works

```
INPUT (jpg/png/webp)
     ↓
Preprocessing (greyscale, blur, normalise)
     ↓
Edge Detection (Canny algorithm)
     ↓
Cleanup (despeckle, close gaps)
     ↓
Vectorisation (Potrace)
     ↓
Post-processing (stroke conversion, simplification)
     ↓
OUTPUT (svg)
```

## Project Structure

```
image-outliner/
├── README.md
├── Makefile
├── pyproject.toml
├── outline/
│   ├── __init__.py
│   ├── cli.py              # CLI entry point
│   ├── pipeline.py         # Processing pipeline
│   ├── preprocess.py       # Image preprocessing
│   ├── edge.py             # Edge detection
│   ├── cleanup.py          # Morphological operations
│   ├── vectorise.py        # Potrace wrapper
│   ├── postprocess.py      # SVG manipulation
│   └── presets.py          # Preset configurations
├── tests/
│   └── ...
├── docs/
│   ├── vision.md           # Project vision and goals
│   └── implementation_plan.md
└── examples/
    └── ...
```

## Documentation

- [Vision](docs/vision.md) - Project goals and technical approach
- [Implementation Plan](docs/implementation_plan.md) - Development roadmap

## Development

```bash
# Set up development environment
make dev

# Run tests
make test

# Lint
make lint

# Build
make build
```

### Test Results

Test results are displayed in the terminal when running `make test`. The test suite uses pytest, which outputs:
- Pass/fail status for each test
- Assertion details for failures
- Coverage summary (if configured)

For verbose output with individual test names:

```bash
.venv/bin/pytest -v
```

For a specific test file:

```bash
.venv/bin/pytest tests/test_preprocess.py -v
```

## Troubleshooting

### "potrace: command not found"

If installed via Homebrew tap, potrace is included automatically. For manual installs:

```bash
# macOS
brew install potrace

# Ubuntu/Debian
sudo apt install potrace

# Fedora
sudo dnf install potrace
```

### Output has too much noise

Try the `photo` preset which applies more aggressive cleanup:

```bash
outline noisy-image.jpg -o clean.svg --preset photo
```

Or increase despeckle manually:

```bash
outline image.jpg -o output.svg --despeckle 10 --blur 5
```

### Lines are too thick/thin

Adjust stroke width:

```bash
outline image.jpg -o output.svg --stroke-width 2.0
```

## Licence

MIT

## Contributing

Issues and pull requests welcome. See [Implementation Plan](docs/implementation_plan.md) for current development status.
