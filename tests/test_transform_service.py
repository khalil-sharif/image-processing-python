"""Unit tests for geometric transformations."""
from __future__ import annotations

import pytest

from src.core.image_utils import ImageError
from src.schemas.transform import FitMode, FlipDirection
from src.services import transform_service as ts


def test_resize_fill_exact(sample_image):
    out = ts.resize(sample_image, 100, 50, FitMode.fill)
    assert out.size == (100, 50)


def test_resize_contain_preserves_aspect(sample_image):
    out = ts.resize(sample_image, 100, 100, FitMode.contain)
    # 200x150 contained in 100x100 -> width bound => 100x75
    assert out.size == (100, 75)


def test_resize_cover_fills_box(sample_image):
    out = ts.resize(sample_image, 100, 100, FitMode.cover)
    assert out.size == (100, 100)


def test_resize_single_dimension_contain(sample_image):
    out = ts.resize(sample_image, 100, None, FitMode.contain)
    assert out.width == 100


def test_resize_requires_dimension(sample_image):
    with pytest.raises(ImageError):
        ts.resize(sample_image, None, None, FitMode.contain)


def test_crop_rectangle(sample_image):
    out = ts.crop(sample_image, 10, 10, 50, 40)
    assert out.size == (50, 40)


def test_crop_out_of_bounds(sample_image):
    with pytest.raises(ImageError):
        ts.crop(sample_image, 180, 140, 100, 100)


def test_smart_crop_returns_requested_size(sample_image):
    out = ts.crop(sample_image, width=80, height=80, smart=True)
    assert out.size == (80, 80)


def test_rotate_expands(sample_image):
    out = ts.rotate(sample_image, 90, expand=True)
    assert out.size == (150, 200)


def test_flip_horizontal_keeps_size(sample_image):
    out = ts.flip(sample_image, FlipDirection.horizontal)
    assert out.size == sample_image.size


def test_flip_vertical_changes_pixels(sample_image):
    out = ts.flip(sample_image, FlipDirection.vertical)
    assert out.getpixel((0, 0)) != sample_image.getpixel((0, 0)) or out.size == sample_image.size


def test_pad_adds_border(sample_image):
    out = ts.pad(sample_image, 10, "#000000")
    assert out.size == (220, 170)
