"""Transformation pipeline + URL-based CDN-style transform endpoints."""
from __future__ import annotations

import io

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from PIL import Image
from pydantic import TypeAdapter

from src.api.deps import image_response, parse_json_field, rate_limit, read_upload
from src.core.image_utils import ImageError, encode_image, load_image
from src.schemas.transform import FitMode, TransformStep
from src.services import transform_service as ts
from src.services.pipeline import run_pipeline

router = APIRouter(prefix="/api/v1", tags=["transform"])

_STEP_ADAPTER = TypeAdapter(list[TransformStep])


@router.post("/transform", dependencies=[Depends(rate_limit)])
async def transform(
    file: UploadFile = File(...),
    pipeline: str = Form(default="[]"),
    format: str = Form(default="PNG"),
    quality: int | None = Form(default=None),
):
    """Apply an ordered JSON pipeline of transformations to an uploaded image.

    ``pipeline`` is a JSON array, e.g.::

        [{"type": "resize", "width": 300, "fit": "cover"},
         {"type": "rotate", "degrees": 90}]
    """
    image = await read_upload(file)
    raw_steps = parse_json_field(pipeline, "pipeline") or []
    try:
        steps = _STEP_ADAPTER.validate_python(raw_steps)
        result = run_pipeline(image, steps)
        data = encode_image(result, format, quality=quality)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return image_response(data, format)


@router.get("/transform")
async def transform_url(
    url: str = Query(..., description="Source image URL"),
    w: int | None = Query(default=None, gt=0, le=10000),
    h: int | None = Query(default=None, gt=0, le=10000),
    fit: FitMode = Query(default=FitMode.cover),
    format: str = Query(default="webp"),
    quality: int = Query(default=80, ge=1, le=100),
    _: None = Depends(rate_limit),
):
    """CDN-style transform: fetch ``url`` and apply resize/format/quality.

    Example: ``/api/v1/transform?url=...&w=300&h=200&fit=cover&format=webp``
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
        image = load_image(resp.content)
        if w or h:
            image = ts.resize(image, w, h, fit)
        data = encode_image(image, format, quality=quality)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=400, detail=f"Could not fetch url: {exc}") from exc
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return image_response(data, format)
