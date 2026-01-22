#!/bin/bash
# Publish script for Rotoger package using uv
# This script handles building and publishing to PyPI

set -e

echo "🚀 Publishing Rotoger to PyPI"
echo ""

# Check prerequisites
if ! command -v uv &> /dev/null; then
    echo "❌ Error: uv is not installed"
    echo "Install with: pip install uv"
    exit 1
fi

# Check if we're in the right directory
if [ ! -f "pyproject.toml" ]; then
    echo "❌ Error: pyproject.toml not found. Run from project root."
    exit 1
fi

# Get version
VERSION=$(grep -E '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/')
echo "📌 Publishing version: $VERSION"
echo ""

# Confirm before publishing
read -p "⚠️  Are you sure you want to publish version $VERSION to PyPI? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "❌ Publishing cancelled"
    exit 1
fi

# Check if we should publish to TestPyPI first
read -p "📦 Publish to TestPyPI first? (yes/no): " testpypi
if [ "$testpypi" = "yes" ]; then
    echo ""
    echo "🧪 Publishing to TestPyPI..."
    uv publish --repository-url https://test.pypi.org/legacy/
    echo ""
    echo "✅ Published to TestPyPI!"
    echo "📝 Test installation: uv pip install --index-url https://test.pypi.org/simple/ rotoger"
    echo ""
    read -p "✅ TestPyPI publish successful. Continue to PyPI? (yes/no): " continue_pypi
    if [ "$continue_pypi" != "yes" ]; then
        echo "❌ PyPI publishing cancelled"
        exit 0
    fi
    echo ""
fi

# Build packages
echo "🔨 Building packages..."
./build_package.sh

# Check if dist/ exists and has files
if [ ! -d "dist" ] || [ -z "$(ls -A dist/*.whl dist/*.tar.gz 2>/dev/null)" ]; then
    echo "❌ Error: No distribution files found in dist/"
    exit 1
fi

# Publish to PyPI
echo "📤 Publishing to PyPI..."
uv publish

echo ""
echo "✅ Successfully published to PyPI!"
echo ""
echo "📝 Verify at: https://pypi.org/project/rotoger/"
echo "📦 Install with: uv pip install rotoger"
echo ""
