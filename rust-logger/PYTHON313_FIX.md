# Python 3.13 Compatibility Fix

## Issue

PyO3 0.21.2 doesn't officially support Python 3.13. The error message indicates:
```
error: the configured Python interpreter version (3.13) is newer than PyO3's maximum supported version (3.12)
```

## Solutions

### Option 1: Use ABI3 Forward Compatibility (Recommended)

This uses Python's stable ABI which allows compatibility with newer Python versions:

```bash
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
maturin develop --release
```

### Option 2: Upgrade PyO3 (If Available)

Updated `Cargo.toml` to use PyO3 0.22 which has better Python 3.13 support:

```toml
pyo3 = { version = "0.22", features = ["auto-initialize", "abi3-py38"] }
```

### Option 3: Use Python 3.12

If you need to stick with PyO3 0.21, use Python 3.12 instead:

```bash
# Create new venv with Python 3.12
python3.12 -m venv .venv312
source .venv312/bin/activate
maturin develop --release
```

## Recommended Approach

Use **Option 1** (ABI3 forward compatibility) as it:
- Works with Python 3.13
- Maintains compatibility with older Python versions
- Uses Python's stable ABI
- No code changes needed

The build script has been updated to automatically set this environment variable.

## Build Command

```bash
cd rust-logger
./build.sh
# Or manually:
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
maturin develop --release
```




