"""Extra endpoints: GIF frame extraction and PDF-to-image conversion."""
from __future__ import annotations

import io
import zipfile

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image, ImageSequence

from src.api.deps import rate_limit, read_upload
from src.core.image_utils import encode_image

router = APIRouter(prefix="/api/v1", tags=["extras"])


@router.post("/gif/frames", dependencies=[Depends(rate_limit)])
async def gif_frames(
    file: UploadFile = File(...),
    format: str = Form(default="PNG"),
):
    """Extract every frame of an animated GIF into a ZIP."""
    image = await read_upload(file)
    buffer = io.BytesIO()
    ext = format.lower()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, frame in enumerate(ImageSequence.Iterator(image)):
            data = encode_image(frame.convert("RGBA"), format)
            zf.writestr(f"frame_{idx:04d}.{ext}", data)
    return Response(content=buffer.getvalue(), media_type="application/zip")


@router.post("/pdf/to-image", dependencies=[Depends(rate_limit)])
async def pdf_to_image(
    file: UploadFile = File(...),
    dpi: int = Form(default=150),
    format: str = Form(default="PNG"),
):
    """Render each page of a PDF to an image and return them zipped.

    Uses PyMuPDF (``fitz``) if available; returns 501 otherwise so the rest of
    the API does not hard-depend on it.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise HTTPException(
            status_code=501, detail="PDF conversion requires PyMuPDF (pip install pymupdf)"
        ) from exc

    raw = await file.read()
    try:
        doc = fitz.open(stream=raw, filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid PDF: {exc}") from exc

    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    buffer = io.BytesIO()
    ext = format.lower()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, page in enumerate(doc):
            pix = page.get_pixmap(matrix=matrix)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            zf.writestr(f"page_{idx:04d}.{ext}", encode_image(image, format))
    return Response(content=buffer.getvalue(), media_type="application/zip")
