# Rust Logger Quick Start Guide

Quick reference for using the Rust implementation.

## Installation

```bash
# 1. Install Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# 2. Install maturin
pip install maturin

# 3. Build Rust module
cd rust-logger
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1  # For Python 3.13
maturin develop --release
```

## Basic Usage

```python
from rotoger_rs import PyAsyncRotatingLogger

# Create logger
logger = PyAsyncRotatingLogger(
    log_path="./logs/app.log",
    max_bytes=10 * 1024 * 1024,  # 10 MB
    backup_count=5,
    queue_size=1000,
    flush_interval_secs=1.0,
    rotate_interval_secs=None,
    min_level=20,  # INFO
)

# Log messages
logger.log(20, "Info message", {"key": "value"})
logger.log(30, "Warning message", None)

# Shutdown (important!)
logger.shutdown()
```

## Log Levels

```python
logger.log(10, "Debug", None)      # DEBUG
logger.log(20, "Info", None)       # INFO
logger.log(30, "Warning", None)    # WARNING
logger.log(40, "Error", None)      # ERROR
logger.log(50, "Critical", None)   # CRITICAL
```

## Integration Patterns

### Pattern 1: Direct Usage
```python
from rotoger_rs import PyAsyncRotatingLogger

logger = PyAsyncRotatingLogger(...)
logger.log(20, "Message", {"key": "value"})
logger.shutdown()
```

### Pattern 2: With Fallback
```python
from rotoger.rust_backend import create_rust_backend, is_rust_available
from rotoger import AsyncRotoger

if is_rust_available():
    logger = create_rust_backend(...)
else:
    logger = AsyncRotoger()
```

### Pattern 3: Context Manager
```python
class RustLoggerContext:
    def __init__(self, **kwargs):
        self.logger = PyAsyncRotatingLogger(**kwargs)
    def __enter__(self):
        return self.logger
    def __exit__(self, *args):
        self.logger.shutdown()

with RustLoggerContext(...) as logger:
    logger.log(20, "Message", None)
```

## Configuration

```python
import os

logger = PyAsyncRotatingLogger(
    log_path=os.getenv("ROTOGER_LOG_PATH", "./logs/app.log"),
    max_bytes=int(os.getenv("ROTOGER_LOG_MAX_BYTES", 10 * 1024 * 1024)),
    backup_count=int(os.getenv("ROTOGER_LOG_BACKUP_COUNT", 5)),
    queue_size=int(os.getenv("ROTOGER_QUEUE_SIZE", 1000)),
    flush_interval_secs=float(os.getenv("ROTOGER_FLUSH_INTERVAL", 1.0)),
    rotate_interval_secs=float(os.getenv("ROTOGER_ROTATE_INTERVAL_SECONDS", 0)) or None,
    min_level=20,
)
```

## Examples

See:
- `examples/rust_logger_examples.py` - Basic usage examples
- `examples/rust_integration_patterns.py` - Integration patterns

## Performance

Expected improvements:
- **10-100x faster** than Python
- **30-50% less memory**
- **Better async performance**

Run benchmarks to verify:
```bash
python benchmark_logging.py
```

## Troubleshooting

**Not found?** Build it:
```bash
cd rust-logger && ./build_python313.sh
```

**Build fails?** Check:
- Rust installed: `rustc --version`
- Python dev headers installed
- For Python 3.13: Set `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1`

For detailed information, see `RUST_USAGE_GUIDE.md`.
