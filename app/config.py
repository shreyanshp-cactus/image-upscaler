from typing import Set


# Maximum output dimension in either axis (pixels)
MAX_OUTPUT_PIXELS: int = 16000

# Maximum input file size in bytes (20 MB)
MAX_FILE_SIZE_BYTES: int = 20 * 1024 * 1024

# Allowed MIME types
ALLOWED_CONTENT_TYPES: Set[str] = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/tiff",
}

# DPI limits
MIN_DPI: int = 1
MAX_DPI: int = 1200

# Physical size limits (inches)
MIN_SIZE_INCHES: float = 0.1
MAX_SIZE_INCHES: float = 200.0
