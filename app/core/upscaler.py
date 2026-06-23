import io
from typing import Tuple

from PIL import Image

from app.config import MAX_OUTPUT_PIXELS
from app.core.units import Unit, physical_to_pixels, to_inches


class DimensionError(ValueError):
    """Raised when computed output dimensions exceed the allowed maximum."""


def upscale(
    image_bytes: bytes,
    width: float,
    height: float,
    dpi: int,
    unit: Unit,
    keep_aspect_ratio: bool = False,
) -> Tuple[bytes, str]:
    """
    Upscale image to target physical dimensions at the given DPI.

    Returns (output_bytes, media_type).
    """
    width_in = to_inches(width, unit)
    height_in = to_inches(height, unit)

    target_w = physical_to_pixels(width_in, dpi)
    target_h = physical_to_pixels(height_in, dpi)

    if target_w > MAX_OUTPUT_PIXELS or target_h > MAX_OUTPUT_PIXELS:
        raise DimensionError(
            f"Computed output size {target_w}×{target_h}px exceeds the maximum "
            f"allowed dimension of {MAX_OUTPUT_PIXELS}px per axis."
        )

    img = Image.open(io.BytesIO(image_bytes))
    original_format = img.format or "PNG"

    if keep_aspect_ratio:
        src_w, src_h = img.size
        scale = min(target_w / src_w, target_h / src_h)
        img = img.resize((round(src_w * scale), round(src_h * scale)), Image.LANCZOS)
    else:
        img = img.resize((target_w, target_h), Image.LANCZOS)

    output = io.BytesIO()
    save_kwargs = {"dpi": (dpi, dpi)}

    fmt = original_format.upper()
    if fmt == "JPEG":
        save_kwargs["quality"] = 95
        save_kwargs["subsampling"] = 0
        media_type = "image/jpeg"
    elif fmt == "WEBP":
        save_kwargs["quality"] = 95
        media_type = "image/webp"
    elif fmt == "TIFF":
        media_type = "image/tiff"
    else:
        fmt = "PNG"
        media_type = "image/png"

    img.save(output, format=fmt, **save_kwargs)
    return output.getvalue(), media_type
