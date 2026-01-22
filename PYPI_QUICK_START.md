# PyPI Publishing Quick Start

Quick reference for building and publishing Rotoger to PyPI using `uv`.

## Prerequisites

```bash
# Install tools
pip install uv
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
uv pip install maturin
```

## Setup PyPI Token

```bash
# Get token from: https://pypi.org/manage/account/token/
export UV_PUBLISH_TOKEN="pypi-<your-token>"
```

## Quick Workflow

### 1. Update Version

```bash
# Patch: 0.1.1 -> 0.1.2
uv version patch

# Minor: 0.1.1 -> 0.2.0
uv version minor

# Major: 0.1.1 -> 1.0.0
uv version major
```

**Also update Rust version:**
```bash
# Edit rust-logger/Cargo.toml
# version = "0.1.2"  # Keep in sync with pyproject.toml
```

### 2. Build

```bash
./build_package.sh
```

### 3. Test Locally

```bash
uv pip install dist/rotoger-*.whl
python -c "import rotoger; print('OK')"
```

### 4. Test on TestPyPI

```bash
uv publish --repository-url https://test.pypi.org/legacy/
uv pip install --index-url https://test.pypi.org/simple/ rotoger
```

### 5. Publish to PyPI

```bash
uv publish
```

## One-Line Commands

```bash
# Build and publish (with confirmation)
./publish_package.sh

# Build only
./build_package.sh

# Publish only (after building)
uv publish
```

## Version Sync Checklist

- [ ] `pyproject.toml` version updated
- [ ] `rust-logger/Cargo.toml` version updated
- [ ] Git tag created: `git tag -a v0.1.2 -m "Release 0.1.2"`
- [ ] Tag pushed: `git push origin v0.1.2`

## Troubleshooting

**"maturin not found"**
```bash
uv pip install maturin
```

**"Rust not installed"**
```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env
```

**"Python 3.13 error"**
```bash
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
```

**"Package already exists"**
```bash
uv version patch  # Bump version
```

## Full Documentation

See [PYPI_PUBLISHING_GUIDE.md](./PYPI_PUBLISHING_GUIDE.md) for comprehensive details.
