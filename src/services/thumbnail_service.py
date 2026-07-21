"""Thumbnail generation, optionally with saliency-aware smart cropping."""
from __future__ import annotations

from PIL import Image

from src.services.transform_service import _smart_crop


def generate_thumbnails(
    image: Image.Image,
    sizes: list[int],
    smart: bool = True,
) -> dict[int, Image.Image]:
    """Return a square thumbnail for each requested size.

    When ``smart`` is set, the crop is centred on the salient region (face or
    saliency map) before down-scaling; otherwise a plain centre crop is used.
    """
    thumbs: dict[int, Image.Image] = {}
    for size in sorted(set(sizes)):
        side = min(image.width, image.height)
        if smart:
            square = _smart_crop(image, side, side)
        else:
            left = (image.width - side) // 2
            top = (image.height - side) // 2
            square = image.crop((left, top, left + side, top + side))
        thumbs[size] = square.resize((size, size), Image.LANCZOS)
    return thumbs
