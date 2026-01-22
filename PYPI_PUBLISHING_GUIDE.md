# PyPI Publishing Guide for Rotoger

This guide explains how to build and publish Rotoger to PyPI using `uv` package manager.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Project Structure](#project-structure)
3. [Configuration](#configuration)
4. [Building the Package](#building-the-package)
5. [Publishing to PyPI](#publishing-to-pypi)
6. [Version Management](#version-management)
7. [CI/CD Integration](#cicd-integration)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### 1. Install Required Tools

**Install `uv`:**
```bash
pip install uv
# or
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Install Rust:**
```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env
```

**Install `maturin` (Rust-Python build tool):**
```bash
uv pip install maturin
```

### 2. PyPI Account Setup

1. **Create PyPI account**: https://pypi.org/account/register/
2. **Enable 2FA**: Required for PyPI (mandatory as of January 2024)
3. **Generate API token**:
   - Go to: https://pypi.org/manage/account/token/
   - Create a **package-scoped token** (recommended) or account-scoped token
   - Save the token securely (format: `pypi-...`)

### 3. Configure Authentication

**Option 1: Environment Variable (Recommended)**
```bash
export UV_PUBLISH_TOKEN="pypi-<your-token>"
```

**Option 2: Interactive (uv will prompt)**
```bash
# uv will prompt for token if not set
uv publish
```

**Option 3: Config File**
```bash
# ~/.config/uv/uv.toml or project-level uv.toml
[publish]
token = "pypi-<your-token>"
```

---

## Project Structure

Rotoger has a hybrid structure with both Python and Rust code:

```
rotoger/
├── src/
│   └── rotoger/
│       ├── __init__.py
│       ├── rust_backend.py
│       └── ...
├── rust-logger/          # Rust extension module
│   ├── Cargo.toml
│   ├── src/
│   │   └── lib.rs
│   └── ...
├── pyproject.toml        # Main package configuration
├── README.md
├── LICENSE
├── build_package.sh      # Build script
└── publish_package.sh    # Publish script
```

---

## Configuration

### `pyproject.toml` Overview

The `pyproject.toml` is configured with:

- **Build system**: `maturin` (for Rust extensions)
- **Package metadata**: Name, version, description, classifiers
- **Dependencies**: Python dependencies
- **Optional dependencies**: `dev` and `rust` extras

### Key Configuration Sections

```toml
[project]
name = "rotoger"
version = "0.1.1"
description = "High-performance async and sync logging..."
requires-python = ">=3.8"

[build-system]
requires = ["maturin>=1.10.2"]
build-backend = "maturin"
```

---

## Building the Package

### Method 1: Using Build Script (Recommended)

```bash
# Make script executable
chmod +x build_package.sh

# Build
./build_package.sh
```

This script:
1. ✅ Checks prerequisites (uv, cargo, maturin)
2. 🧹 Cleans previous builds
3. 🔨 Builds Rust extension (`rotoger-rs`)
4. 🐍 Builds Python package
5. 📦 Copies wheels to `dist/`

### Method 2: Manual Build

**Step 1: Build Rust Extension**
```bash
cd rust-logger
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
maturin build --release --out dist
cd ..
```

**Step 2: Build Python Package**
```bash
uv build
```

**Step 3: Copy Rust Wheels**
```bash
cp rust-logger/dist/*.whl dist/
```

### Build Output

After building, you'll have in `dist/`:
- `rotoger-0.1.1-py3-none-any.whl` (Python wheel)
- `rotoger-0.1.1.tar.gz` (Source distribution)
- `rotoger_rs-0.1.0-cp38-abi3-*.whl` (Rust extension wheel, platform-specific)

### Testing Local Build

```bash
# Install from local wheel
uv pip install dist/rotoger-*.whl

# Or install in development mode
cd rust-logger
maturin develop --release
cd ..
uv pip install -e .
```

---

## Publishing to PyPI

### Method 1: Using Publish Script (Recommended)

```bash
# Make script executable
chmod +x publish_package.sh

# Run publish script
./publish_package.sh
```

The script will:
1. ✅ Check prerequisites
2. ⚠️  Confirm version
3. 🧪 Optionally publish to TestPyPI first
4. 🔨 Build packages
5. 📤 Publish to PyPI

### Method 2: Using uv Directly

**Publish to TestPyPI (Recommended First Step)**
```bash
# Build first
./build_package.sh

# Publish to TestPyPI
uv publish --repository-url https://test.pypi.org/legacy/
```

**Test Installation from TestPyPI**
```bash
uv pip install --index-url https://test.pypi.org/simple/ rotoger
```

**Publish to PyPI**
```bash
uv publish
```

### Publishing Options

**Publish with specific token:**
```bash
UV_PUBLISH_TOKEN="pypi-<token>" uv publish
```

**Publish to custom repository:**
```bash
uv publish --repository-url https://custom-pypi.example.com/
```

**Dry run (check without publishing):**
```bash
# uv doesn't have a dry-run, but you can check packages:
uv pip install --dry-run dist/rotoger-*.whl
```

---

## Version Management

### Using uv for Version Bumping

```bash
# Patch version (0.1.1 -> 0.1.2)
uv version patch

# Minor version (0.1.1 -> 0.2.0)
uv version minor

# Major version (0.1.1 -> 1.0.0)
uv version major
```

This automatically:
- Updates version in `pyproject.toml`
- Creates a git tag (if in git repo)
- Commits the change (optional)

### Manual Version Update

Edit `pyproject.toml`:
```toml
[project]
version = "0.1.2"  # Update this
```

Also update Rust version in `rust-logger/Cargo.toml`:
```toml
[package]
version = "0.1.2"  # Keep in sync
```

### Version Tagging

After version bump, create a git tag:
```bash
git tag -a v0.1.2 -m "Release version 0.1.2"
git push origin v0.1.2
```

---

## CI/CD Integration

### GitHub Actions Example

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to PyPI

on:
  push:
    tags:
      - 'v*.*.*'  # Trigger on version tags
  workflow_dispatch:  # Manual trigger

jobs:
  build-and-publish:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      id-token: write  # For trusted publishing (recommended)
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Install Rust
        uses: dtolnay/rust-toolchain@stable
      
      - name: Install uv
        uses: astral-sh/setup-uv@v3
        with:
          version: "latest"
      
      - name: Install maturin
        run: uv pip install maturin
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      
      - name: Build Rust extension
        working-directory: rust-logger
        env:
          PYO3_USE_ABI3_FORWARD_COMPATIBILITY: 1
        run: |
          maturin build --release --out dist
      
      - name: Build Python package
        run: uv build
      
      - name: Copy Rust wheels
        run: cp rust-logger/dist/*.whl dist/ || true
      
      - name: Publish to PyPI
        env:
          UV_PUBLISH_TOKEN: ${{ secrets.PYPI_API_TOKEN }}
        run: uv publish
```

### Trusted Publishing (Recommended)

Instead of tokens, use PyPI's trusted publishing:

1. **Enable trusted publishing on PyPI**:
   - Go to: https://pypi.org/manage/account/publishing/
   - Add GitHub as a trusted publisher
   - Configure workflow name and branch/tag

2. **Update workflow** (no token needed):
```yaml
- name: Publish to PyPI
  uses: pypa/gh-action-pypi-publish@release/v1
  with:
    packages-dir: dist/
```

---

## Multi-Platform Builds

For publishing wheels for multiple platforms (Linux, macOS, Windows), use:

### Option 1: GitHub Actions Matrix

```yaml
strategy:
  matrix:
    os: [ubuntu-latest, macos-latest, windows-latest]
    python-version: ['3.8', '3.9', '3.10', '3.11', '3.12', '3.13']
```

### Option 2: Use cibuildwheel

```yaml
- name: Build wheels
  uses: pypa/cibuildwheel@v2
  env:
    CIBW_BUILD: "cp38-* cp39-* cp310-* cp311-* cp312-* cp313-*"
    CIBW_MANYLINUX_X86_64_IMAGE: manylinux2014
```

---

## Troubleshooting

### Error: "maturin not found"

```bash
uv pip install maturin
```

### Error: "Rust not installed"

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env
```

### Error: "Python 3.13 not supported"

Set environment variable:
```bash
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
```

### Error: "Package already exists"

Version already published. Bump version:
```bash
uv version patch
```

### Error: "Authentication failed"

Check token:
```bash
echo $UV_PUBLISH_TOKEN
# Should start with "pypi-"
```

### Error: "Wheel not found"

Ensure Rust extension is built:
```bash
cd rust-logger
maturin build --release --out dist
cd ..
cp rust-logger/dist/*.whl dist/
```

### Build Fails on Different Platform

Use Docker or CI/CD for cross-platform builds:
```bash
# Example: Build Linux wheel on macOS
docker run --rm -v $(pwd):/io ghcr.io/pyo3/maturin build --release
```

---

## Best Practices

### 1. Always Test on TestPyPI First

```bash
uv publish --repository-url https://test.pypi.org/legacy/
uv pip install --index-url https://test.pypi.org/simple/ rotoger
```

### 2. Use Semantic Versioning

- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes

### 3. Keep Versions in Sync

- `pyproject.toml` version
- `rust-logger/Cargo.toml` version
- Git tags

### 4. Include All Required Files

Ensure `pyproject.toml` includes:
- README.md
- LICENSE
- Source files (via `src/` layout)

### 5. Test Installation

After publishing, test in clean environment:
```bash
python -m venv test_env
source test_env/bin/activate
uv pip install rotoger
python -c "import rotoger; print(rotoger.__version__)"
```

### 6. Monitor PyPI Project Page

Check: https://pypi.org/project/rotoger/

Verify:
- ✅ Version number
- ✅ Description
- ✅ README rendering
- ✅ License
- ✅ Files included

---

## Quick Reference

### Build and Publish Workflow

```bash
# 1. Update version
uv version patch

# 2. Build
./build_package.sh

# 3. Test locally
uv pip install dist/rotoger-*.whl

# 4. Test on TestPyPI
uv publish --repository-url https://test.pypi.org/legacy/

# 5. Publish to PyPI
uv publish

# 6. Verify
uv pip install rotoger
```

### Environment Variables

```bash
# PyPI token
export UV_PUBLISH_TOKEN="pypi-<token>"

# Python 3.13 compatibility
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
```

---

## Additional Resources

- **uv Documentation**: https://docs.astral.sh/uv/
- **maturin Documentation**: https://maturin.rs/
- **PyPI Help**: https://pypi.org/help/
- **PEP 517**: https://peps.python.org/pep-0517/
- **PEP 518**: https://peps.python.org/pep-0518/

---

## Support

If you encounter issues:
1. Check this guide's troubleshooting section
2. Review `uv` and `maturin` documentation
3. Check PyPI project page for errors
4. Test with TestPyPI first

Happy publishing! 🚀
