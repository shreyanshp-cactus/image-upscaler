import io
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image

from app.config import MAX_OUTPUT_PIXELS
from app.core.units import Unit, physical_to_pixels, to_inches
from app.core.upscaler import DimensionError

# Real-ESRGAN model weights are downloaded once to this directory
WEIGHTS_DIR = Path(__file__).parent.parent.parent / "weights"
MODEL_NAME = "RealESRGAN_x4plus"
MODEL_URL = (
    "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
)

_enhancer = None  # module-level singleton, loaded on first use


def _get_enhancer():
    global _enhancer
    if _enhancer is not None:
        return _enhancer

    try:
        import torch
        from basicsr.archs.rrdbnet_arch import RRDBNet
        from realesrgan import RealESRGANer
    except ImportError as exc:
        raise RuntimeError(
            f"AI upscaling requires additional dependencies: {exc}. "
            "Install them with: pip install -r requirements-ai.txt"
        ) from exc

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = WEIGHTS_DIR / f"{MODEL_NAME}.pth"

    if not model_path.exists():
        import urllib.request
        print(f"Downloading Real-ESRGAN weights to {model_path} ...")
        urllib.request.urlretrieve(MODEL_URL, model_path)
        print("Download complete.")

    model = RRDBNet(
        num_in_ch=3, num_out_ch=3, num_feat=64,
        num_block=23, num_grow_ch=32, scale=4,
    )

    device = "cuda" if torch.cuda.is_available() else "cpu"

    _enhancer = RealESRGANer(
        scale=4,
        model_path=str(model_path),
        model=model,
        tile=512,          # tile-based processing keeps memory usage bounded
        tile_pad=10,
        pre_pad=0,
        half=torch.cuda.is_available(),  # fp16 on GPU, fp32 on CPU
        device=device,
    )
    return _enhancer


def upscale_ai(
    image_bytes: bytes,
    width: float,
    height: float,
    dpi: int,
    unit: Unit,
    keep_aspect_ratio: bool = False,
) -> Tuple[bytes, str]:
    """
    Upscale using Real-ESRGAN for detail reconstruction, then resize to exact
    physical target dimensions at the requested DPI.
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

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    original_format = img.format or "PNG"

    enhancer = _get_enhancer()

    # Real-ESRGAN expects a numpy BGR array (OpenCV convention)
    img_np = np.array(img)[:, :, ::-1]  # RGB → BGR

    enhanced_bgr, _ = enhancer.enhance(img_np, outscale=4)

    # Convert BGR → RGB PIL image
    enhanced = Image.fromarray(enhanced_bgr[:, :, ::-1])

    # Resize to exact target (ESRGAN may produce a slightly different size)
    if keep_aspect_ratio:
        src_w, src_h = enhanced.size
        scale = min(target_w / src_w, target_h / src_h)
        final = enhanced.resize(
            (round(src_w * scale), round(src_h * scale)), Image.LANCZOS
        )
    else:
        final = enhanced.resize((target_w, target_h), Image.LANCZOS)

    output = io.BytesIO()
    fmt = (original_format or "PNG").upper()
    save_kwargs = {"dpi": (dpi, dpi)}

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

    final.save(output, format=fmt, **save_kwargs)
    return output.getvalue(), media_type
