import io
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image

from app.config import MAX_OUTPUT_PIXELS
from app.core.units import DEFAULT_SOURCE_DPI, scaled_dimension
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
    target_dpi: int,
) -> Tuple[bytes, str]:
    """
    Upscale using Real-ESRGAN then resize to the exact pixel dimensions
    implied by the source physical size at target DPI.
    """
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    original_format = img.format or "PNG"

    source_dpi = int(img.info.get("dpi", (DEFAULT_SOURCE_DPI, DEFAULT_SOURCE_DPI))[0])
    if source_dpi <= 0:
        source_dpi = DEFAULT_SOURCE_DPI

    src_w, src_h = img.size
    target_w = scaled_dimension(src_w, source_dpi, target_dpi)
    target_h = scaled_dimension(src_h, source_dpi, target_dpi)

    if target_w > MAX_OUTPUT_PIXELS or target_h > MAX_OUTPUT_PIXELS:
        raise DimensionError(
            f"Computed output size {target_w}×{target_h}px exceeds the maximum "
            f"allowed dimension of {MAX_OUTPUT_PIXELS}px per axis."
        )

    enhancer = _get_enhancer()

    img_np = np.array(img)[:, :, ::-1]  # RGB → BGR
    enhanced_bgr, _ = enhancer.enhance(img_np, outscale=4)
    enhanced = Image.fromarray(enhanced_bgr[:, :, ::-1])  # BGR → RGB

    final = enhanced.resize((target_w, target_h), Image.LANCZOS)

    output = io.BytesIO()
    fmt = (original_format or "PNG").upper()
    save_kwargs = {"dpi": (target_dpi, target_dpi)}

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
