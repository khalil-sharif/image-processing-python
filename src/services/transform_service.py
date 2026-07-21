"""Geometric transformations: resize, crop, rotate, flip, pad."""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image, ImageOps

from src.core.image_utils import ImageError, parse_color, pil_to_cv
from src.schemas.transform import FitMode, FlipDirection


def resize(
    image: Image.Image,
    width: int | None,
    height: int | None,
    fit: FitMode = FitMode.contain,
) -> Image.Image:
    """Resize using one of three fit strategies.

    ``cover``   - fill the box, cropping overflow (like CSS object-fit: cover).
    ``contain`` - fit inside the box preserving aspect ratio.
    ``fill``    - stretch exactly to width x height, ignoring aspect ratio.
    """
    if not width and not height:
        raise ImageError("resize requires at least one of width/height")

    orig_w, orig_h = image.size
    if fit is FitMode.fill:
        target_w = width or orig_w
        target_h = height or orig_h
        return image.resize((target_w, target_h), Image.LANCZOS)

    if fit is FitMode.contain:
        # If one dimension is missing, derive it from the aspect ratio.
        if width and not height:
            height = max(1, round(orig_h * width / orig_w))
        elif height and not width:
            width = max(1, round(orig_w * height / orig_h))
        result = image.copy()
        result.thumbnail((width, height), Image.LANCZOS)
        return result

    # cover
    target_w = width or orig_w
    target_h = height or orig_h
    return ImageOps.fit(image, (target_w, target_h), Image.LANCZOS)


def crop(
    image: Image.Image,
    x: int | None = None,
    y: int | None = None,
    width: int | None = None,
    height: int | None = None,
    smart: bool = False,
) -> Image.Image:
    """Crop a rectangle, or perform a saliency-based smart crop."""
    if smart:
        return _smart_crop(image, width, height)

    if None in (x, y, width, height):
        raise ImageError("crop requires x, y, width, height (or smart=true)")

    box = (x, y, x + width, y + height)
    if box[2] > image.width or box[3] > image.height:
        raise ImageError("crop rectangle exceeds image bounds")
    return image.crop(box)


def _smart_crop(
    image: Image.Image, width: int | None, height: int | None
) -> Image.Image:
    """Center a crop around the most salient region of the image."""
    target_w = width or image.width // 2
    target_h = height or image.height // 2
    target_w = min(target_w, image.width)
    target_h = min(target_h, image.height)

    cx, cy = _saliency_center(image)
    left = int(round(cx - target_w / 2))
    top = int(round(cy - target_h / 2))
    left = max(0, min(left, image.width - target_w))
    top = max(0, min(top, image.height - target_h))
    return image.crop((left, top, left + target_w, top + target_h))


def _saliency_center(image: Image.Image) -> tuple[float, float]:
    """Return the (x, y) centroid of the salient region, with fallbacks."""
    cv_img = pil_to_cv(image)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)

    # Prefer a face if we find one.
    try:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        face_cascade = cv2.CascadeClassifier(cascade_path)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5)
        if len(faces) > 0:
            fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
            return fx + fw / 2, fy + fh / 2
    except Exception:  # noqa: BLE001 - cascade may be unavailable
        pass

    # Fall back to spectral-residual saliency.
    try:
        saliency = cv2.saliency.StaticSaliencySpectralResidual_create()
        success, sal_map = saliency.computeSaliency(cv_img)
        if success:
            sal_map = (sal_map * 255).astype(np.uint8)
            moments = cv2.moments(sal_map)
            if moments["m00"] != 0:
                return moments["m10"] / moments["m00"], moments["m01"] / moments["m00"]
    except Exception:  # noqa: BLE001 - saliency module is optional in cv2
        pass

    # Last resort: geometric center.
    return image.width / 2, image.height / 2


def rotate(image: Image.Image, degrees: float, expand: bool = True) -> Image.Image:
    """Rotate counter-clockwise, optionally expanding the canvas."""
    return image.rotate(degrees, expand=expand, resample=Image.BICUBIC)


def flip(image: Image.Image, direction: FlipDirection) -> Image.Image:
    """Mirror horizontally or vertically."""
    if direction is FlipDirection.horizontal:
        return ImageOps.mirror(image)
    return ImageOps.flip(image)


def pad(image: Image.Image, size: int, color: str = "#00000000") -> Image.Image:
    """Add a uniform border of ``size`` pixels in the given colour."""
    fill = parse_color(color)
    base = image.convert("RGBA")
    return ImageOps.expand(base, border=size, fill=fill)
