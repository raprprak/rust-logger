#!/usr/bin/env python3
"""
Test script for Rust logger implementation.
"""

import time
from rotoger_rs import PyAsyncRotatingLogger

def test_rust_logger():
    """Test the Rust logger."""
    print("Testing Rust Logger Implementation")
    print("=" * 70)
    
    # Create logger
    logger = PyAsyncRotatingLogger(
        log_path="./test_rust.log",
        max_bytes=10 * 1024 * 1024,  # 10 MB
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,  # INFO
    )
    
    print("\n1. Testing basic logging...")
    logger.log(20, "Info message from Rust", {"test": "value1"})
    logger.log(30, "Warning message from Rust", {"test": "value2"})
    logger.log(40, "Error message from Rust", None)
    
    # Wait for processing
    time.sleep(1.0)
    
    print("   ✓ Messages logged")
    
    print("\n2. Testing performance...")
    num_messages = 10000
    start = time.time()
    
    for i in range(num_messages):
        logger.log(20, f"Performance test message {i}", {"sequence": str(i)})
    
    elapsed = time.time() - start
    throughput = num_messages / elapsed
    
    print(f"   Logged {num_messages} messages in {elapsed:.2f}s")
    print(f"   Throughput: {throughput:.0f} messages/second")
    
    # Wait for processing
    time.sleep(2.0)
    
    print("\n3. Testing log level filtering...")
    # These should be skipped (DEBUG < INFO)
    logger.log(10, "Debug message (should be skipped)", None)
    # This should execute
    logger.log(20, "Info message (should execute)", None)
    
    time.sleep(1.0)
    print("   ✓ Log level filtering tested")
    
    print("\n4. Shutting down...")
    logger.shutdown()
    print("   ✓ Shutdown complete")
    
    print("\n" + "=" * 70)
    print("✅ Rust logger test completed!")
    print("=" * 70)
    print("\nCheck test_rust.log for output.")


if __name__ == "__main__":
    test_rust_logger()




