"""Batch processing endpoints backed by Celery."""
from __future__ import annotations

import base64
import io
import zipfile

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import TypeAdapter

from src.api.deps import parse_json_field, rate_limit, read_upload
from src.core.celery_app import celery_app
from src.core.image_utils import ImageError, encode_image
from src.schemas.transform import TransformStep
from src.services.pipeline import run_pipeline
from src.tasks import process_batch

router = APIRouter(prefix="/api/v1", tags=["batch"])

_STEP_ADAPTER = TypeAdapter(list[TransformStep])


@router.post("/batch", dependencies=[Depends(rate_limit)])
async def batch(
    files: list[UploadFile] = File(...),
    pipeline: str = Form(default="[]"),
    format: str = Form(default="PNG"),
    async_mode: bool = Form(default=False),
):
    """Apply one pipeline to many images.

    ``async_mode=false`` (default) processes inline and returns a ZIP.
    ``async_mode=true`` enqueues a Celery job and returns a ``job_id`` to poll
    at ``/api/v1/batch/{job_id}``.
    """
    raw_pipeline = parse_json_field(pipeline, "pipeline") or []

    if async_mode:
        images_b64 = [base64.b64encode(await f.read()).decode("ascii") for f in files]
        task = process_batch.delay(images_b64, raw_pipeline, format)
        return JSONResponse({"job_id": task.id, "status": "queued"})

    try:
        steps = _STEP_ADAPTER.validate_python(raw_pipeline)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid pipeline: {exc}") from exc

    buffer = io.BytesIO()
    ext = format.lower()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, f in enumerate(files):
            image = await read_upload(f)
            try:
                result = run_pipeline(image, steps)
                zf.writestr(f"image_{idx:04d}.{ext}", encode_image(result, format))
            except ImageError as exc:
                zf.writestr(f"image_{idx:04d}.error.txt", str(exc))
    return Response(content=buffer.getvalue(), media_type="application/zip")


@router.get("/batch/{job_id}")
async def batch_status(job_id: str):
    """Poll a queued batch job; returns the ZIP when complete."""
    result = AsyncResult(job_id, app=celery_app)
    if not result.ready():
        return JSONResponse({"job_id": job_id, "status": result.state, "info": result.info})
    if result.failed():
        raise HTTPException(status_code=500, detail=str(result.result))

    payload = result.get()
    data = base64.b64decode(payload["zip_base64"])
    return Response(
        content=data,
        media_type="application/zip",
        headers={"X-Image-Count": str(payload["count"])},
    )
