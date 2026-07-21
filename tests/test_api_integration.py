"""Integration tests exercising the HTTP API end-to-end."""
from __future__ import annotations

import io
import json
import zipfile

from PIL import Image


def _upload(png_bytes, name="file", filename="test.png"):
    return {name: (filename, io.BytesIO(png_bytes), "image/png")}


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_transform_endpoint(client, png_bytes):
    pipeline = json.dumps([{"type": "resize", "width": 50, "height": 50, "fit": "fill"}])
    resp = client.post(
        "/api/v1/transform",
        files=_upload(png_bytes),
        data={"pipeline": pipeline, "format": "PNG"},
    )
    assert resp.status_code == 200
    out = Image.open(io.BytesIO(resp.content))
    assert out.size == (50, 50)


def test_convert_endpoint(client, png_bytes):
    resp = client.post(
        "/api/v1/convert", files=_upload(png_bytes), data={"format": "WEBP"}
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/webp"


def test_optimize_endpoint(client, png_bytes):
    resp = client.post(
        "/api/v1/optimize", files=_upload(png_bytes), data={"format": "JPEG", "quality": 50}
    )
    assert resp.status_code == 200
    assert "X-Optimized-Size" in resp.headers


def test_watermark_text_endpoint(client, png_bytes):
    resp = client.post(
        "/api/v1/watermark", files=_upload(png_bytes), data={"text": "© 2026"}
    )
    assert resp.status_code == 200


def test_filters_endpoint(client, png_bytes):
    filters = json.dumps([{"type": "grayscale"}, {"type": "sepia"}])
    resp = client.post(
        "/api/v1/filters", files=_upload(png_bytes), data={"filters": filters}
    )
    assert resp.status_code == 200


def test_thumbnail_endpoint_returns_zip(client, png_bytes):
    resp = client.post(
        "/api/v1/thumbnail",
        files=_upload(png_bytes),
        data={"sizes": "[32,64]", "smart": "false"},
    )
    assert resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    assert len(zf.namelist()) == 2


def test_metadata_endpoint(client, png_bytes):
    resp = client.post("/api/v1/metadata", files=_upload(png_bytes))
    assert resp.status_code == 200
    body = resp.json()
    assert "width" in body and "exif" in body


def test_compare_endpoint(client, png_bytes):
    files = {
        "image_a": ("a.png", io.BytesIO(png_bytes), "image/png"),
        "image_b": ("b.png", io.BytesIO(png_bytes), "image/png"),
    }
    resp = client.post("/api/v1/compare", files=files)
    assert resp.status_code == 200
    assert resp.json()["identical"] is True


def test_batch_inline_zip(client, png_bytes):
    files = [
        ("files", ("a.png", io.BytesIO(png_bytes), "image/png")),
        ("files", ("b.png", io.BytesIO(png_bytes), "image/png")),
    ]
    pipeline = json.dumps([{"type": "resize", "width": 40, "fit": "contain"}])
    resp = client.post(
        "/api/v1/batch", files=files, data={"pipeline": pipeline, "format": "PNG"}
    )
    assert resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    assert len(zf.namelist()) == 2


def test_invalid_upload_rejected(client):
    resp = client.post(
        "/api/v1/convert",
        files={"file": ("bad.png", io.BytesIO(b"not an image"), "image/png")},
        data={"format": "PNG"},
    )
    assert resp.status_code == 400
