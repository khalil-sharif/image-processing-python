"""Unit tests for watermark and thumbnail services."""
from __future__ import annotations

from PIL import Image

from src.schemas.operations import WatermarkPosition
from src.services.thumbnail_service import generate_thumbnails
from src.services.watermark_service import add_image_watermark, add_text_watermark


def test_text_watermark_returns_rgba(sample_image):
    out = add_text_watermark(sample_image, "© test", position=WatermarkPosition.center)
    assert out.mode == "RGBA"
    assert out.size == sample_image.size


def test_text_watermark_tiled(sample_image):
    out = add_text_watermark(sample_image, "x", position=WatermarkPosition.tiled)
    assert out.size == sample_image.size


def test_text_watermark_rotation(sample_image):
    out = add_text_watermark(sample_image, "diag", rotation=45)
    assert out.size == sample_image.size


def test_image_watermark_scale(sample_image):
    logo = Image.new("RGBA", (50, 50), (255, 0, 0, 255))
    out = add_image_watermark(sample_image, logo, opacity=0.5, scale=0.3)
    assert out.size == sample_image.size


def test_generate_thumbnails_sizes(sample_image):
    thumbs = generate_thumbnails(sample_image, [32, 64, 128], smart=False)
    assert set(thumbs.keys()) == {32, 64, 128}
    assert thumbs[64].size == (64, 64)


def test_generate_thumbnails_smart(sample_image):
    thumbs = generate_thumbnails(sample_image, [100], smart=True)
    assert thumbs[100].size == (100, 100)
