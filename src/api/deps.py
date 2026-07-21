"""Shared FastAPI dependencies: uploads, rate limiting, response helpers."""
from __future__ import annotations

import json
import time
from typing import Any

from fastapi import HTTPException, Request, UploadFile
from fastapi.responses import Response
from PIL import Image

from src.config import settings
from src.core.image_utils import ImageError, load_image, mime_for
from src.core.redis_client import get_redis


async def read_upload(file: UploadFile) -> Image.Image:
    """Read an uploaded file into a validated Pillow image."""
    data = await file.read()
    try:
        return load_image(data)
    except ImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def parse_json_field(raw: str | None, field: str) -> Any:
    """Parse a JSON string sent as a multipart form field."""
    if raw is None or raw == "":
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON in {field}") from exc


def image_response(data: bytes, fmt: str) -> Response:
    """Wrap encoded image bytes in a FastAPI Response with the right MIME."""
    return Response(content=data, media_type=mime_for(fmt))


def rate_limit(request: Request) -> None:
    """Fixed-window rate limiter keyed on client IP.

    Fails open if Redis is unavailable so image processing keeps working in
    environments without Redis (e.g. local unit tests).
    """
    client = request.client.host if request.client else "anonymous"
    key = f"ratelimit:{client}"
    try:
        r = get_redis()
        current = r.incr(key)
        if current == 1:
            r.expire(key, settings.rate_limit_window_seconds)
        if current > settings.rate_limit_requests:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001 - Redis down: do not block requests
        return


def handle_image_errors(func):
    """Small helper to translate ImageError into HTTP 400 in routes."""

    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except ImageError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    wrapper.__name__ = func.__name__
    return wrapper


def now() -> float:
    return time.time()
