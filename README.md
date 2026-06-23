# Image Upscaler API

An open-source REST API that upscales images to a target physical size at a specified DPI. Supports two modes:

- **`interpolation`** — fast Lanczos resize, no extra dependencies
- **`ai`** — [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) super-resolution for sharp, detail-preserving output

## How it works

The caller provides:
- The image file
- Target physical dimensions (width × height) in **inches** or **cm**
- Target **DPI**

The API computes `target_pixels = physical_size_in_inches × DPI`, upscales using the chosen mode, embeds the DPI into the output file metadata, and returns the upscaled image.

**Example:** `width=21cm`, `height=12cm`, `dpi=600` → `4961 × 2835 px`

---

## Quick start

### 1. Create a virtual environment (required)

Always use a virtual environment to avoid conflicts with the system Python.

```bash
/Users/suraj.parwani/.pyenv/versions/3.11.13/bin/python -m venv venv
source venv/bin/activate
```

> **Every new terminal session:** run `source venv/bin/activate` before starting the server.

### 2a. Interpolation mode (fast, no ML deps)

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### 2b. AI mode (Real-ESRGAN, best quality)

```bash
./install-ai.sh
python -m uvicorn app.main:app --reload
```

`install-ai.sh` handles all dependency quirks automatically (numpy pinning, basicsr build isolation, opencv compatibility).

> On first use with `mode=ai`, model weights (~64 MB) are downloaded automatically to `./weights/`.  
> GPU is used if available; CPU works too (slower, ~30–60s per image).

The API is available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

### Docker

```bash
docker build -t image-upscaler-api .
docker run -p 8000:8000 image-upscaler-api
```

---

## API reference

### `POST /upscale`

Upscale an image to target physical dimensions at a given DPI.

**Form fields**

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `file` | file | yes | — | Image to upscale (JPEG, PNG, WebP, TIFF) |
| `width` | float | yes | — | Target width |
| `height` | float | yes | — | Target height |
| `unit` | string | no | `inch` | `inch` or `cm` |
| `dpi` | int | yes | — | Target DPI (1–1200) |
| `keep_aspect_ratio` | bool | no | `false` | Fit within target box, preserving aspect ratio |
| `mode` | string | no | `interpolation` | `interpolation` or `ai` |

**Response:** Upscaled image binary, original format preserved, DPI embedded in metadata.

---

## curl examples

**Interpolation — 8×10 inch at 300 DPI**
```bash
curl -X POST http://localhost:8000/upscale \
  -F "file=@photo.jpg" \
  -F "width=8.0" \
  -F "height=10.0" \
  -F "unit=inch" \
  -F "dpi=300" \
  -F "mode=interpolation" \
  -o photo_upscaled.jpg
```

**AI super-resolution — A4 at 600 DPI**
```bash
curl -X POST http://localhost:8000/upscale \
  -F "file=@photo.png" \
  -F "width=21" \
  -F "height=29.7" \
  -F "unit=cm" \
  -F "dpi=300" \
  -F "mode=ai" \
  -o photo_upscaled.png
```

**Preserve aspect ratio**
```bash
curl -X POST http://localhost:8000/upscale \
  -F "file=@photo.jpg" \
  -F "width=6.0" \
  -F "height=6.0" \
  -F "unit=inch" \
  -F "dpi=300" \
  -F "keep_aspect_ratio=true" \
  -F "mode=ai" \
  -o photo_upscaled.jpg
```

**Health check**
```bash
curl http://localhost:8000/health
```

---

## Limits

| Parameter | Limit |
|---|---|
| Max file size | 20 MB |
| Max output dimension | 16 000 px per axis |
| DPI range | 1–1200 |
| Supported formats | JPEG, PNG, WebP, TIFF |

---

## Running tests

```bash
source venv/bin/activate
pytest tests/ -v
```

---

## Dependency notes

| Package | Notes |
|---|---|
| `basicsr` | Must be installed with `--no-build-isolation` due to build system bug |
| `numpy` | Must be `<2` — torch 2.2 and basicsr were compiled against NumPy 1.x |
| `opencv-python` | Pinned to `4.9.0.80` for NumPy 1.x compatibility |
| `llvmlite`, `numba` | Must use pre-built binary wheels (`--only-binary`) |

`install-ai.sh` handles all of the above automatically.

---

