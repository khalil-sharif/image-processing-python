"""Format conversion between the supported image codecs."""
from __future__ import annotations

from PIL import Image

from src.core.image_utils import canonical_format, encode_image


def convert(
    image: Image.Image,
    fmt: str,
    quality: int = 85,
    strip_metadata: bool = True,
) -> tuple[bytes, str]:
    """Convert an image to ``fmt`` and return ``(bytes, canonical_format)``.

    Transparency is preserved for formats that support an alpha channel and
    flattened onto white otherwise (handled in :func:`encode_image`).
    """
    target = canonical_format(fmt)
    data = encode_image(
        image,
        target,
        quality=quality,
        optimize=True,
        strip_metadata=strip_metadata,
    )
    return data, target
