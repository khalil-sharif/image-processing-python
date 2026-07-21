"""Lossy/lossless optimisation to reduce file size."""
from __future__ import annotations

from PIL import Image

from src.core.image_utils import canonical_format, encode_image
from src.schemas.operations import OptimizeResult


def optimize(
    image: Image.Image,
    original_size: int,
    quality: int = 80,
    progressive: bool = True,
    strip_metadata: bool = True,
    fmt: str | None = None,
) -> tuple[bytes, OptimizeResult]:
    """Compress an image and report the size reduction.

    JPEG   -> progressive encoding + chroma subsampling + quality.
    PNG    -> palette quantisation when it has few colours + optimise pass.
    WebP   -> quality-based re-encode.
    """
    target = canonical_format(fmt) if fmt else (image.format or "JPEG").upper()
    target = canonical_format(target)

    work = image
    extra: dict = {}
    if target == "PNG":
        # Quantise to a palette when that does not obviously hurt quality.
        colors = work.convert("RGBA").getcolors(maxcolors=256)
        if colors is not None:
            work = work.convert("P", palette=Image.ADAPTIVE, colors=256)

    data = encode_image(
        work,
        target,
        quality=quality,
        progressive=progressive,
        optimize=True,
        strip_metadata=strip_metadata,
        extra=extra,
    )

    optimized_size = len(data)
    ratio = (optimized_size / original_size) if original_size else 1.0
    result = OptimizeResult(
        original_size=original_size,
        optimized_size=optimized_size,
        ratio=round(ratio, 4),
        format=target,
    )
    return data, result
