"""Schemas for conversion, optimization, watermark, filters, thumbnails, etc."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


# --- Conversion -------------------------------------------------------------
class ConvertRequest(BaseModel):
    format: str = "WEBP"
    quality: int = Field(default=85, ge=1, le=100)
    strip_metadata: bool = True


# --- Optimization -----------------------------------------------------------
class OptimizeRequest(BaseModel):
    quality: int = Field(default=80, ge=1, le=100)
    progressive: bool = True
    strip_metadata: bool = True
    format: str | None = None  # keep original if not given


class OptimizeResult(BaseModel):
    original_size: int
    optimized_size: int
    ratio: float
    format: str


# --- Watermark --------------------------------------------------------------
class WatermarkPosition(str, Enum):
    center = "center"
    top_left = "top_left"
    top_right = "top_right"
    bottom_left = "bottom_left"
    bottom_right = "bottom_right"
    tiled = "tiled"


class TextWatermarkRequest(BaseModel):
    text: str
    font_size: int = Field(default=48, gt=0)
    color: str = "#ffffff"
    opacity: float = Field(default=0.5, ge=0.0, le=1.0)
    position: WatermarkPosition = WatermarkPosition.bottom_right
    rotation: float = 0.0
    format: str = "PNG"


class ImageWatermarkRequest(BaseModel):
    opacity: float = Field(default=0.5, ge=0.0, le=1.0)
    position: WatermarkPosition = WatermarkPosition.bottom_right
    scale: float = Field(default=0.2, gt=0.0, le=1.0)
    format: str = "PNG"


# --- Background removal -----------------------------------------------------
class BackgroundRemoveRequest(BaseModel):
    background_color: str | None = None  # e.g. "#ffffff"; None => transparent


# --- Filters ----------------------------------------------------------------
class FilterType(str, Enum):
    grayscale = "grayscale"
    sepia = "sepia"
    blur = "blur"
    sharpen = "sharpen"
    brightness = "brightness"
    contrast = "contrast"
    saturation = "saturation"
    hue = "hue"
    vintage = "vintage"
    vignette = "vignette"


class FilterStep(BaseModel):
    type: FilterType
    # Generic strength parameter reused across filters.
    amount: float = 1.0
    radius: float = 2.0  # for blur/vignette


class FilterRequest(BaseModel):
    filters: list[FilterStep] = Field(default_factory=list)
    format: str = "PNG"
    quality: int | None = Field(default=None, ge=1, le=100)


# --- Thumbnail --------------------------------------------------------------
class ThumbnailRequest(BaseModel):
    sizes: list[int] = Field(default_factory=lambda: [64, 128, 256, 512])
    smart: bool = True
    format: str = "PNG"


# --- Compare ----------------------------------------------------------------
class CompareResult(BaseModel):
    ssim: float
    identical: bool
    width: int
    height: int
