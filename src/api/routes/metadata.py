"""EXIF metadata extraction and stripping endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile

from src.api.deps import image_response, rate_limit, read_upload
from src.core.image_utils import encode_image
from src.services.metadata_service import extract_metadata, strip_metadata

router = APIRouter(prefix="/api/v1", tags=["metadata"])


@router.post("/metadata", dependencies=[Depends(rate_limit)])
async def metadata(file: UploadFile = File(...)):
    """Extract structured EXIF/GPS metadata as JSON."""
    image = await read_upload(file)
    return extract_metadata(image)


@router.post("/metadata/strip", dependencies=[Depends(rate_limit)])
async def metadata_strip(
    file: UploadFile = File(...),
    format: str = Form(default="PNG"),
):
    """Return the image with all metadata removed."""
    image = await read_upload(file)
    clean = strip_metadata(image)
    data = encode_image(clean, format, strip_metadata=True)
    return image_response(data, format)
