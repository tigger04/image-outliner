# Implementation Plan

<!-- Version: 1.0 | Last updated: 2026-01-21 -->

## Overview

This document outlines the phased implementation of Image Outliner, a CLI tool for converting bitmap images to monochrome vector outlines. See [vision.md](./vision.md) for full project context.

## Phase 1: Foundation

**Goal**: Minimal working pipeline from image to SVG.

### Tasks

1. **Project scaffolding**
   - Create `pyproject.toml` with dependencies (OpenCV, Pillow, Click)
   - Set up virtual environment and Makefile targets
   - Configure Ruff for linting
   - Create package structure (`outline/`)

2. **Basic CLI skeleton** (`cli.py`)
   - Accept single input file and output path
   - Validate input file exists and is readable
   - Basic `--verbose` flag

3. **Minimal preprocessing** (`preprocess.py`)
   - Load image via Pillow
   - Convert to greyscale
   - Apply Gaussian blur (hardcoded sensible default)

4. **Basic edge detection** (`edge.py`)
   - Canny edge detection with default thresholds
   - Return binary numpy array

5. **Potrace wrapper** (`vectorise.py`)
   - Check potrace is installed
   - Write numpy array to temporary PBM
   - Call potrace subprocess
   - Return raw SVG string
   - Clean up temp files

6. **SVG output** (`postprocess.py`)
   - Parse potrace SVG output
   - Convert fills to strokes
   - Write to output file

### Success Criteria

- `outline photo.jpg -o photo.svg` produces a valid SVG
- SVG opens correctly in browser/Inkscape

### Tests

- Unit test for greyscale conversion
- Unit test for Canny edge detection (known input → expected edge map)
- Integration test: sample image through full pipeline

---

## Phase 2: Configuration

**Goal**: Expose key parameters and presets.

### Tasks

1. **CLI options** (`cli.py`)
   - `--canny-low`, `--canny-high` thresholds
   - `--blur` radius
   - `--stroke-width`
   - `--output` / `-o`

2. **Presets** (`presets.py`)
   - Define preset configurations (photo, artwork, sketch, low, medium, high)
   - `--preset` CLI flag
   - Presets override individual options unless explicitly set

3. **Cleanup stage** (`cleanup.py`)
   - Morphological closing (`--close-gaps`)
   - Despeckle / remove small regions (`--despeckle`)

4. **Path simplification** (`postprocess.py`)
   - `--simplify` tolerance parameter
   - Reduce SVG node count for smaller files

### Success Criteria

- `outline photo.jpg --preset photo` produces cleaner output than `--preset artwork`
- Different presets produce measurably different SVGs

### Tests

- Test each preset applies correct parameter values
- Test despeckle removes small regions
- Test simplification reduces path node count

---

## Phase 3: Batch Processing

**Goal**: Directory input/output with robust error handling.

### Tasks

1. **Directory handling** (`cli.py`)
   - Detect if input is file or directory
   - Create output directory if needed
   - Preserve relative paths in output
   - Glob for supported extensions (jpg, jpeg, png, webp, gif, bmp, tiff)

2. **Progress reporting**
   - File count and progress
   - Skip/fail counts
   - `--quiet` flag for scripted use

3. **Error handling**
   - Graceful skip for unreadable/corrupt files
   - Collect errors, report at end
   - Appropriate exit codes (0=success, 1=some failures, 2=all failed)

4. **Format options**
   - `--format svg|pdf|eps` (potrace supports these directly)

### Success Criteria

- Process 100-image directory without crashing
- Clear summary of processed/skipped/failed

### Tests

- Test directory traversal with nested folders
- Test skip behaviour for corrupt image
- Test exit code reflects failures

---

## Phase 4: Polish

**Goal**: Production-ready tool.

### Tasks

1. **Performance**
   - Measure processing time per image
   - Identify bottlenecks
   - Target: <2s per image on Apple Silicon

2. **Debug options**
   - `--keep-intermediates` saves edge-detected PBM
   - `--verbose` shows pipeline stage timings

3. **Fallback vectoriser**
   - Detect if potrace unavailable
   - Attempt vtracer as alternative
   - Clear error if neither available

4. **Packaging**
   - Homebrew formula for tigger04/tap
   - `make install` target (creates venv, installs deps)
   - `make release` for version bump and formula update
   - Entry point in pyproject.toml

5. **Documentation**
   - Man page or `--help` improvements
   - Example outputs in README
   - Troubleshooting guide

### Success Criteria

- `brew tap tigger04/tap && brew install image-outliner` works
- All success criteria from vision.md met

### Tests

- Performance regression test
- Test fallback vectoriser path
- E2E tests with fixture images

---

## Dependency Installation

### macOS (Homebrew) - Recommended

```bash
brew tap tigger04/tap
brew install image-outliner
```

All dependencies are handled by the formula.

### From source (all platforms)

```bash
# 1. Install potrace via system package manager
# macOS:        brew install potrace
# Ubuntu/Debian: sudo apt install potrace
# Fedora:       sudo dnf install potrace

# 2. Clone and install (creates venv automatically)
git clone https://github.com/tigoss/image-outliner.git
cd image-outliner
make install
```

**Important**: Python dependencies are installed into a project-local virtual environment. Never `pip install` globally.

### Optional

```bash
cargo install vtracer      # Alternative vectoriser
brew install imagemagick   # Format conversion fallback
```

---

## Risk Mitigations

| Risk | Mitigation |
|------|------------|
| Potrace not installed | Clear error message with install instructions; fallback to vtracer |
| Large images cause memory issues | Resize to max dimension before processing |
| SVG output too large | Default simplification; warn if output > 1MB |
| Platform-specific path issues | Use pathlib throughout; test on all platforms |

---

## Definition of Done

Each phase is complete when:

1. All listed tasks implemented
2. All tests passing
3. Documentation updated
4. Code reviewed (self-review for solo)
5. Manual test with real-world images
6. Version tagged (0.1.0, 0.2.0, 0.3.0, 1.0.0)
