#!/bin/bash
set -e

echo "Installing base dependencies..."
pip install -r requirements.txt

echo "Installing PyTorch..."
pip install torch torchvision

echo "Installing basicsr (requires --no-build-isolation)..."
pip install wheel
pip install --no-build-isolation git+https://github.com/XPixelGroup/BasicSR.git

echo "Installing AI upscaling dependencies..."
pip install --only-binary=llvmlite,numba facexlib gfpgan realesrgan

echo "Pinning numpy<2 and compatible opencv (required by torch+basicsr)..."
pip install "numpy<2" "opencv-python==4.9.0.80"

echo ""
echo "All AI dependencies installed successfully."
echo "Start the server with: python -m uvicorn app.main:app --reload"
