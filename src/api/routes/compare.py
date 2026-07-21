"""Image comparison (SSIM) endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from src.api.deps import rate_limit, read_upload
from src.core.image_utils import ImageError
from src.services.compare_service import compute_ssim

router = APIRouter(prefix="/api/v1", tags=["compare"])


@router.post("/compare", dependencies=[Depends(rate_limit)])
async def compare(
    image_a: UploadFile = File(...),
    image_b: UploadFile = File(...),
):
    """Compare two images and return their SSIM score."""
    a = await read_upload(image_a)
    b = await read_upload(image_b)
    try:
        return compute_ssim(a, b)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
