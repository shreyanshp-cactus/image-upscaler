from enum import Enum

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.config import ALLOWED_CONTENT_TYPES, MAX_FILE_SIZE_BYTES
from app.core.units import Unit
from app.core.upscaler import DimensionError, upscale
from app.schemas import HealthResponse

router = APIRouter()


class UpscaleMode(str, Enum):
    interpolation = "interpolation"
    ai = "ai"


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/upscale")
async def upscale_image(
    file: UploadFile = File(..., description="Image file to upscale"),
    dpi: int = Form(..., description="Target DPI"),
    mode: UpscaleMode = Form(UpscaleMode.interpolation, description="'interpolation' (fast) or 'ai' (Real-ESRGAN, best quality)"),
    width: float | None = Form(None, description="Target physical width (interpolation mode only)"),
    height: float | None = Form(None, description="Target physical height (interpolation mode only)"),
    unit: Unit = Form(Unit.inch, description="Unit: 'inch' or 'cm' (interpolation mode only)"),
    keep_aspect_ratio: bool = Form(False, description="Preserve aspect ratio (interpolation mode only)"),
) -> Response:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Unsupported media type '{file.content_type}'. "
                f"Allowed: {', '.join(sorted(ALLOWED_CONTENT_TYPES))}"
            ),
        )

    image_bytes = await file.read()

    if len(image_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.",
        )

    if not (1 <= dpi <= 1200):
        raise HTTPException(status_code=422, detail="DPI must be between 1 and 1200.")

    if mode == UpscaleMode.interpolation:
        if width is None or height is None:
            raise HTTPException(status_code=422, detail="width and height are required for interpolation mode.")
        if width <= 0 or height <= 0:
            raise HTTPException(status_code=422, detail="Width and height must be greater than 0.")

    try:
        if mode == UpscaleMode.ai:
            from app.core.ai_upscaler import upscale_ai
            output_bytes, media_type = upscale_ai(
                image_bytes=image_bytes,
                target_dpi=dpi,
            )
        else:
            output_bytes, media_type = upscale(
                image_bytes=image_bytes,
                width=width,
                height=height,
                dpi=dpi,
                unit=unit,
                keep_aspect_ratio=keep_aspect_ratio,
            )
    except DimensionError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=501, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not process image: {exc}")

    filename = (file.filename or "upscaled").rsplit(".", 1)[0]
    ext = media_type.split("/")[-1]

    return Response(
        content=output_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}_upscaled.{ext}"'},
    )
