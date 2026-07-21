"""Format conversion endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from src.api.deps import image_response, rate_limit, read_upload
from src.core.image_utils import ImageError
from src.services.conversion_service import convert

router = APIRouter(prefix="/api/v1", tags=["convert"])


@router.post("/convert", dependencies=[Depends(rate_limit)])
async def convert_image(
    file: UploadFile = File(...),
    format: str = Form(default="WEBP"),
    quality: int = Form(default=85),
    strip_metadata: bool = Form(default=True),
):
    """Convert an uploaded image to another format."""
    image = await read_upload(file)
    try:
        data, target = convert(image, format, quality, strip_metadata)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return image_response(data, target)
