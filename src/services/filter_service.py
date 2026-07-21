"""Colour adjustments, filters and stylistic effects."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from src.core.image_utils import ImageError
from src.schemas.operations import FilterStep, FilterType


def grayscale(image: Image.Image) -> Image.Image:
    """Convert to greyscale while keeping an RGB(A) mode for consistency."""
    has_alpha = image.mode in ("RGBA", "LA")
    gray = image.convert("L")
    out = Image.merge("RGB", (gray, gray, gray))
    if has_alpha:
        out.putalpha(image.convert("RGBA").split()[-1])
    return out


def sepia(image: Image.Image) -> Image.Image:
    """Apply a warm sepia tone."""
    gray = np.asarray(image.convert("L"), dtype=np.float32)
    r = np.clip(gray * 1.07, 0, 255)
    g = np.clip(gray * 0.74, 0, 255)
    b = np.clip(gray * 0.43, 0, 255)
    stacked = np.dstack([r, g, b]).astype(np.uint8)
    return Image.fromarray(stacked, mode="RGB")


def blur(image: Image.Image, radius: float = 2.0) -> Image.Image:
    """Gaussian blur with a configurable radius."""
    return image.filter(ImageFilter.GaussianBlur(radius=max(0.0, radius)))


def sharpen(image: Image.Image, amount: float = 2.0) -> Image.Image:
    """Unsharp mask; ``amount`` scales the sharpening percentage."""
    percent = int(max(0.0, amount) * 100)
    return image.filter(ImageFilter.UnsharpMask(radius=2, percent=percent, threshold=3))


def _enhance(image: Image.Image, enhancer_cls, amount: float) -> Image.Image:
    """Apply a Pillow enhancer where amount in [-100, 100] maps to a factor."""
    factor = 1.0 + (float(amount) / 100.0)
    factor = max(0.0, factor)
    return enhancer_cls(image).enhance(factor)


def brightness(image: Image.Image, amount: float) -> Image.Image:
    return _enhance(image, ImageEnhance.Brightness, amount)


def contrast(image: Image.Image, amount: float) -> Image.Image:
    return _enhance(image, ImageEnhance.Contrast, amount)


def saturation(image: Image.Image, amount: float) -> Image.Image:
    return _enhance(image, ImageEnhance.Color, amount)


def hue_rotate(image: Image.Image, degrees: float) -> Image.Image:
    """Rotate hue by ``degrees`` (0-360) in HSV space."""
    has_alpha = image.mode in ("RGBA", "LA")
    alpha = image.convert("RGBA").split()[-1] if has_alpha else None
    hsv = np.asarray(image.convert("HSV"), dtype=np.int16)
    shift = int(round((degrees % 360) / 360.0 * 255))
    hsv[..., 0] = (hsv[..., 0] + shift) % 256
    out = Image.fromarray(hsv.astype(np.uint8), mode="HSV").convert("RGB")
    if alpha is not None:
        out.putalpha(alpha)
    return out


def vintage(image: Image.Image) -> Image.Image:
    """A muted, warm 'vintage' look: sepia + slight contrast + vignette."""
    toned = sepia(image)
    toned = ImageEnhance.Contrast(toned).enhance(0.9)
    toned = ImageEnhance.Color(toned).enhance(0.85)
    return vignette(toned, radius=1.4)


def vignette(image: Image.Image, radius: float = 1.5) -> Image.Image:
    """Darken the corners with a radial gradient mask."""
    base = image.convert("RGB")
    w, h = base.size
    y, x = np.ogrid[:h, :w]
    cx, cy = w / 2, h / 2
    dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    max_dist = np.sqrt(cx**2 + cy**2)
    mask = 1.0 - np.clip((dist / max_dist) / max(radius, 0.1), 0, 1) ** 2
    arr = np.asarray(base, dtype=np.float32)
    arr *= mask[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), mode="RGB")


def apply_filter(image: Image.Image, step: FilterStep) -> Image.Image:
    """Dispatch a single :class:`FilterStep` to its implementation."""
    t = step.type
    if t is FilterType.grayscale:
        return grayscale(image)
    if t is FilterType.sepia:
        return sepia(image)
    if t is FilterType.blur:
        return blur(image, step.radius)
    if t is FilterType.sharpen:
        return sharpen(image, step.amount)
    if t is FilterType.brightness:
        return brightness(image, step.amount)
    if t is FilterType.contrast:
        return contrast(image, step.amount)
    if t is FilterType.saturation:
        return saturation(image, step.amount)
    if t is FilterType.hue:
        return hue_rotate(image, step.amount)
    if t is FilterType.vintage:
        return vintage(image)
    if t is FilterType.vignette:
        return vignette(image, step.radius)
    raise ImageError(f"Unknown filter: {t}")


def apply_filters(image: Image.Image, steps: list[FilterStep]) -> Image.Image:
    """Apply an ordered list of filters."""
    result = image
    for step in steps:
        result = apply_filter(result, step)
    return result
