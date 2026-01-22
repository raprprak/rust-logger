#!/bin/bash
# Build script for Rust logger with Python 3.13 support

set -e

echo "Building Rotoger Rust implementation for Python 3.13..."

# Check if Rust is installed
if ! command -v cargo &> /dev/null; then
    echo "Error: Rust is not installed. Install from https://rustup.rs/"
    exit 1
fi

# Check if maturin is installed
if ! command -v maturin &> /dev/null; then
    echo "Installing maturin..."
    pip install maturin
fi

# Enable ABI3 forward compatibility for Python 3.13
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1

# Build
echo "Building release version with ABI3 forward compatibility..."
maturin develop --release

echo "Build complete!"
echo ""
echo "Note: Using ABI3 forward compatibility mode for Python 3.13 support."




