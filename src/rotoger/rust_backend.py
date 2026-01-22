"""
Rust backend wrapper for Rotoger.

This module provides a Python interface to the Rust implementation,
with automatic fallback to Python implementation if Rust is not available.
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any

# Try to import Rust implementation
try:
    import rotoger_rs
    RUST_AVAILABLE = True
except ImportError:
    RUST_AVAILABLE = False
    rotoger_rs = None


class RustBackend:
    """Wrapper around Rust implementation."""
    
    def __init__(
        self,
        log_path: Path,
        max_bytes: int,
        backup_count: int,
        queue_size: int = 1000,
        flush_interval: float = 1.0,
        rotate_interval_seconds: Optional[float] = None,
        min_level: int = 20,  # INFO
    ):
        if not RUST_AVAILABLE:
            raise RuntimeError("Rust backend not available. Install with: pip install maturin && maturin develop")
        
        self.logger = rotoger_rs.PyAsyncRotatingLogger(
            log_path=str(log_path),
            max_bytes=max_bytes,
            backup_count=backup_count,
            queue_size=queue_size,
            flush_interval_secs=flush_interval,
            rotate_interval_secs=rotate_interval_seconds,
            min_level=min_level,
        )
    
    def log(self, level: int, message: str, fields: Optional[Dict[str, Any]] = None):
        """Log a message (synchronous wrapper)."""
        # Convert fields to dict if needed
        fields_dict = {}
        if fields:
            for k, v in fields.items():
                fields_dict[str(k)] = str(v)
        
        self.logger.log(level, message, fields_dict if fields_dict else None)
    
    def shutdown(self):
        """Shutdown logger."""
        self.logger.shutdown()


def is_rust_available() -> bool:
    """Check if Rust backend is available."""
    return RUST_AVAILABLE


def create_rust_backend(
    log_path: Path,
    max_bytes: int,
    backup_count: int,
    queue_size: int = 1000,
    flush_interval: float = 1.0,
    rotate_interval_seconds: Optional[float] = None,
    min_level: int = 20,
) -> Optional[RustBackend]:
    """Create Rust backend if available, None otherwise."""
    if not RUST_AVAILABLE:
        return None
    
    try:
        return RustBackend(
            log_path=log_path,
            max_bytes=max_bytes,
            backup_count=backup_count,
            queue_size=queue_size,
            flush_interval=flush_interval,
            rotate_interval_seconds=rotate_interval_seconds,
            min_level=min_level,
        )
    except Exception as e:
        print(f"Warning: Failed to create Rust backend: {e}")
        return None




