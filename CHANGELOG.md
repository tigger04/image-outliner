# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-01-23

### Added

- Batch processing: process entire directories with a single command
- Multiple output formats: SVG (default), PDF, and EPS
- Preset system with 6 presets: photo, artwork, sketch, low, medium, high
- CLI options for all pipeline parameters (--canny-low, --canny-high, --blur, etc.)
- Progress reporting with [n/m] indicators during batch processing
- Quiet mode (--quiet) to suppress progress output
- Verbose mode (--verbose) with timing information for each pipeline stage
- Debug mode (--keep-intermediates) to save intermediate processing files
- Morphological cleanup: close-gaps and despeckle operations
- vtracer fallback when potrace is not available (SVG only)
- Stroke width customisation (--stroke-width)
- Invert option for white lines on transparent background
- Release automation script (scripts/release.sh)

### Changed

- Exit codes now follow convention: 0=success, 1=partial failure, 2=total failure
- Improved error messages with installation instructions

## [0.1.0] - 2026-01-23

### Added

- Initial release
- Core pipeline: preprocess, edge detection, vectorisation, post-processing
- Single file processing
- Basic CLI with input/output arguments
- Canny edge detection with configurable thresholds
- Gaussian blur preprocessing
- Potrace vectorisation
- SVG post-processing (fill to stroke conversion)
