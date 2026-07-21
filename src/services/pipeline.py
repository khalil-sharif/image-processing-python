"""The configurable transformation pipeline.

Each step is a ``{type, params}`` object validated into a Pydantic model. The
pipeline applies them in order, which lets a single request chain e.g.
resize -> rotate -> pad -> filter.
"""
from __future__ import annotations

from PIL import Image

from src.core.image_utils import ImageError
from src.schemas.transform import (
    CropStep,
    FlipStep,
    PadStep,
    ResizeStep,
    RotateStep,
    TransformStep,
)
from src.services import transform_service as ts


def apply_step(image: Image.Image, step: TransformStep) -> Image.Image:
    """Apply a single transformation step."""
    if isinstance(step, ResizeStep):
        return ts.resize(image, step.width, step.height, step.fit)
    if isinstance(step, CropStep):
        return ts.crop(image, step.x, step.y, step.width, step.height, step.smart)
    if isinstance(step, RotateStep):
        return ts.rotate(image, step.degrees, step.expand)
    if isinstance(step, FlipStep):
        return ts.flip(image, step.direction)
    if isinstance(step, PadStep):
        return ts.pad(image, step.size, step.color)
    raise ImageError(f"Unsupported pipeline step: {type(step).__name__}")


def run_pipeline(image: Image.Image, steps: list[TransformStep]) -> Image.Image:
    """Run an ordered list of transformation steps and return the result."""
    result = image
    for step in steps:
        result = apply_step(result, step)
    return result
