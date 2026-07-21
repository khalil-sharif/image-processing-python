"""Filters and effects endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import TypeAdapter

from src.api.deps import image_response, parse_json_field, rate_limit, read_upload
from src.core.image_utils import ImageError, encode_image
from src.schemas.operations import FilterStep
from src.services.filter_service import apply_filters

router = APIRouter(prefix="/api/v1", tags=["filters"])

_FILTER_ADAPTER = TypeAdapter(list[FilterStep])


@router.post("/filters", dependencies=[Depends(rate_limit)])
async def filters(
    file: UploadFile = File(...),
    filters: str = Form(default="[]"),
    format: str = Form(default="PNG"),
    quality: int | None = Form(default=None),
):
    """Apply an ordered list of filters/effects.

    ``filters`` is a JSON array, e.g.::

        [{"type": "grayscale"}, {"type": "blur", "radius": 3},
         {"type": "brightness", "amount": 20}]
    """
    image = await read_upload(file)
    raw = parse_json_field(filters, "filters") or []
    try:
        steps = _FILTER_ADAPTER.validate_python(raw)
        result = apply_filters(image, steps)
        data = encode_image(result, format, quality=quality)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return image_response(data, format)
