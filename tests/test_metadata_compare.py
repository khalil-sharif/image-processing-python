"""Unit tests for metadata extraction and SSIM comparison."""
from __future__ import annotations

from src.services.compare_service import compute_ssim
from src.services.filter_service import blur
from src.services.metadata_service import extract_metadata, strip_metadata


def test_extract_metadata_basic_fields(sample_image):
    meta = extract_metadata(sample_image)
    assert meta["width"] == sample_image.width
    assert meta["height"] == sample_image.height
    assert "exif" in meta
    assert "gps" in meta


def test_strip_metadata_removes_exif(sample_image):
    clean = strip_metadata(sample_image)
    assert not clean.getexif()
    assert clean.size == sample_image.size


def test_ssim_identical_is_one(sample_image):
    result = compute_ssim(sample_image, sample_image)
    assert result.ssim >= 0.9999
    assert result.identical is True


def test_ssim_blurred_less_than_one(sample_image):
    blurred = blur(sample_image, radius=4)
    result = compute_ssim(sample_image, blurred)
    assert result.ssim < 0.9999
    assert result.identical is False


def test_ssim_resizes_mismatched(sample_image):
    smaller = sample_image.resize((100, 75))
    result = compute_ssim(sample_image, smaller)
    assert 0.0 <= result.ssim <= 1.0
