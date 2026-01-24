# ABOUTME: Preset configurations for different image types
# ABOUTME: Each preset optimises parameters for specific use cases

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Preset:
    """Configuration preset for image processing pipeline."""

    canny_low: int
    canny_high: int
    blur: int
    despeckle: int
    close_gaps: int
    simplify: float
    enhance_contrast: bool = False
    denoise: bool = False
    isolate_subject: bool = False


PRESETS: dict[str, Preset] = {
    "photo": Preset(
        canny_low=30,
        canny_high=100,
        blur=5,
        despeckle=8,
        close_gaps=2,
        simplify=1.0,
        enhance_contrast=True,
        denoise=True,
        isolate_subject=True,
    ),
    "artwork": Preset(
        canny_low=80,
        canny_high=200,
        blur=1,
        despeckle=2,
        close_gaps=0,
        simplify=0,
        enhance_contrast=False,
        denoise=False,
    ),
    "sketch": Preset(
        canny_low=50,
        canny_high=150,
        blur=2,
        despeckle=2,
        close_gaps=1,
        simplify=0.5,
        enhance_contrast=True,
        denoise=False,
    ),
    "low": Preset(
        canny_low=100,
        canny_high=200,
        blur=5,
        despeckle=10,
        close_gaps=3,
        simplify=2.0,
        enhance_contrast=False,
        denoise=True,
    ),
    "medium": Preset(
        canny_low=50,
        canny_high=150,
        blur=3,
        despeckle=4,
        close_gaps=0,
        simplify=0,
        enhance_contrast=False,
        denoise=False,
    ),
    "high": Preset(
        canny_low=30,
        canny_high=80,
        blur=1,
        despeckle=2,
        close_gaps=0,
        simplify=0,
        enhance_contrast=True,
        denoise=False,
    ),
}

DEFAULT_PRESET = "medium"


def get_config(
    preset_name: str | None = None,
    *,
    canny_low: int | None = None,
    canny_high: int | None = None,
    blur: int | None = None,
    despeckle: int | None = None,
    close_gaps: int | None = None,
    simplify: float | None = None,
    enhance_contrast: bool | None = None,
    denoise: bool | None = None,
) -> Preset:
    """Load preset and apply any CLI overrides.

    Args:
        preset_name: Name of preset to use (defaults to 'medium')
        canny_low: Override Canny low threshold
        canny_high: Override Canny high threshold
        blur: Override blur radius
        despeckle: Override despeckle threshold
        close_gaps: Override morphological closing size
        simplify: Override path simplification tolerance
        enhance_contrast: Override CLAHE contrast enhancement
        denoise: Override bilateral filter denoising

    Returns:
        Preset with any overrides applied
    """
    base = PRESETS.get(preset_name or DEFAULT_PRESET, PRESETS[DEFAULT_PRESET])

    overrides = {}
    if canny_low is not None:
        overrides["canny_low"] = canny_low
    if canny_high is not None:
        overrides["canny_high"] = canny_high
    if blur is not None:
        overrides["blur"] = blur
    if despeckle is not None:
        overrides["despeckle"] = despeckle
    if close_gaps is not None:
        overrides["close_gaps"] = close_gaps
    if simplify is not None:
        overrides["simplify"] = simplify
    if enhance_contrast is not None:
        overrides["enhance_contrast"] = enhance_contrast
    if denoise is not None:
        overrides["denoise"] = denoise

    if overrides:
        return replace(base, **overrides)
    return base
