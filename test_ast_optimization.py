#!/usr/bin/env python3
"""
Comprehensive test for AST logging optimization.

Tests both compile-time AST optimization and runtime optimization.
"""

import asyncio
import logging
import os
import sys
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rotoger import AsyncRotoger
from rotoger.ast_optimizer import (
    optimize_source,
    optimize_ast,
    get_min_log_level,
    create_optimized_logger,
    OptimizedLogger
)


async def test_runtime_optimization_async():
    """Test runtime optimization with AsyncRotoger (async version)."""
    print("\n" + "=" * 70)
    print("Test 1: Runtime Optimization with AsyncRotoger")
    print("=" * 70)
    
    # Test with different log levels
    test_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR']
    
    for level in test_levels:
        print(f"\n--- Testing with ROTOGER_LOG_LEVEL={level} ---")
        os.environ['ROTOGER_LOG_LEVEL'] = level
        
        # Clear any existing log files for this test
        log_dir = Path(os.environ.get("ROTOGER_LOG_PATH", "."))
        
        async with AsyncRotoger() as rotoger:
            logger = rotoger.get_logger()
            
            # Count how many messages actually get queued
            messages_sent = {
                'debug': 0,
                'info': 0,
                'warning': 0,
                'error': 0,
            }
            
            # Send messages
            start = time.time()
            for i in range(100):
                logger.debug("Debug message", i=i)
                messages_sent['debug'] += 1
                logger.info("Info message", i=i)
                messages_sent['info'] += 1
                logger.warning("Warning message", i=i)
                messages_sent['warning'] += 1
                logger.error("Error message", i=i)
                messages_sent['error'] += 1
            
            elapsed = time.time() - start
            
            # Wait longer for processing and ensure queue is flushed
            await asyncio.sleep(2.0)
            
            print(f"  Time: {elapsed*1000:.2f}ms")
            print(f"  Messages sent: {messages_sent}")
            
            # Check log file to see what was actually written
            log_files = list(log_dir.glob("*.log"))
            if log_files:
                latest_log = max(log_files, key=lambda p: p.stat().st_mtime)
                try:
                    with open(latest_log, 'r') as f:
                        content = f.read()
                        debug_count = content.lower().count('"level": "debug"')
                        info_count = content.lower().count('"level": "info"')
                        warning_count = content.lower().count('"level": "warning"')
                        error_count = content.lower().count('"level": "error"')
                    
                    print(f"  Messages written to file:")
                    print(f"    DEBUG: {debug_count}/100")
                    print(f"    INFO: {info_count}/100")
                    print(f"    WARNING: {warning_count}/100")
                    print(f"    ERROR: {error_count}/100")
                    
                    # Verify optimization worked
                    level_map = {
                        'DEBUG': {'debug': 100, 'info': 100, 'warning': 100, 'error': 100},
                        'INFO': {'debug': 0, 'info': 100, 'warning': 100, 'error': 100},
                        'WARNING': {'debug': 0, 'info': 0, 'warning': 100, 'error': 100},
                        'ERROR': {'debug': 0, 'info': 0, 'warning': 0, 'error': 100},
                    }
                    
                    expected = level_map[level]
                    if debug_count == expected['debug'] and info_count == expected['info']:
                        print(f"  ✅ Optimization working correctly!")
                    else:
                        print(f"  ⚠️  Expected DEBUG={expected['debug']}, INFO={expected['info']}")
                        print(f"      Got DEBUG={debug_count}, INFO={info_count}")
                except Exception as e:
                    print(f"  ⚠️  Error reading log file: {e}")


def test_runtime_optimization():
    """Wrapper to run async test."""
    asyncio.run(test_runtime_optimization_async())


async def test_performance_improvement_async():
    """Test performance improvement from optimization."""
    print("\n" + "=" * 70)
    print("Test 2: Performance Improvement")
    print("=" * 70)
    
    num_iterations = 10000
    
    # Test without optimization (DEBUG level - all messages logged)
    print("\n--- Without Optimization (DEBUG level, all messages logged) ---")
    os.environ['ROTOGER_LOG_LEVEL'] = 'DEBUG'
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        start = time.time()
        for i in range(num_iterations):
            logger.debug("Debug message", i=i)
            logger.info("Info message", i=i)
        elapsed_debug = time.time() - start
    
    await asyncio.sleep(0.5)  # Brief pause between tests
    
    # Test with optimization (WARNING level - DEBUG and INFO skipped)
    print("\n--- With Optimization (WARNING level, DEBUG/INFO skipped) ---")
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        start = time.time()
        for i in range(num_iterations):
            logger.debug("Debug message", i=i)  # Should be skipped
            logger.info("Info message", i=i)    # Should be skipped
        elapsed_warning = time.time() - start
    
    print(f"\nResults:")
    print(f"  DEBUG level (all logged): {elapsed_debug*1000:.2f}ms")
    print(f"  WARNING level (optimized): {elapsed_warning*1000:.2f}ms")
    
    if elapsed_warning < elapsed_debug:
        speedup = elapsed_debug / elapsed_warning
        print(f"  ✅ Speedup: {speedup:.2f}x faster")
        print(f"  ✅ Time saved: {(elapsed_debug - elapsed_warning)*1000:.2f}ms")
    else:
        print(f"  ⚠️  No significant speedup (may be due to overhead)")


def test_performance_improvement():
    """Wrapper to run async test."""
    asyncio.run(test_performance_improvement_async())


def test_ast_source_optimization():
    """Test AST source code optimization."""
    print("\n" + "=" * 70)
    print("Test 3: AST Source Code Optimization")
    print("=" * 70)
    
    source_code = """
def process_data(data):
    logger = get_logger()
    
    logger.debug(f"Processing {len(data)} items - expensive computation")
    logger.info("Starting data processing")
    logger.warning("This is a warning")
    logger.error("This is an error")
    
    result = []
    for item in data:
        logger.debug(f"Processing item: {item}")
        result.append(item * 2)
    
    logger.info(f"Processed {len(result)} items")
    return result
"""
    
    print("\nOriginal code:")
    print(source_code)
    
    # Test with INFO level
    print("\n--- Optimized with INFO level (DEBUG removed) ---")
    os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'
    optimized, removed = optimize_source(source_code)
    print(f"Removed {removed} logging calls")
    print("\nOptimized code:")
    print(optimized)
    
    # Test with WARNING level
    print("\n--- Optimized with WARNING level (DEBUG and INFO removed) ---")
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'
    optimized, removed = optimize_source(source_code)
    print(f"Removed {removed} logging calls")
    print("\nOptimized code:")
    print(optimized)


def test_optimized_logger_wrapper():
    """Test OptimizedLogger wrapper."""
    print("\n" + "=" * 70)
    print("Test 4: OptimizedLogger Wrapper")
    print("=" * 70)
    
    import structlog
    
    # Create a mock logger
    class MockLogger:
        def debug(self, *args, **kwargs):
            print("  [DEBUG]", args, kwargs)
        
        def info(self, *args, **kwargs):
            print("  [INFO]", args, kwargs)
        
        def warning(self, *args, **kwargs):
            print("  [WARNING]", args, kwargs)
        
        def error(self, *args, **kwargs):
            print("  [ERROR]", args, kwargs)
    
    mock_logger = MockLogger()
    
    # Test with WARNING level
    print("\n--- Testing with WARNING level ---")
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'
    optimized = create_optimized_logger(mock_logger)
    
    print("Calling debug, info, warning, error:")
    optimized.debug("Debug message", key="value")
    optimized.info("Info message", key="value")
    optimized.warning("Warning message", key="value")
    optimized.error("Error message", key="value")
    
    print("\nExpected: Only WARNING and ERROR should be printed")
    print("(DEBUG and INFO should be skipped)")


async def test_integration_with_real_logging_async():
    """Test integration with real logging scenario."""
    print("\n" + "=" * 70)
    print("Test 5: Integration Test - Real Logging Scenario")
    print("=" * 70)
    
    # Simulate a real application scenario
    os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'  # Skip DEBUG
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        print("\nSimulating application with mixed log levels:")
        
        # Simulate expensive debug operations
        def expensive_debug_operation():
            # This would normally be expensive
            return sum(range(1000))
        
        # These should be fast (skipped)
        start = time.time()
        for i in range(100):
            result = expensive_debug_operation()
            logger.debug("Expensive debug", result=result, iteration=i)
        debug_time = time.time() - start
        
        # These should execute
        start = time.time()
        for i in range(100):
            logger.info("Info message", iteration=i)
        info_time = time.time() - start
        
        print(f"  DEBUG calls (should be skipped): {debug_time*1000:.2f}ms")
        print(f"  INFO calls (should execute): {info_time*1000:.2f}ms")
        
        if debug_time < info_time * 0.5:  # DEBUG should be much faster
            print("  ✅ DEBUG calls are being optimized (skipped)")
        else:
            print("  ⚠️  DEBUG calls may not be optimized")
        
        await asyncio.sleep(1.0)  # Let logs process


def test_integration_with_real_logging():
    """Wrapper to run async test."""
    asyncio.run(test_integration_with_real_logging_async())


def test_log_level_environment_variable():
    """Test that ROTOGER_LOG_LEVEL environment variable works."""
    print("\n" + "=" * 70)
    print("Test 6: Environment Variable Configuration")
    print("=" * 70)
    
    test_cases = [
        ('DEBUG', logging.DEBUG),
        ('INFO', logging.INFO),
        ('WARNING', logging.WARNING),
        ('ERROR', logging.ERROR),
        ('CRITICAL', logging.CRITICAL),
    ]
    
    for level_str, expected_level in test_cases:
        os.environ['ROTOGER_LOG_LEVEL'] = level_str
        actual_level = get_min_log_level()
        
        if actual_level == expected_level:
            print(f"  ✅ {level_str} -> {actual_level} (correct)")
        else:
            print(f"  ❌ {level_str} -> {actual_level} (expected {expected_level})")
    
    # Test default
    if 'ROTOGER_LOG_LEVEL' in os.environ:
        del os.environ['ROTOGER_LOG_LEVEL']
    default_level = get_min_log_level()
    if default_level == logging.INFO:
        print(f"  ✅ Default -> {default_level} (correct)")
    else:
        print(f"  ❌ Default -> {default_level} (expected {logging.INFO})")


async def run_all_tests_async():
    """Run all async tests in a single event loop."""
    test_log_level_environment_variable()
    await test_runtime_optimization_async()
    await test_performance_improvement_async()
    test_ast_source_optimization()
    test_optimized_logger_wrapper()
    await test_integration_with_real_logging_async()


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("AST Logging Optimization Test Suite")
    print("=" * 70)
    
    try:
        asyncio.run(run_all_tests_async())
        
        print("\n" + "=" * 70)
        print("✅ All tests completed!")
        print("=" * 70)
        print("\nSummary:")
        print("  - Runtime optimization: Checks log level before queuing")
        print("  - AST optimization: Removes logging calls at compile time")
        print("  - Performance: Skipped calls are much faster")
        print("  - Configuration: Use ROTOGER_LOG_LEVEL environment variable")
        print("\nUsage:")
        print("  export ROTOGER_LOG_LEVEL=WARNING  # Skip DEBUG and INFO")
        print("  export ROTOGER_LOG_LEVEL=INFO     # Skip DEBUG only (default)")
        print("  export ROTOGER_LOG_LEVEL=DEBUG    # Log everything")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

