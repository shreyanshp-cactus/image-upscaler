import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

client = TestClient(app)


def make_png_bytes(width: int = 100, height: int = 100) -> bytes:
    img = Image.new("RGB", (width, height), color=(10, 20, 30))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_upscale_success():
    png = make_png_bytes()
    resp = client.post(
        "/upscale",
        data={"width": "2.0", "height": "3.0", "dpi": "100", "unit": "inch"},
        files={"file": ("test.png", png, "image/png")},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/png")
    img = Image.open(io.BytesIO(resp.content))
    assert img.size == (200, 300)


def test_upscale_cm_unit():
    png = make_png_bytes()
    resp = client.post(
        "/upscale",
        data={"width": "2.54", "height": "2.54", "dpi": "100", "unit": "cm"},
        files={"file": ("test.png", png, "image/png")},
    )
    assert resp.status_code == 200
    img = Image.open(io.BytesIO(resp.content))
    assert img.size == (100, 100)


def test_upscale_unsupported_type():
    resp = client.post(
        "/upscale",
        data={"width": "2.0", "height": "2.0", "dpi": "100", "unit": "inch"},
        files={"file": ("test.gif", b"GIF89a", "image/gif")},
    )
    assert resp.status_code == 415


def test_upscale_invalid_dpi():
    png = make_png_bytes()
    resp = client.post(
        "/upscale",
        data={"width": "2.0", "height": "2.0", "dpi": "0", "unit": "inch"},
        files={"file": ("test.png", png, "image/png")},
    )
    assert resp.status_code == 422


def test_upscale_dimension_overflow():
    png = make_png_bytes()
    resp = client.post(
        "/upscale",
        data={"width": "200.0", "height": "200.0", "dpi": "1200", "unit": "inch"},
        files={"file": ("test.png", png, "image/png")},
    )
    assert resp.status_code == 422


def test_upscale_content_disposition():
    png = make_png_bytes()
    resp = client.post(
        "/upscale",
        data={"width": "1.0", "height": "1.0", "dpi": "72", "unit": "inch"},
        files={"file": ("photo.png", png, "image/png")},
    )
    assert resp.status_code == 200
    assert "photo_upscaled" in resp.headers.get("content-disposition", "")
