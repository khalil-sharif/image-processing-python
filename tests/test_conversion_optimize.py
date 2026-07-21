"""Unit tests for conversion and optimization services."""
from __future__ import annotations

import io

import pytest
from PIL import Image

from src.core.image_utils import ImageError, canonical_format
from src.services.conversion_service import convert
from src.services.optimization_service import optimize


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP", "TIFF", "BMP", "GIF"])
def test_convert_roundtrip(sample_image, fmt):
    data, target = convert(sample_image, fmt, quality=80)
    assert target == canonical_format(fmt)
    reopened = Image.open(io.BytesIO(data))
    assert reopened.format == canonical_format(fmt)


def test_convert_preserves_transparency(sample_rgba):
    data, _ = convert(sample_rgba, "PNG")
    reopened = Image.open(io.BytesIO(data))
    assert reopened.mode in ("RGBA", "LA", "P")


def test_convert_unsupported_format(sample_image):
    with pytest.raises(ImageError):
        convert(sample_image, "HEIF")


def test_optimize_reports_sizes(sample_image):
    original = io.BytesIO()
    sample_image.save(original, format="JPEG", quality=100)
    original_bytes = original.getvalue()
    data, result = optimize(
        Image.open(io.BytesIO(original_bytes)),
        original_size=len(original_bytes),
        quality=40,
        fmt="JPEG",
    )
    assert result.original_size == len(original_bytes)
    assert result.optimized_size == len(data)
    assert result.optimized_size <= result.original_size


def test_optimize_png_palette(sample_image):
    data, result = optimize(sample_image, original_size=99999, quality=80, fmt="PNG")
    assert result.format == "PNG"
    assert len(data) > 0
