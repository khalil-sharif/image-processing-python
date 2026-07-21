"""AI-powered background removal via rembg (U2Net)."""
from __future__ import annotations

import io
from functools import lru_cache

from PIL import Image

from src.config import settings
from src.core.image_utils import parse_color


@lru_cache
def _get_session():
    """Lazily create and cache a rembg session for the configured model.

    Imported lazily so the rest of the API works even if the heavy rembg /
    onnxruntime stack is not installed in a given environment.
    """
    from rembg import new_session

    return new_session(settings.rembg_model)


def remove_background(
    image: Image.Image,
    background_color: str | None = None,
) -> Image.Image:
    """Remove the background, returning a transparent PNG-ready RGBA image.

    If ``background_color`` is given, the cut-out is composited over a solid
    fill of that colour instead of leaving transparency.
    """
    from rembg import remove

    buf = io.BytesIO()
    image.convert("RGBA").save(buf, format="PNG")
    cut = remove(buf.getvalue(), session=_get_session())
    result = Image.open(io.BytesIO(cut)).convert("RGBA")

    if background_color:
        fill = parse_color(background_color)
        canvas = Image.new("RGBA", result.size, fill)
        canvas.alpha_composite(result)
        return canvas
    return result


def replace_background(image: Image.Image, background: Image.Image) -> Image.Image:
    """Remove the subject's background and composite it over a custom image."""
    subject = remove_background(image)
    bg = background.convert("RGBA").resize(subject.size, Image.LANCZOS)
    bg.alpha_composite(subject)
    return bg
