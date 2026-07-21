"""Celery tasks for asynchronous batch processing."""
from __future__ import annotations

import base64
import io
import zipfile

from pydantic import TypeAdapter

from src.core.celery_app import celery_app
from src.core.image_utils import encode_image, load_image
from src.schemas.transform import TransformStep
from src.services.pipeline import run_pipeline

_STEP_ADAPTER = TypeAdapter(list[TransformStep])


@celery_app.task(name="batch.process", bind=True)
def process_batch(self, images_b64: list[str], pipeline: list[dict], fmt: str) -> dict:
    """Apply the same pipeline to many images and return a base64 ZIP.

    Images are passed as base64 strings so the payload is JSON-serialisable
    across the Celery broker. Progress is reported via task state updates.
    """
    steps = _STEP_ADAPTER.validate_python(pipeline)
    total = len(images_b64)
    ext = fmt.lower()

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, b64 in enumerate(images_b64):
            try:
                image = load_image(base64.b64decode(b64))
                result = run_pipeline(image, steps)
                zf.writestr(f"image_{idx:04d}.{ext}", encode_image(result, fmt))
            except Exception as exc:  # noqa: BLE001 - keep processing the rest
                zf.writestr(f"image_{idx:04d}.error.txt", str(exc))
            self.update_state(state="PROGRESS", meta={"done": idx + 1, "total": total})

    return {
        "count": total,
        "zip_base64": base64.b64encode(buffer.getvalue()).decode("ascii"),
    }
