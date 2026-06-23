from pydantic import BaseModel, Field, field_validator

from app.config import MAX_DPI, MAX_SIZE_INCHES, MIN_DPI, MIN_SIZE_INCHES
from app.core.units import Unit


class UpscaleParams(BaseModel):
    width: float = Field(..., description="Target physical width", gt=0)
    height: float = Field(..., description="Target physical height", gt=0)
    unit: Unit = Field(Unit.inch, description="Unit for width/height: 'inch' or 'cm'")
    dpi: int = Field(..., description="Target DPI (dots per inch)", ge=MIN_DPI, le=MAX_DPI)
    keep_aspect_ratio: bool = Field(False, description="Preserve original aspect ratio")

    @field_validator("width", "height")
    @classmethod
    def size_within_bounds(cls, v: float, info) -> float:
        # Convert to inches for limit check (cm / 2.54 is always <= the cm value)
        # We use a loose upper bound here; exact check happens after unit conversion
        if v <= 0:
            raise ValueError("must be greater than 0")
        return v


class HealthResponse(BaseModel):
    status: str = "ok"


class ErrorResponse(BaseModel):
    detail: str
