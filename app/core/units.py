from enum import Enum


class Unit(str, Enum):
    inch = "inch"
    cm = "cm"


CM_PER_INCH = 2.54


def to_inches(value: float, unit: Unit) -> float:
    if unit == Unit.cm:
        return value / CM_PER_INCH
    return value


def physical_to_pixels(size_inches: float, dpi: int) -> int:
    """Convert a physical dimension in inches + DPI to a pixel count."""
    return round(size_inches * dpi)
