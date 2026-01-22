#!/usr/bin/env python3
"""
Examples of using Rust logger implementation.
"""

import asyncio
import os
import time
from rotoger_rs import PyAsyncRotatingLogger


def example_basic_usage():
    """Basic usage example."""
    print("\n=== Basic Rust Logger Usage ===")
    
    logger = PyAsyncRotatingLogger(
        log_path="./logs/rust_basic.log",
        max_bytes=10 * 1024 * 1024,  # 10 MB
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,  # INFO
    )
    
    # Log messages
    logger.log(20, "Info message", {"key": "value"})
    logger.log(30, "Warning message", {"warning": "high_load"})
    logger.log(40, "Error message", {"error": "connection_failed"})
    
    # Wait for processing
    time.sleep(1.0)
    
    # Shutdown
    logger.shutdown()
    print("✓ Basic usage completed")


def example_high_throughput():
    """High throughput example."""
    print("\n=== High Throughput Rust Logger ===")
    
    logger = PyAsyncRotatingLogger(
        log_path="./logs/rust_throughput.log",
        max_bytes=100 * 1024 * 1024,  # 100 MB
        backup_count=10,
        queue_size=10000,  # Large queue
        flush_interval_secs=5.0,  # Less frequent flushing
        rotate_interval_secs=None,
        min_level=20,
    )
    
    num_messages = 100000
    print(f"Logging {num_messages} messages...")
    
    start = time.time()
    for i in range(num_messages):
        logger.log(20, "Throughput test", {"sequence": str(i)})
    
    elapsed = time.time() - start
    throughput = num_messages / elapsed
    
    print(f"  Time: {elapsed:.2f}s")
    print(f"  Throughput: {throughput:.0f} messages/second")
    
    # Wait for processing
    time.sleep(2.0)
    
    logger.shutdown()
    print("✓ High throughput test completed")


def example_with_rotation():
    """Example with time-based rotation."""
    print("\n=== Rust Logger with Rotation ===")
    
    logger = PyAsyncRotatingLogger(
        log_path="./logs/rust_rotation.log",
        max_bytes=1024,  # 1 KB (small for testing)
        backup_count=3,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=5.0,  # Rotate every 5 seconds
        min_level=20,
    )
    
    print("Logging messages for 15 seconds (should rotate every 5 seconds)...")
    
    for i in range(15):
        logger.log(20, f"Rotation test message {i}", {"sequence": str(i)})
        time.sleep(1.0)
    
    time.sleep(1.0)  # Let final messages process
    
    logger.shutdown()
    print("✓ Rotation test completed")
    print("Check logs - should see multiple rotated files")


def example_log_level_filtering():
    """Example of log level filtering."""
    print("\n=== Log Level Filtering ===")
    
    # Logger with WARNING level (skips DEBUG and INFO)
    logger = PyAsyncRotatingLogger(
        log_path="./logs/rust_filtering.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=30,  # WARNING (skips DEBUG=10, INFO=20)
    )
    
    print("Logging at different levels (WARNING level set)...")
    
    # These should be skipped
    logger.log(10, "Debug message (should be skipped)", None)
    logger.log(20, "Info message (should be skipped)", None)
    
    # These should execute
    logger.log(30, "Warning message (should execute)", None)
    logger.log(40, "Error message (should execute)", None)
    
    time.sleep(1.0)
    
    logger.shutdown()
    print("✓ Log level filtering test completed")
    print("Check log file - should only have WARNING and ERROR messages")


def example_structured_logging():
    """Structured logging example."""
    print("\n=== Structured Logging ===")
    
    logger = PyAsyncRotatingLogger(
        log_path="./logs/rust_structured.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,
    )
    
    # Structured logging with multiple fields
    logger.log(20, "User logged in", {
        "user_id": "12345",
        "username": "john_doe",
        "ip_address": "192.168.1.1",
        "timestamp": "2024-12-05T10:30:00Z"
    })
    
    logger.log(20, "Order processed", {
        "order_id": "67890",
        "customer_id": "12345",
        "amount": "99.99",
        "currency": "USD",
        "status": "completed"
    })
    
    time.sleep(1.0)
    
    logger.shutdown()
    print("✓ Structured logging completed")


def example_application_wide():
    """Application-wide logger example."""
    print("\n=== Application-Wide Logger ===")
    
    class Application:
        def __init__(self):
            self.logger = PyAsyncRotatingLogger(
                log_path="./logs/rust_app.log",
                max_bytes=10 * 1024 * 1024,
                backup_count=5,
                queue_size=1000,
                flush_interval_secs=1.0,
                rotate_interval_secs=None,
                min_level=20,
            )
        
        def start(self):
            self.logger.log(20, "Application started", {"pid": os.getpid()})
        
        def process_request(self, request_id):
            self.logger.log(20, "Processing request", {"request_id": request_id})
            # Simulate processing
            time.sleep(0.1)
            self.logger.log(20, "Request completed", {"request_id": request_id})
        
        def stop(self):
            self.logger.log(20, "Application stopping")
            self.logger.shutdown()
    
    # Use application
    app = Application()
    app.start()
    
    for i in range(5):
        app.process_request(f"req-{i}")
    
    app.stop()
    print("✓ Application-wide logger example completed")


def example_from_environment():
    """Example using environment variables."""
    print("\n=== Configuration from Environment ===")
    
    # Set environment variables
    os.environ["ROTOGER_LOG_PATH"] = "./logs"
    os.environ["ROTOGER_LOG_MAX_BYTES"] = "10485760"  # 10 MB
    os.environ["ROTOGER_LOG_BACKUP_COUNT"] = "5"
    os.environ["ROTOGER_QUEUE_SIZE"] = "1000"
    os.environ["ROTOGER_FLUSH_INTERVAL"] = "1.0"
    os.environ["ROTOGER_LOG_LEVEL"] = "INFO"
    
    logger = PyAsyncRotatingLogger(
        log_path=os.getenv("ROTOGER_LOG_PATH", "./logs/env_example.log"),
        max_bytes=int(os.getenv("ROTOGER_LOG_MAX_BYTES", 10 * 1024 * 1024)),
        backup_count=int(os.getenv("ROTOGER_LOG_BACKUP_COUNT", 5)),
        queue_size=int(os.getenv("ROTOGER_QUEUE_SIZE", 1000)),
        flush_interval_secs=float(os.getenv("ROTOGER_FLUSH_INTERVAL", 1.0)),
        rotate_interval_secs=None,
        min_level=20,  # INFO
    )
    
    logger.log(20, "Configured from environment", {"source": "env_vars"})
    
    time.sleep(1.0)
    
    logger.shutdown()
    print("✓ Environment configuration example completed")


def main():
    """Run all examples."""
    print("=" * 70)
    print("Rust Logger Usage Examples")
    print("=" * 70)
    
    try:
        example_basic_usage()
        example_high_throughput()
        example_with_rotation()
        example_log_level_filtering()
        example_structured_logging()
        example_application_wide()
        example_from_environment()
        
        print("\n" + "=" * 70)
        print("✅ All examples completed!")
        print("=" * 70)
        print("\nCheck log files in ./logs/ directory for output.")
        
    except ImportError:
        print("\n❌ Error: Rust logger not available")
        print("Build it with: cd rust-logger && ./build_python313.sh")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
