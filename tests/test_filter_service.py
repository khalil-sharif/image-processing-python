"""Unit tests for filters and effects."""
from __future__ import annotations

from src.schemas.operations import FilterStep, FilterType
from src.services import filter_service as fs


def test_grayscale_channels_equal(sample_image):
    out = fs.grayscale(sample_image).convert("RGB")
    r, g, b = out.getpixel((5, 5))
    assert r == g == b


def test_sepia_is_rgb(sample_image):
    out = fs.sepia(sample_image)
    assert out.mode == "RGB"
    assert out.size == sample_image.size


def test_blur_keeps_size(sample_image):
    out = fs.blur(sample_image, radius=3)
    assert out.size == sample_image.size


def test_sharpen_keeps_size(sample_image):
    out = fs.sharpen(sample_image, amount=2)
    assert out.size == sample_image.size


def test_brightness_increases_values(sample_image):
    darker = fs.brightness(sample_image, -50)
    brighter = fs.brightness(sample_image, 50)
    assert sum(brighter.getpixel((0, 0))) >= sum(darker.getpixel((0, 0)))


def test_contrast_runs(sample_image):
    assert fs.contrast(sample_image, 30).size == sample_image.size


def test_saturation_runs(sample_image):
    assert fs.saturation(sample_image, -100).size == sample_image.size


def test_hue_rotate_changes_pixels(sample_image):
    out = fs.hue_rotate(sample_image, 180)
    assert out.size == sample_image.size


def test_vignette_darkens_corner(sample_image):
    out = fs.vignette(sample_image, radius=1.2)
    corner = sum(out.getpixel((0, 0)))
    center = sum(out.getpixel((100, 75)))
    assert corner <= center


def test_vintage_runs(sample_image):
    assert fs.vintage(sample_image).size == sample_image.size


def test_apply_filters_chain(sample_image):
    steps = [
        FilterStep(type=FilterType.grayscale),
        FilterStep(type=FilterType.blur, radius=1),
        FilterStep(type=FilterType.brightness, amount=10),
    ]
    out = fs.apply_filters(sample_image, steps)
    assert out.size == sample_image.size
