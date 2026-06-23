import io

import pytest
from PIL import Image

from app.core.units import Unit
from app.core.upscaler import DimensionError, upscale


def make_png(width: int = 100, height: int = 100) -> bytes:
    img = Image.new("RGB", (width, height), color=(128, 64, 32))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_upscale_produces_bytes():
    result, media_type = upscale(make_png(), width=2.0, height=2.0, dpi=100, unit=Unit.inch)
    assert isinstance(result, bytes)
    assert len(result) > 0
    assert media_type == "image/png"


def test_upscale_correct_pixel_dimensions():
    # 2 inch × 3 inch at 100 DPI → 200 × 300 px
    result, _ = upscale(make_png(), width=2.0, height=3.0, dpi=100, unit=Unit.inch)
    img = Image.open(io.BytesIO(result))
    assert img.size == (200, 300)


def test_upscale_dpi_embedded():
    result, _ = upscale(make_png(), width=2.0, height=2.0, dpi=300, unit=Unit.inch)
    img = Image.open(io.BytesIO(result))
    dpi_info = img.info.get("dpi")
    assert dpi_info is not None
    assert round(dpi_info[0]) == 300


def test_upscale_cm_unit():
    # 2.54 cm = 1 inch; at 100 DPI → 100 × 100 px
    result, _ = upscale(make_png(), width=2.54, height=2.54, dpi=100, unit=Unit.cm)
    img = Image.open(io.BytesIO(result))
    assert img.size == (100, 100)


def test_upscale_exceeds_max_raises():
    with pytest.raises(DimensionError):
        # 200 inch × 200 inch at 1200 DPI → 240000 px (way above limit)
        upscale(make_png(), width=200.0, height=200.0, dpi=1200, unit=Unit.inch)


def test_upscale_keep_aspect_ratio():
    # source is 100×100 (square), target is 4×2 inch at 50 DPI → 200×100 px
    # with keep_aspect_ratio the image thumbnail fits within 200×100
    result, _ = upscale(make_png(100, 100), width=4.0, height=2.0, dpi=50, unit=Unit.inch, keep_aspect_ratio=True)
    img = Image.open(io.BytesIO(result))
    w, h = img.size
    assert w <= 200 and h <= 100
