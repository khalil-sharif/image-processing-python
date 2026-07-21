# image-processing-python

A production-ready **image processing API** built with **FastAPI**, **Pillow**,
**OpenCV**, and **rembg**. It exposes a composable transformation pipeline plus
first-class endpoints for conversion, optimization, watermarking, AI background
removal, filters, thumbnails, EXIF metadata, batch processing, and image
comparison.

> Architecture: **pipeline pattern** — every transformation is a `{type, params}`
> step, and steps can be chained in a single request.

---

## Features

| Capability | Endpoint | Notes |
|---|---|---|
| Transformation pipeline | `POST /api/v1/transform` | resize, crop (incl. smart), rotate, flip, pad — chained in order |
| URL/CDN transform | `GET /api/v1/transform` | `?url=...&w=300&h=200&fit=cover&format=webp&quality=80` |
| Format conversion | `POST /api/v1/convert` | PNG, JPEG, WebP, AVIF, TIFF, BMP, GIF |
| Optimization | `POST /api/v1/optimize` | progressive JPEG, chroma subsampling, PNG palette; returns size stats |
| Watermark (text) | `POST /api/v1/watermark` | font, size, colour, opacity, position, rotation, tiled |
| Watermark (image) | `POST /api/v1/watermark/image` | logo overlay with opacity/scale/position |
| Background removal | `POST /api/v1/background/remove` | rembg U2Net → transparent PNG or solid fill |
| Background replace | `POST /api/v1/background/replace` | composite subject over a custom image |
| Filters & effects | `POST /api/v1/filters` | grayscale, sepia, blur, sharpen, brightness, contrast, saturation, hue, vintage, vignette |
| Thumbnails | `POST /api/v1/thumbnail` | multi-size, saliency/face smart crop, ZIP output |
| Metadata (EXIF) | `POST /api/v1/metadata` | camera, lens, ISO, shutter, GPS → JSON; `/metadata/strip` to remove |
| Batch | `POST /api/v1/batch` | many images, one pipeline; inline ZIP or async via Celery |
| Compare (SSIM) | `POST /api/v1/compare` | structural similarity score |
| GIF frames | `POST /api/v1/gif/frames` | extract every frame to a ZIP |
| PDF → image | `POST /api/v1/pdf/to-image` | one image per page (needs PyMuPDF) |

---

## Quick start

### With Docker (recommended)

```bash
docker compose up --build
# API:   http://localhost:8000
# Docs:  http://localhost:8000/docs
```

This starts three services: `api`, `celery-worker`, and `redis`.

### Local (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
# In another shell, for batch processing:
celery -A src.core.celery_app.celery_app worker --loglevel=info
```

---

## Transformation pipeline

Send an image plus a JSON array of steps. Steps run **in order**.

```bash
curl -X POST http://localhost:8000/api/v1/transform \
  -F "file=@sample_images/demo.png" \
  -F 'pipeline=[
        {"type":"resize","width":400,"fit":"cover","height":300},
        {"type":"rotate","degrees":90,"expand":true},
        {"type":"pad","size":20,"color":"#ffffff"}
      ]' \
  -F "format=webp" -F "quality=82" --output out.webp
```

### Supported steps

| type | params |
|---|---|
| `resize` | `width`, `height`, `fit` = `cover` \| `contain` \| `fill` |
| `crop` | `x`, `y`, `width`, `height`, or `smart: true` |
| `rotate` | `degrees`, `expand` |
| `flip` | `direction` = `horizontal` \| `vertical` |
| `pad` | `size`, `color` (hex/name/rgba) |

### Filters

```bash
curl -X POST http://localhost:8000/api/v1/filters \
  -F "file=@sample_images/demo.png" \
  -F 'filters=[{"type":"grayscale"},{"type":"blur","radius":3},{"type":"brightness","amount":15}]' \
  --output filtered.png
```

`amount` for brightness/contrast/saturation is in the range `-100..100`; `hue`
uses degrees `0..360`.

---

## Before / after

| Operation | Before | After |
|---|---|---|
| Background removal | photo with busy background | transparent PNG cut-out |
| Optimize (JPEG q100 → q50) | 1.8 MB | ~180 KB (~10× smaller) |
| Smart thumbnail | 4000×3000 | 512×512 centred on the face/subject |

(Run the examples above against your own images to reproduce.)

---

## API reference

Interactive OpenAPI docs are always available at **`/docs`** (Swagger UI) and
**`/redoc`**. Every endpoint validates inputs with Pydantic v2 and returns
`400` with a clear message on bad input, `429` when rate-limited.

### Optimization response headers

```
X-Original-Size: 1875332
X-Optimized-Size: 184901
X-Compression-Ratio: 0.0986
```

### Async batch

```bash
# enqueue
curl -X POST http://localhost:8000/api/v1/batch \
  -F "files=@a.jpg" -F "files=@b.jpg" \
  -F 'pipeline=[{"type":"resize","width":256,"fit":"cover","height":256}]' \
  -F "async_mode=true"
# -> {"job_id":"...","status":"queued"}

# poll (returns the ZIP when done)
curl http://localhost:8000/api/v1/batch/<job_id> --output batch.zip
```

---

## Configuration

All settings are environment variables (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `MAX_UPLOAD_BYTES` | 26214400 | Reject uploads larger than this |
| `REDIS_URL` | `redis://localhost:6379/0` | Rate limiting / job tracking |
| `CELERY_BROKER_URL` | `redis://localhost:6379/1` | Celery broker |
| `RATE_LIMIT_REQUESTS` | 120 | Requests per window per client IP |
| `RATE_LIMIT_WINDOW_SECONDS` | 60 | Rate-limit window |
| `REMBG_MODEL` | `u2net` | Background-removal model |

Rate limiting **fails open** if Redis is unavailable, so the core image
operations keep working in minimal environments.

---

## Testing

```bash
pip install -r requirements-dev.txt
pytest                     # runs unit + integration tests with coverage
```

Coverage target is **>80%** (`--cov-fail-under=80` in `pyproject.toml`). Tests
generate their own synthetic images, so no binary fixtures are required.

---

## Performance notes

- **Resize/convert/filter**: single-image operations are CPU-bound and typically
  complete in **10–60 ms** for images up to ~4 MP.
- **Background removal**: dominated by U2Net inference (~0.5–2 s on CPU); the
  rembg session is cached after the first call.
- **Batch**: offloaded to Celery workers so the API stays responsive; scale by
  adding more `celery-worker` replicas.
- **Optimization**: progressive JPEG + `4:2:0` subsampling commonly yields
  **5–10×** size reductions with minimal perceptual loss.

---

## Project structure

```
image-processing-python/
├── src/
│   ├── main.py                 # FastAPI app + router wiring
│   ├── config.py               # Pydantic settings
│   ├── api/
│   │   ├── deps.py             # uploads, rate limiting, responses
│   │   └── routes/             # one module per endpoint group
│   ├── services/               # transform, filter, conversion, optimize,
│   │   │                       # watermark, background, metadata, thumbnail,
│   │   │                       # compare, pipeline
│   ├── schemas/                # Pydantic request/response models
│   ├── core/                   # image_utils, redis_client, celery_app
│   ├── models/                 # job tracking
│   └── tasks.py                # Celery batch task
├── tests/                      # unit + integration tests (>80% coverage)
├── docker/                     # Dockerfile + .dockerignore
├── docker-compose.yml          # api + celery-worker + redis
├── sample_images/
├── requirements.txt
└── pyproject.toml
```

## License

MIT
