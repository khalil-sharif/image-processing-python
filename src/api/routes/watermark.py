"""Text and image watermark endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from src.api.deps import image_response, rate_limit, read_upload
from src.core.image_utils import ImageError, encode_image
from src.schemas.operations import WatermarkPosition
from src.services.watermark_service import add_image_watermark, add_text_watermark

router = APIRouter(prefix="/api/v1", tags=["watermark"])


@router.post("/watermark", dependencies=[Depends(rate_limit)])
async def watermark_text(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(default=48),
    color: str = Form(default="#ffffff"),
    opacity: float = Form(default=0.5),
    position: WatermarkPosition = Form(default=WatermarkPosition.bottom_right),
    rotation: float = Form(default=0.0),
    format: str = Form(default="PNG"),
):
    """Overlay a configurable text watermark."""
    image = await read_upload(file)
    try:
        result = add_text_watermark(
            image, text, font_size, color, opacity, position, rotation
        )
        data = encode_image(result, format)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return image_response(data, format)


@router.post("/watermark/image", dependencies=[Depends(rate_limit)])
async def watermark_image(
    file: UploadFile = File(...),
    logo: UploadFile = File(...),
    opacity: float = Form(default=0.5),
    position: WatermarkPosition = Form(default=WatermarkPosition.bottom_right),
    scale: float = Form(default=0.2),
    format: str = Form(default="PNG"),
):
    """Overlay a logo/image watermark."""
    image = await read_upload(file)
    mark = await read_upload(logo)
    try:
        result = add_image_watermark(image, mark, opacity, position, scale)
        data = encode_image(result, format)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return image_response(data, format)
