"""Shared pytest fixtures: in-memory sample images and a TestClient."""
from __future__ import annotations

import io

import pytest
from PIL import Image, ImageDraw


def _make_image(size=(200, 150), color=(120, 60, 200), mode="RGB") -> Image.Image:
    """Build a deterministic test image with a couple of shapes."""
    img = Image.new(mode, size, color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 80, 80], fill=(255, 255, 0))
    draw.ellipse([100, 40, 170, 110], fill=(0, 200, 255))
    return img


@pytest.fixture
def sample_image() -> Image.Image:
    return _make_image()


@pytest.fixture
def sample_rgba() -> Image.Image:
    img = _make_image(mode="RGBA")
    img.putalpha(200)
    return img


def image_bytes(image: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def png_bytes(sample_image) -> bytes:
    return image_bytes(sample_image, "PNG")


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from src.main import app

    return TestClient(app)
