"""Unit tests for the transformation pipeline orchestrator."""
from __future__ import annotations

from pydantic import TypeAdapter

from src.schemas.transform import TransformStep
from src.services.pipeline import run_pipeline

_ADAPTER = TypeAdapter(list[TransformStep])


def test_pipeline_chains_steps(sample_image):
    steps = _ADAPTER.validate_python(
        [
            {"type": "resize", "width": 100, "height": 100, "fit": "fill"},
            {"type": "rotate", "degrees": 90, "expand": True},
            {"type": "flip", "direction": "horizontal"},
        ]
    )
    out = run_pipeline(sample_image, steps)
    assert out.size == (100, 100)


def test_pipeline_empty_is_identity(sample_image):
    out = run_pipeline(sample_image, [])
    assert out.size == sample_image.size


def test_pipeline_pad_then_crop(sample_image):
    steps = _ADAPTER.validate_python(
        [
            {"type": "pad", "size": 10, "color": "#ffffff"},
            {"type": "crop", "x": 0, "y": 0, "width": 50, "height": 50},
        ]
    )
    out = run_pipeline(sample_image, steps)
    assert out.size == (50, 50)
