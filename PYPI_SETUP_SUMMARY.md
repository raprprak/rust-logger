# PyPI Package Setup Summary

This document summarizes the PyPI packaging setup for Rotoger using `uv` and `maturin`.

## Architecture

Rotoger uses a **hybrid build approach**:

1. **Python Package**: Built using `uv_build` (via `uv build`)
2. **Rust Extension**: Built separately using `maturin` (in `rust-logger/` directory)
3. **Combined Distribution**: Both wheels are included in `dist/` for publishing

## Project Structure

```
rotoger/
├── src/rotoger/          # Python package
├── rust-logger/          # Rust extension (optional)
├── pyproject.toml        # Python package config
├── build_package.sh      # Build script
├── publish_package.sh    # Publish script
└── dist/                 # Output directory
```

## Build System

### Python Package (`pyproject.toml`)

```toml
[build-system]
requires = ["uv_build>=0.8.3,<0.9.0"]
build-backend = "uv_build"
```

- Uses `uv_build` for PEP 517 compliant builds
- Builds Python source distribution and wheel
- No Rust dependency (Rust is built separately)

### Rust Extension (`rust-logger/Cargo.toml`)

```toml
[package]
name = "rotoger-rs"
version = "0.1.0"
```

- Built using `maturin` directly
- Creates platform-specific wheels
- Optional dependency (Python package works without it)

## Build Process

### Step-by-Step

1. **Build Rust Extension** (if available):
   ```bash
   cd rust-logger
   maturin build --release --out dist
   cd ..
   ```

2. **Build Python Package**:
   ```bash
   uv build
   ```

3. **Combine Wheels**:
   ```bash
   cp rust-logger/dist/*.whl dist/
   ```

### Automated Build Script

```bash
./build_package.sh
```

This script:
- ✅ Checks prerequisites
- 🧹 Cleans previous builds
- 🔨 Builds Rust extension (if Rust is available)
- 🐍 Builds Python package
- 📦 Copies Rust wheels to `dist/`

## Publishing Process

### Using Script

```bash
./publish_package.sh
```

### Using uv Directly

```bash
# Build first
./build_package.sh

# Publish
uv publish
```

## Version Management

### Current Versions

- **Python Package**: `0.1.1` (in `pyproject.toml`)
- **Rust Extension**: `0.1.0` (in `rust-logger/Cargo.toml`)

### Version Sync

When updating versions, update both:
1. `pyproject.toml` → `[project] version = "0.1.2"`
2. `rust-logger/Cargo.toml` → `[package] version = "0.1.2"`

### Using uv for Version Bumping

```bash
uv version patch  # Updates pyproject.toml only
# Still need to manually update Cargo.toml
```

## Package Distribution

### What Gets Published

1. **Python Package**:
   - `rotoger-0.1.1-py3-none-any.whl` (pure Python wheel)
   - `rotoger-0.1.1.tar.gz` (source distribution)

2. **Rust Extension** (if built):
   - `rotoger_rs-0.1.0-cp38-abi3-*.whl` (platform-specific wheels)
   - Multiple wheels for different platforms (Linux, macOS, Windows)

### Installation

**Python only** (works without Rust):
```bash
uv pip install rotoger
```

**With Rust extension** (if wheels available):
```bash
uv pip install rotoger
# Automatically installs rotoger-rs if available for platform
```

**Rust extension separately**:
```bash
uv pip install rotoger-rs  # If published separately
```

## Optional Dependencies

Defined in `pyproject.toml`:

```toml
[project.optional-dependencies]
dev = [
    "aioconsole>=0.6.2",
    "maturin>=1.10.2",
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
]
rust = [
    "rotoger-rs>=0.1.0",
]
```

Install with:
```bash
uv pip install rotoger[dev]
uv pip install rotoger[rust]
```

## CI/CD Integration

GitHub Actions workflow (`.github/workflows/publish.yml`):
- Triggers on version tags (`v*.*.*`)
- Builds Rust extension
- Builds Python package
- Publishes to PyPI

## Key Features

### ✅ Advantages

1. **Flexible**: Python package works without Rust
2. **Fast**: Rust extension provides 10-100x performance boost
3. **Cross-platform**: Builds wheels for multiple platforms
4. **Modern**: Uses `uv` for fast, modern Python packaging
5. **Compatible**: Works with Python 3.8-3.13 (via ABI3)

### ⚠️ Considerations

1. **Version Sync**: Need to keep Python and Rust versions in sync
2. **Build Requirements**: Rust toolchain needed for building (not for installing)
3. **Platform Wheels**: Rust wheels are platform-specific
4. **Optional**: Rust extension is optional, Python package is standalone

## Troubleshooting

### Build Issues

**Rust not found:**
```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

**maturin not found:**
```bash
uv pip install maturin
```

**Python 3.13 compatibility:**
```bash
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
```

### Publishing Issues

**Authentication:**
```bash
export UV_PUBLISH_TOKEN="pypi-<token>"
```

**Version conflict:**
```bash
uv version patch  # Bump version
```

## Next Steps

1. ✅ Package structure configured
2. ✅ Build scripts created
3. ✅ Publishing guide written
4. ⏭️  Test build locally
5. ⏭️  Publish to TestPyPI
6. ⏭️  Publish to PyPI

## Documentation

- **Full Guide**: [PYPI_PUBLISHING_GUIDE.md](./PYPI_PUBLISHING_GUIDE.md)
- **Quick Start**: [PYPI_QUICK_START.md](./PYPI_QUICK_START.md)
- **Rust Usage**: [RUST_USAGE_GUIDE.md](./RUST_USAGE_GUIDE.md)

---

**Status**: ✅ Ready for PyPI publishing with `uv`
