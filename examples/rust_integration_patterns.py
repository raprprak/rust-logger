#!/usr/bin/env python3
"""
Different integration patterns for using Rust logger in applications.
"""

import asyncio
import os
from pathlib import Path

# Pattern 1: Direct Usage
try:
    from rotoger_rs import PyAsyncRotatingLogger
    RUST_AVAILABLE = True
except ImportError:
    RUST_AVAILABLE = False
    print("Rust logger not available")

from rotoger import AsyncRotoger


# ============================================================================
# Pattern 1: Direct Rust Logger Usage
# ============================================================================

def pattern_direct_usage():
    """Direct usage of Rust logger - maximum performance."""
    print("\n=== Pattern 1: Direct Rust Logger Usage ===")
    
    if not RUST_AVAILABLE:
        print("Rust logger not available, skipping...")
        return
    
    logger = PyAsyncRotatingLogger(
        log_path="./logs/direct.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,
    )
    
    logger.log(20, "Direct usage example", {"pattern": "direct"})
    logger.log(30, "Warning from Rust", {"level": "warning"})
    
    import time
    time.sleep(1.0)
    
    logger.shutdown()
    print("✓ Direct usage pattern completed")


# ============================================================================
# Pattern 2: Wrapper Class
# ============================================================================

class RustLoggerWrapper:
    """Wrapper class with Python-like interface."""
    
    def __init__(self, **kwargs):
        if not RUST_AVAILABLE:
            raise RuntimeError("Rust logger not available")
        self._logger = PyAsyncRotatingLogger(**kwargs)
    
    def debug(self, message, **kwargs):
        self._logger.log(10, message, kwargs)
    
    def info(self, message, **kwargs):
        self._logger.log(20, message, kwargs)
    
    def warning(self, message, **kwargs):
        self._logger.log(30, message, kwargs)
    
    def error(self, message, **kwargs):
        self._logger.log(40, message, kwargs)
    
    def critical(self, message, **kwargs):
        self._logger.log(50, message, kwargs)
    
    def shutdown(self):
        self._logger.shutdown()


def pattern_wrapper_class():
    """Using wrapper class for cleaner API."""
    print("\n=== Pattern 2: Wrapper Class ===")
    
    if not RUST_AVAILABLE:
        print("Rust logger not available, skipping...")
        return
    
    logger = RustLoggerWrapper(
        log_path="./logs/wrapper.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,
    )
    
    logger.info("Wrapper class example", pattern="wrapper")
    logger.warning("Warning from wrapper", level="warning")
    
    import time
    time.sleep(1.0)
    
    logger.shutdown()
    print("✓ Wrapper class pattern completed")


# ============================================================================
# Pattern 3: Factory with Fallback
# ============================================================================

class LoggerFactory:
    """Factory that returns best available logger."""
    
    @staticmethod
    def create(prefer_rust=True):
        """Create logger with automatic fallback."""
        if prefer_rust and RUST_AVAILABLE:
            return PyAsyncRotatingLogger(
                log_path="./logs/factory.log",
                max_bytes=10 * 1024 * 1024,
                backup_count=5,
                queue_size=1000,
                flush_interval_secs=1.0,
                rotate_interval_secs=None,
                min_level=20,
            ), True  # (logger, is_rust)
        else:
            return AsyncRotoger(), False  # (logger, is_rust)


def pattern_factory_fallback():
    """Factory pattern with automatic fallback."""
    print("\n=== Pattern 3: Factory with Fallback ===")
    
    logger, is_rust = LoggerFactory.create(prefer_rust=True)
    
    if is_rust:
        print("Using Rust logger")
        logger.log(20, "Factory example", {"pattern": "factory", "backend": "rust"})
        import time
        time.sleep(1.0)
        logger.shutdown()
    else:
        print("Using Python logger (Rust not available)")
        async def use_python():
            await logger.initialize()
            log = logger.get_logger()
            log.info("Factory example", pattern="factory", backend="python")
            await logger.shutdown()
        asyncio.run(use_python())
    
    print("✓ Factory pattern completed")


# ============================================================================
# Pattern 4: Context Manager
# ============================================================================

class RustLoggerContext:
    """Context manager for Rust logger."""
    
    def __init__(self, **kwargs):
        if not RUST_AVAILABLE:
            raise RuntimeError("Rust logger not available")
        self.kwargs = kwargs
        self.logger = None
    
    def __enter__(self):
        self.logger = PyAsyncRotatingLogger(**self.kwargs)
        return self.logger
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.logger:
            self.logger.shutdown()
        return False


def pattern_context_manager():
    """Context manager pattern."""
    print("\n=== Pattern 4: Context Manager ===")
    
    if not RUST_AVAILABLE:
        print("Rust logger not available, skipping...")
        return
    
    with RustLoggerContext(
        log_path="./logs/context.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,
    ) as logger:
        logger.log(20, "Context manager example", {"pattern": "context"})
        logger.log(30, "Automatic cleanup", {"feature": "shutdown"})
        
        import time
        time.sleep(1.0)
    
    print("✓ Context manager pattern completed")


# ============================================================================
# Pattern 5: Singleton Application Logger
# ============================================================================

class ApplicationLogger:
    """Singleton application-wide logger."""
    
    _instance = None
    _logger = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def initialize(self, **kwargs):
        """Initialize logger."""
        if self._logger is None:
            if RUST_AVAILABLE:
                self._logger = PyAsyncRotatingLogger(**kwargs)
                self._is_rust = True
            else:
                self._logger = AsyncRotoger()
                self._is_rust = False
        return self._logger
    
    async def get_logger(self):
        """Get logger instance."""
        if self._logger is None:
            raise RuntimeError("Logger not initialized")
        
        if self._is_rust:
            return self._logger
        else:
            await self._logger.initialize()
            return self._logger.get_logger()
    
    def shutdown(self):
        """Shutdown logger."""
        if self._logger:
            if self._is_rust:
                self._logger.shutdown()
            else:
                asyncio.run(self._logger.shutdown())
            self._logger = None


def pattern_singleton():
    """Singleton pattern for application-wide logger."""
    print("\n=== Pattern 5: Singleton Application Logger ===")
    
    logger_manager = ApplicationLogger()
    
    if RUST_AVAILABLE:
        logger = logger_manager.initialize(
            log_path="./logs/singleton.log",
            max_bytes=10 * 1024 * 1024,
            backup_count=5,
            queue_size=1000,
            flush_interval_secs=1.0,
            rotate_interval_secs=None,
            min_level=20,
        )
        
        logger.log(20, "Singleton example", {"pattern": "singleton"})
        
        import time
        time.sleep(1.0)
        
        logger_manager.shutdown()
    else:
        print("Rust logger not available, using Python fallback")
        async def use_python():
            await logger_manager.initialize()
            log = await logger_manager.get_logger()
            log.info("Singleton example", pattern="singleton")
            logger_manager.shutdown()
        asyncio.run(use_python())
    
    print("✓ Singleton pattern completed")


# ============================================================================
# Pattern 6: Configuration from Environment
# ============================================================================

def create_logger_from_env():
    """Create logger from environment variables."""
    if not RUST_AVAILABLE:
        return None
    
    return PyAsyncRotatingLogger(
        log_path=os.getenv("ROTOGER_LOG_PATH", "./logs/env.log"),
        max_bytes=int(os.getenv("ROTOGER_LOG_MAX_BYTES", 10 * 1024 * 1024)),
        backup_count=int(os.getenv("ROTOGER_LOG_BACKUP_COUNT", 5)),
        queue_size=int(os.getenv("ROTOGER_QUEUE_SIZE", 1000)),
        flush_interval_secs=float(os.getenv("ROTOGER_FLUSH_INTERVAL", 1.0)),
        rotate_interval_secs=float(os.getenv("ROTOGER_ROTATE_INTERVAL_SECONDS", 0)) or None,
        min_level={
            "DEBUG": 10,
            "INFO": 20,
            "WARNING": 30,
            "ERROR": 40,
            "CRITICAL": 50,
        }.get(os.getenv("ROTOGER_LOG_LEVEL", "INFO"), 20),
    )


def pattern_environment_config():
    """Configuration from environment variables."""
    print("\n=== Pattern 6: Environment Configuration ===")
    
    if not RUST_AVAILABLE:
        print("Rust logger not available, skipping...")
        return
    
    # Set environment
    os.environ["ROTOGER_LOG_PATH"] = "./logs"
    os.environ["ROTOGER_LOG_LEVEL"] = "INFO"
    
    logger = create_logger_from_env()
    
    logger.log(20, "Environment config example", {"pattern": "environment"})
    
    import time
    time.sleep(1.0)
    
    logger.shutdown()
    print("✓ Environment configuration pattern completed")


def main():
    """Run all integration pattern examples."""
    print("=" * 70)
    print("Rust Logger Integration Patterns")
    print("=" * 70)
    
    if not RUST_AVAILABLE:
        print("\n⚠️  Rust logger not available")
        print("Build it with: cd rust-logger && ./build_python313.sh")
        print("\nSome patterns will be skipped.")
    
    pattern_direct_usage()
    pattern_wrapper_class()
    pattern_factory_fallback()
    pattern_context_manager()
    pattern_singleton()
    pattern_environment_config()
    
    print("\n" + "=" * 70)
    print("✅ All integration patterns demonstrated!")
    print("=" * 70)


if __name__ == "__main__":
    main()
