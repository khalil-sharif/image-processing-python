"""FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import (
    background,
    batch,
    compare,
    convert,
    extras,
    filters,
    metadata,
    optimize,
    thumbnail,
    transform,
    watermark,
)
from src.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "A production-ready image processing API: transformation pipelines, "
        "format conversion, optimization, watermarking, background removal, "
        "filters, thumbnails, metadata, batch processing and comparison."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (
    transform,
    convert,
    optimize,
    watermark,
    background,
    filters,
    thumbnail,
    metadata,
    compare,
    batch,
    extras,
):
    app.include_router(module.router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "version": settings.app_version}


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {"name": settings.app_name, "docs": "/docs"}
