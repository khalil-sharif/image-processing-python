"""Text and image watermark overlays."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from src.core.image_utils import parse_color
from src.schemas.operations import WatermarkPosition


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a scalable TrueType font, falling back to the bitmap default."""
    for candidate in (
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _placements(
    base_size: tuple[int, int],
    overlay_size: tuple[int, int],
    position: WatermarkPosition,
    margin: int = 16,
) -> list[tuple[int, int]]:
    """Return one or more top-left coordinates for the overlay."""
    bw, bh = base_size
    ow, oh = overlay_size

    if position is WatermarkPosition.tiled:
        coords = []
        step_x = ow + margin * 2
        step_y = oh + margin * 2
        for y in range(0, bh, step_y):
            for x in range(0, bw, step_x):
                coords.append((x, y))
        return coords

    lookup = {
        WatermarkPosition.center: ((bw - ow) // 2, (bh - oh) // 2),
        WatermarkPosition.top_left: (margin, margin),
        WatermarkPosition.top_right: (bw - ow - margin, margin),
        WatermarkPosition.bottom_left: (margin, bh - oh - margin),
        WatermarkPosition.bottom_right: (bw - ow - margin, bh - oh - margin),
    }
    return [lookup[position]]


def add_text_watermark(
    image: Image.Image,
    text: str,
    font_size: int = 48,
    color: str = "#ffffff",
    opacity: float = 0.5,
    position: WatermarkPosition = WatermarkPosition.bottom_right,
    rotation: float = 0.0,
) -> Image.Image:
    """Overlay a text watermark and return an RGBA image."""
    base = image.convert("RGBA")
    font = _load_font(font_size)

    # Render the text onto its own transparent tile so we can rotate it.
    dummy = Image.new("RGBA", (1, 1))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tile = Image.new("RGBA", (tw + 8, th + 8), (0, 0, 0, 0))
    r, g, b, _ = parse_color(color)
    alpha = int(max(0.0, min(1.0, opacity)) * 255)
    ImageDraw.Draw(tile).text((4 - bbox[0], 4 - bbox[1]), text, font=font, fill=(r, g, b, alpha))
    if rotation:
        tile = tile.rotate(rotation, expand=True, resample=Image.BICUBIC)

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    for x, y in _placements(base.size, tile.size, position):
        overlay.alpha_composite(tile, (x, y))
    return Image.alpha_composite(base, overlay)


def add_image_watermark(
    image: Image.Image,
    logo: Image.Image,
    opacity: float = 0.5,
    position: WatermarkPosition = WatermarkPosition.bottom_right,
    scale: float = 0.2,
) -> Image.Image:
    """Overlay a (scaled, opacity-adjusted) logo watermark."""
    base = image.convert("RGBA")
    mark = logo.convert("RGBA")

    target_w = max(1, int(base.width * scale))
    ratio = target_w / mark.width
    mark = mark.resize((target_w, max(1, int(mark.height * ratio))), Image.LANCZOS)

    if opacity < 1.0:
        alpha = mark.split()[-1].point(lambda a: int(a * max(0.0, min(1.0, opacity))))
        mark.putalpha(alpha)

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    for x, y in _placements(base.size, mark.size, position):
        overlay.alpha_composite(mark, (x, y))
    return Image.alpha_composite(base, overlay)
