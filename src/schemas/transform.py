"""Request/response schemas for the transformation pipeline."""
from __future__ import annotations

from enum import Enum
from typing import Literal, Union

from pydantic import BaseModel, Field


class FitMode(str, Enum):
    cover = "cover"
    contain = "contain"
    fill = "fill"


class FlipDirection(str, Enum):
    horizontal = "horizontal"
    vertical = "vertical"


class ResizeStep(BaseModel):
    type: Literal["resize"] = "resize"
    width: int | None = Field(default=None, gt=0, le=10000)
    height: int | None = Field(default=None, gt=0, le=10000)
    fit: FitMode = FitMode.contain


class CropStep(BaseModel):
    type: Literal["crop"] = "crop"
    x: int | None = Field(default=None, ge=0)
    y: int | None = Field(default=None, ge=0)
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)
    smart: bool = False


class RotateStep(BaseModel):
    type: Literal["rotate"] = "rotate"
    degrees: float = 0.0
    expand: bool = True


class FlipStep(BaseModel):
    type: Literal["flip"] = "flip"
    direction: FlipDirection = FlipDirection.horizontal


class PadStep(BaseModel):
    type: Literal["pad"] = "pad"
    size: int = Field(gt=0, le=2000)
    color: str = "#00000000"


# Discriminated union so FastAPI/Pydantic validate each step by its ``type``.
TransformStep = Union[ResizeStep, CropStep, RotateStep, FlipStep, PadStep]


class TransformRequest(BaseModel):
    """A pipeline of ordered transformation steps plus an output format."""

    pipeline: list[TransformStep] = Field(default_factory=list)
    format: str = "PNG"
    quality: int | None = Field(default=None, ge=1, le=100)


class ImageMeta(BaseModel):
    width: int
    height: int
    format: str
    mode: str
    size_bytes: int
