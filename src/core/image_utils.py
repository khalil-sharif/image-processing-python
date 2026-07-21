"""Low-level helpers for loading, validating and serialising images."""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageColor

from src.config import settings

# Formats that keep an alpha channel.
ALPHA_FORMATS = {"PNG", "WEBP", "GIF", "TIFF"}

# Map user-facing names / extensions to canonical Pillow format identifiers.
FORMAT_ALIASES = {
    "JPG": "JPEG",
    "JPEG": "JPEG",
    "PNG": "PNG",
    "WEBP": "WEBP",
    "AVIF": "AVIF",
    "TIFF": "TIFF",
    "TIF": "TIFF",
    "BMP": "BMP",
    "GIF": "GIF",
}

MIME_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "AVIF": "image/avif",
    "TIFF": "image/tiff",
    "BMP": "image/bmp",
    "GIF": "image/gif",
}


class ImageError(ValueError):
    """Raised when an image cannot be decoded or a request is invalid."""


def canonical_format(fmt: str) -> str:
    """Normalise a user-supplied format name to a Pillow format id."""
    key = fmt.strip().upper().lstrip(".")
    if key not in FORMAT_ALIASES:
        raise ImageError(f"Unsupported format: {fmt!r}")
    return FORMAT_ALIASES[key]


def load_image(data: bytes) -> Image.Image:
    """Decode raw bytes into a Pillow image, validating size and type."""
    if not data:
        raise ImageError("Empty image payload")
    if len(data) > settings.max_upload_bytes:
        raise ImageError(
            f"Image exceeds max upload size of {settings.max_upload_bytes} bytes"
        )
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as exc:  # noqa: BLE001 - surface a clean API error
        raise ImageError(f"Could not decode image: {exc}") from exc
    return image


def parse_color(value: str | tuple[int, ...]) -> tuple[int, int, int, int]:
    """Parse a colour given as a hex/name string or RGB(A) tuple into RGBA."""
    if isinstance(value, (tuple, list)):
        parts = tuple(int(c) for c in value)
        if len(parts) == 3:
            return (*parts, 255)
        if len(parts) == 4:
            return parts  # type: ignore[return-value]
        raise ImageError("Colour tuple must have 3 or 4 components")
    try:
        rgba = ImageColor.getcolor(value, "RGBA")
    except ValueError as exc:
        raise ImageError(f"Invalid colour: {value!r}") from exc
    return rgba  # type: ignore[return-value]


def ensure_mode(image: Image.Image, target_format: str) -> Image.Image:
    """Convert an image into a mode compatible with the target format."""
    if target_format in ALPHA_FORMATS:
        return image.convert("RGBA") if image.mode != "RGBA" else image
    # Flatten transparency onto white for formats without alpha.
    if image.mode in ("RGBA", "LA", "P"):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[-1])
        return background
    return image.convert("RGB") if image.mode != "RGB" else image


def encode_image(
    image: Image.Image,
    fmt: str,
    quality: int | None = None,
    *,
    progressive: bool = False,
    optimize: bool = False,
    strip_metadata: bool = True,
    extra: dict | None = None,
) -> bytes:
    """Serialise a Pillow image to bytes in the requested format."""
    target = canonical_format(fmt)
    prepared = ensure_mode(image, target)

    save_kwargs: dict = dict(extra or {})
    if not strip_metadata and "exif" in image.info:
        save_kwargs["exif"] = image.info["exif"]

    if target in ("JPEG", "WEBP", "AVIF"):
        save_kwargs["quality"] = 85 if quality is None else int(quality)
    if target == "JPEG":
        save_kwargs["progressive"] = progressive
        save_kwargs["optimize"] = optimize
        save_kwargs.setdefault("subsampling", "4:2:0")
    if target == "PNG":
        save_kwargs["optimize"] = optimize

    buffer = io.BytesIO()
    try:
        prepared.save(buffer, format=target, **save_kwargs)
    except (KeyError, OSError) as exc:
        raise ImageError(
            f"Encoding to {target} failed (missing codec?): {exc}"
        ) from exc
    return buffer.getvalue()


def pil_to_cv(image: Image.Image) -> np.ndarray:
    """Convert a Pillow image to an OpenCV BGR ndarray."""
    rgb = np.array(image.convert("RGB"))
    return rgb[:, :, ::-1].copy()


def cv_to_pil(array: np.ndarray) -> Image.Image:
    """Convert an OpenCV BGR ndarray back to a Pillow image."""
    rgb = array[:, :, ::-1]
    return Image.fromarray(rgb)


def mime_for(fmt: str) -> str:
    """Return the MIME type for a canonical format id."""
    return MIME_TYPES.get(canonical_format(fmt), "application/octet-stream")
