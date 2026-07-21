"""Unit tests for core image utilities."""
from __future__ import annotations

import pytest

from src.core.image_utils import (
    ImageError,
    canonical_format,
    encode_image,
    ensure_mode,
    mime_for,
    parse_color,
)


@pytest.mark.parametrize(
    "given,expected",
    [("jpg", "JPEG"), ("JPEG", "JPEG"), (".png", "PNG"), ("tif", "TIFF")],
)
def test_canonical_format(given, expected):
    assert canonical_format(given) == expected


def test_canonical_format_invalid():
    with pytest.raises(ImageError):
        canonical_format("xyz")


def test_parse_color_hex():
    assert parse_color("#ff0000") == (255, 0, 0, 255)


def test_parse_color_tuple():
    assert parse_color((10, 20, 30)) == (10, 20, 30, 255)


def test_parse_color_invalid():
    with pytest.raises(ImageError):
        parse_color("not-a-color")


def test_ensure_mode_flattens_alpha(sample_rgba):
    out = ensure_mode(sample_rgba, "JPEG")
    assert out.mode == "RGB"


def test_ensure_mode_keeps_alpha(sample_rgba):
    out = ensure_mode(sample_rgba, "PNG")
    assert out.mode == "RGBA"


def test_encode_image_jpeg(sample_image):
    data = encode_image(sample_image, "JPEG", quality=70, progressive=True)
    assert data[:2] == b"\xff\xd8"  # JPEG SOI marker


def test_mime_for():
    assert mime_for("png") == "image/png"
    assert mime_for("webp") == "image/webp"
