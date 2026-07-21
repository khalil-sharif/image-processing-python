"""Optimization endpoint returning size-reduction stats in headers."""
from __future__ import annotations

import io

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from src.api.deps import image_response, rate_limit
from src.core.image_utils import ImageError, load_image, mime_for
from src.services.optimization_service import optimize

router = APIRouter(prefix="/api/v1", tags=["optimize"])


@router.post("/optimize", dependencies=[Depends(rate_limit)])
async def optimize_image(
    file: UploadFile = File(...),
    quality: int = Form(default=80),
    progressive: bool = Form(default=True),
    strip_metadata: bool = Form(default=True),
    format: str | None = Form(default=None),
):
    """Compress an image; size stats are returned in ``X-*`` headers."""
    raw = await file.read()
    try:
        image = load_image(raw)
        data, result = optimize(
            image,
            original_size=len(raw),
            quality=quality,
            progressive=progressive,
            strip_metadata=strip_metadata,
            fmt=format,
        )
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    response = image_response(data, result.format)
    response.headers["X-Original-Size"] = str(result.original_size)
    response.headers["X-Optimized-Size"] = str(result.optimized_size)
    response.headers["X-Compression-Ratio"] = str(result.ratio)
    return response
