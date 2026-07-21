"""Thumbnail generation endpoint (returns a ZIP of sizes)."""
from __future__ import annotations

import io
import zipfile

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from src.api.deps import parse_json_field, rate_limit, read_upload
from src.core.image_utils import ImageError, encode_image
from src.services.thumbnail_service import generate_thumbnails

router = APIRouter(prefix="/api/v1", tags=["thumbnail"])


@router.post("/thumbnail", dependencies=[Depends(rate_limit)])
async def thumbnail(
    file: UploadFile = File(...),
    sizes: str = Form(default="[64,128,256,512]"),
    smart: bool = Form(default=True),
    format: str = Form(default="PNG"),
):
    """Generate multiple square thumbnails and return them zipped."""
    image = await read_upload(file)
    size_list = parse_json_field(sizes, "sizes") or [64, 128, 256, 512]
    if not isinstance(size_list, list) or not all(isinstance(s, int) for s in size_list):
        raise HTTPException(status_code=400, detail="sizes must be a list of ints")

    try:
        thumbs = generate_thumbnails(image, size_list, smart)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    buffer = io.BytesIO()
    ext = format.lower()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for size, thumb in thumbs.items():
            zf.writestr(f"thumb_{size}.{ext}", encode_image(thumb, format))
    return Response(content=buffer.getvalue(), media_type="application/zip")
