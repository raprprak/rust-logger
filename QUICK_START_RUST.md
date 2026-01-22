# Quick Start: Rust Implementation

## Why Rust?

- **10-100x faster** than pure Python
- **30-50% less memory** usage
- **Better concurrency** with Tokio
- **Memory safe** without garbage collection

## Quick Setup

### 1. Install Rust

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env
```

### 2. Install Maturin (Build Tool)

```bash
pip install maturin
```

### 3. Build Rust Module

**For Python 3.13:**
```bash
cd rust-logger
./build_python313.sh
# Or manually:
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
maturin develop --release
```

**For Python 3.12 or earlier:**
```bash
cd rust-logger
./build.sh
# Or manually:
maturin develop --release
```

### 4. Use in Python

```python
from rotoger_rs import PyAsyncRotatingLogger

logger = PyAsyncRotatingLogger(
    log_path="./logs/app.log",
    max_bytes=10 * 1024 * 1024,  # 10 MB
    backup_count=5,
    queue_size=1000,
    flush_interval_secs=1.0,
    rotate_interval_secs=3600.0,  # 1 hour
    min_level=20,  # INFO
)

# Log messages
logger.log(20, "Info message", {"key": "value"})
logger.log(30, "Warning message", None)

# Shutdown
logger.shutdown()
```

## Performance Comparison

Run the benchmark:

```bash
python benchmark_logging.py
```

Expected improvements:
- **Throughput**: 10-50x faster
- **Latency**: 5-20x lower
- **Memory**: 30-50% less
- **CPU**: 40-60% less

## Integration with Existing Code

The Rust backend can be used as a drop-in replacement. The Python wrapper (`rust_backend.py`) provides the same interface.

## Troubleshooting

### Build Fails

```bash
# Install Python dev headers
# macOS:
brew install python3

# Ubuntu/Debian:
sudo apt-get install python3-dev
```

### Import Error

```bash
# Make sure you built and installed
cd rust-logger
maturin develop --release
```

### Performance Not Better

- Make sure you're using `--release` build
- Check that Rust backend is actually being used
- Run benchmarks to verify

## Next Steps

See `RUST_IMPLEMENTATION.md` for detailed documentation.

