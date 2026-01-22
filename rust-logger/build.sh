#!/bin/bash
# Build script for Rust logger

set -e

echo "Building Rotoger Rust implementation..."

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

# Build with ABI3 forward compatibility for Python 3.13
echo "Building release version with ABI3 forward compatibility..."
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
maturin build --release

echo "Build complete!"
echo "Install with: pip install target/wheels/rotoger_rs-*.whl"

