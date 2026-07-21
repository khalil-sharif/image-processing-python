"""Background removal / replacement endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from src.api.deps import image_response, rate_limit, read_upload
from src.core.image_utils import ImageError, encode_image
from src.services.background_service import remove_background, replace_background

router = APIRouter(prefix="/api/v1", tags=["background"])


@router.post("/background/remove", dependencies=[Depends(rate_limit)])
async def background_remove(
    file: UploadFile = File(...),
    background_color: str | None = Form(default=None),
):
    """Remove the background, returning a transparent PNG (or solid fill)."""
    image = await read_upload(file)
    try:
        result = remove_background(image, background_color)
        data = encode_image(result, "PNG")
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - rembg/onnx runtime failures
        raise HTTPException(status_code=500, detail=f"Background removal failed: {exc}") from exc
    return image_response(data, "PNG")


@router.post("/background/replace", dependencies=[Depends(rate_limit)])
async def background_replace(
    file: UploadFile = File(...),
    background: UploadFile = File(...),
):
    """Remove the subject's background and composite over a custom image."""
    image = await read_upload(file)
    bg = await read_upload(background)
    try:
        result = replace_background(image, bg)
        data = encode_image(result, "PNG")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Background replace failed: {exc}") from exc
    return image_response(data, "PNG")
