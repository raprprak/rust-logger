#!/bin/bash
# Build script for Rotoger package using uv and maturin
# This script builds both the Python package and Rust extension

set -e

echo "🚀 Building Rotoger package..."
echo ""

# Check prerequisites
if ! command -v uv &> /dev/null; then
    echo "❌ Error: uv is not installed"
    echo "Install with: pip install uv"
    exit 1
fi

if ! command -v cargo &> /dev/null; then
    echo "❌ Error: Rust is not installed"
    echo "Install from: https://rustup.rs/"
    exit 1
fi

if ! command -v maturin &> /dev/null; then
    echo "📦 Installing maturin..."
    uv pip install maturin
fi

# Get version from pyproject.toml
VERSION=$(grep -E '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/')
echo "📌 Building version: $VERSION"
echo ""

# Clean previous builds
echo "🧹 Cleaning previous builds..."
rm -rf dist/ build/ *.egg-info
rm -rf rust-logger/target/wheels
echo "✅ Clean complete"
echo ""

# Build Rust extension first
echo "🔨 Building Rust extension..."
cd rust-logger

# Enable ABI3 forward compatibility for Python 3.13
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1

# Build wheel for Rust extension
echo "  Building rotoger-rs wheel..."
maturin build --release --out dist

# Go back to root
cd ..

# Check if Rust wheels were created
if [ -d "rust-logger/dist" ] && [ "$(ls -A rust-logger/dist/*.whl 2>/dev/null)" ]; then
    echo "✅ Rust extension built"
else
    echo "⚠️  Warning: No Rust wheels found (this is OK if Rust is not available)"
fi
echo ""

# Build Python package
echo "🐍 Building Python package..."
uv build
echo "✅ Python package built"
echo ""

# Copy Rust wheel to main dist directory
if [ -d "rust-logger/dist" ] && [ "$(ls -A rust-logger/dist/*.whl 2>/dev/null)" ]; then
    echo "📦 Copying Rust wheels to dist/..."
    cp rust-logger/dist/*.whl dist/
    echo "✅ Wheels copied"
    echo ""
fi

# List built packages
echo "📋 Built packages:"
ls -lh dist/
echo ""

echo "✅ Build complete!"
echo ""
echo "📝 Next steps:"
echo "  1. Test locally: uv pip install dist/rotoger-*.whl"
echo "  2. Test on TestPyPI: uv publish --repository-url https://test.pypi.org/legacy/"
echo "  3. Publish to PyPI: uv publish"
echo ""
