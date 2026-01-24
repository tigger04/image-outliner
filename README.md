# Image Outliner

A CLI tool that converts bitmap images into clean monochrome vector outlines, perfect for colouring books, line art, and artistic applications.

## Quickstart

```bash
# Install via Homebrew
brew install tigger04/tap/image-outliner

# Compare all presets (opens HTML viewer in browser)
outline photo.jpg -o ignored.svg

# Use a specific preset
outline photo.jpg -o photo.svg --preset photo

# Batch process a directory with specific preset
outline ./photos/ -o ./outlines/ --preset medium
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

### Linux

#### Ubuntu/Debian

```bash
# Install system dependencies
sudo apt update
sudo apt install potrace python3 python3-pip python3-venv git

# Clone and build
git clone https://github.com/tigger04/image-outliner.git
cd image-outliner
make install
```

#### Fedora

```bash
# Install system dependencies
sudo dnf install potrace python3 python3-pip git

# Clone and build
git clone https://github.com/tigger04/image-outliner.git
cd image-outliner
make install
```

#### Arch Linux

```bash
# Install system dependencies
sudo pacman -S potrace python python-pip git

# Clone and build
git clone https://github.com/tigger04/image-outliner.git
cd image-outliner
make install
```

### Windows (WSL)

> **Note**: Windows support via WSL is untested. If you get it working, please let us know by opening an issue!

Install [Windows Subsystem for Linux](https://docs.microsoft.com/en-us/windows/wsl/install) with Ubuntu, then follow the Ubuntu instructions above.

```powershell
# In PowerShell (as Administrator)
wsl --install -d Ubuntu
```

After WSL is set up, open Ubuntu and follow the Linux (Ubuntu/Debian) instructions.

### From Source (General)

For any platform with Python 3.12+ and Potrace available:

```bash
# Clone the repository
git clone https://github.com/tigger04/image-outliner.git
cd image-outliner

# Install potrace via your system package manager (see above)

# Build and install (creates virtual environment automatically)
make install

# Verify installation
.venv/bin/outline --help
```

The Makefile creates a virtual environment and installs Python dependencies there. The `outline` command is available at `.venv/bin/outline`.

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
# Run all presets for comparison (default, opens HTML viewer)
outline photo.jpg -o ignored.svg

# Use specific preset for single output
outline photo.jpg -o outline.svg --preset photo

# Directory with specific preset
outline ./input/ -o ./output/ --preset medium

# Suppress browser opening
outline photo.jpg -o ignored.svg --no-browser
```

### All-Presets Comparison Mode

When no `--preset` is specified, the tool runs all 6 presets and generates an HTML comparison viewer:

```bash
outline photo.jpg -o ignored.svg
# Creates: outputs/YYYYMMDD_HHMMSS/
#   - photo-photo.svg
#   - photo-artwork.svg
#   - photo-sketch.svg
#   - photo-low.svg
#   - photo-medium.svg
#   - photo-high.svg
#   - index.html (opens in browser)
```

This helps you quickly identify which preset works best for your image.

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

Presets:
  --preset PRESET           Use specific preset (omit to run all)
  --no-browser              Don't open HTML report in browser

Edge Detection:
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

MIT. See [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Here's how you can help:

- **Bug reports**: Open an issue with steps to reproduce
- **Feature requests**: Open an issue describing the use case
- **Pull requests**: Fork, create a branch, submit a PR
- **Documentation**: Improvements to README or docs are always appreciated
- **Testing**: Try it on different platforms and report back (especially Windows/WSL!)

See [Implementation Plan](docs/implementation_plan.md) for current development status and future roadmap.

### Development Setup

```bash
# Fork and clone your fork
git clone https://github.com/YOUR_USERNAME/image-outliner.git
cd image-outliner

# Set up development environment
make dev

# Run tests
make test

# Run linter
make lint
```

All pull requests should include tests and pass the existing test suite.
