# ABOUTME: Saliency detection for subject isolation in photos
# ABOUTME: Applies selective blur to suppress background while preserving subject edges

import cv2
import numpy as np


def compute_saliency_mask(image: np.ndarray, blur_size: int = 5) -> np.ndarray:
    """Compute a saliency mask identifying the main subject.

    Uses a simple frequency-based saliency detection that works with standard OpenCV.
    Based on spectral residual approach but implemented without opencv-contrib.

    Args:
        image: Greyscale input image
        blur_size: Blur kernel size for smoothing the saliency map

    Returns:
        Saliency mask (0-255) where higher values indicate subject regions
    """
    # Convert to float for FFT
    img_float = image.astype(np.float32) / 255.0

    # Compute log amplitude spectrum
    fft = np.fft.fft2(img_float)
    log_amplitude = np.log(np.abs(fft) + 1e-10)

    # Compute spectral residual (difference from smoothed spectrum)
    blur_kernel = blur_size if blur_size % 2 == 1 else blur_size + 1
    smoothed = cv2.blur(log_amplitude, (blur_kernel, blur_kernel))
    spectral_residual = log_amplitude - smoothed

    # Reconstruct saliency map
    phase = np.angle(fft)
    saliency_fft = np.exp(spectral_residual) * np.exp(1j * phase)
    saliency_map = np.abs(np.fft.ifft2(saliency_fft)) ** 2

    # Smooth and normalize
    saliency_map = cv2.GaussianBlur(saliency_map.astype(np.float32), (blur_kernel, blur_kernel), 0)
    saliency_map = cv2.normalize(saliency_map, None, 0, 255, cv2.NORM_MINMAX)

    return saliency_map.astype(np.uint8)


def suppress_background(
    image: np.ndarray,
    saliency_mask: np.ndarray,
    blur_strength: int = 15,
    threshold: float = 0.3,
) -> np.ndarray:
    """Apply selective blur to suppress background regions.

    Blurs areas with low saliency while preserving high-saliency subject areas.

    Args:
        image: Greyscale input image
        saliency_mask: Saliency map (0-255)
        blur_strength: Bilateral filter diameter for background blur
        threshold: Saliency threshold (0-1) below which to apply blur

    Returns:
        Image with background suppressed
    """
    # Normalize mask to 0-1 range
    mask_normalized = saliency_mask.astype(np.float32) / 255.0

    # Create heavily blurred version for background
    blur_strength = blur_strength if blur_strength % 2 == 1 else blur_strength + 1
    blurred = cv2.bilateralFilter(image, blur_strength, 75, 75)

    # Create soft blend mask based on saliency
    # Low saliency = more blur, high saliency = original
    blend_mask = np.clip((mask_normalized - threshold) / (1.0 - threshold), 0, 1)

    # Blend original and blurred based on saliency (keep as 2D arrays)
    result = (image.astype(np.float32) * blend_mask +
              blurred.astype(np.float32) * (1 - blend_mask))

    return result.astype(np.uint8)


def isolate_subject(
    image: np.ndarray,
    saliency_blur: int = 21,
    background_blur: int = 15,
    threshold: float = 0.25,
) -> np.ndarray:
    """Apply saliency-guided subject isolation to an image.

    Combines saliency detection and background suppression in one step.

    Args:
        image: Greyscale input image
        saliency_blur: Blur size for smoothing saliency map
        background_blur: Blur strength for background suppression
        threshold: Saliency threshold for blend

    Returns:
        Image with subject isolated and background suppressed
    """
    saliency_mask = compute_saliency_mask(image, blur_size=saliency_blur)
    result = suppress_background(
        image,
        saliency_mask,
        blur_strength=background_blur,
        threshold=threshold,
    )
    return result
