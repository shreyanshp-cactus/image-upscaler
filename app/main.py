from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="Image Upscaler API",
    description=(
        "Upscale images to target physical dimensions (inches or cm) at a specified DPI "
        "using high-quality Lanczos interpolation."
    ),
    version="1.0.0",
    license_info={"name": "MIT"},
)

app.include_router(router)
