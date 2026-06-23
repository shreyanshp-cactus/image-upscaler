import pytest

from app.core.units import Unit, physical_to_pixels, to_inches


def test_inch_passthrough():
    assert to_inches(5.0, Unit.inch) == 5.0


def test_cm_to_inches():
    result = to_inches(2.54, Unit.cm)
    assert abs(result - 1.0) < 1e-9


def test_physical_to_pixels_basic():
    # 4 inches at 300 DPI → 1200 px
    assert physical_to_pixels(4.0, 300) == 1200


def test_physical_to_pixels_rounds():
    # 1 inch at 72 DPI → 72 px (exact)
    assert physical_to_pixels(1.0, 72) == 72


def test_physical_to_pixels_fractional():
    # 1.5 inches at 100 DPI → 150 px
    assert physical_to_pixels(1.5, 100) == 150
