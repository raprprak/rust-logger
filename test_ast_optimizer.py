#!/usr/bin/env python3
"""
Test script for AST logging optimizer.

Demonstrates how logging calls are optimized based on log level.
"""

import ast
import logging
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rotoger.ast_optimizer import (
    optimize_source,
    optimize_ast,
    get_min_log_level,
    create_optimized_logger,
    OptimizedLogger
)


def test_source_optimization():
    """Test optimizing source code."""
    print("\n" + "=" * 70)
    print("Test 1: Source Code Optimization")
    print("=" * 70)
    
    source_code = """
def my_function():
    logger.debug("Debug message - expensive computation")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    
    # Some other code
    x = 1 + 1
    return x
"""
    
    print("\nOriginal code:")
    print(source_code)
    
    # Test with INFO level (should remove DEBUG)
    os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'
    optimized, removed = optimize_source(source_code)
    
    print(f"\nOptimized code (INFO level, removed {removed} calls):")
    print(optimized)
    
    # Test with WARNING level (should remove DEBUG and INFO)
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'
    optimized, removed = optimize_source(source_code)
    
    print(f"\nOptimized code (WARNING level, removed {removed} calls):")
    print(optimized)


def test_runtime_optimization():
    """Test runtime optimization with OptimizedLogger."""
    print("\n" + "=" * 70)
    print("Test 2: Runtime Optimization")
    print("=" * 70)
    
    import structlog
    
    # Create a regular logger
    structlog.configure(
        processors=[structlog.processors.JSONRenderer()],
        logger_factory=structlog.PrintLoggerFactory()
    )
    regular_logger = structlog.get_logger()
    
    # Create optimized logger
    os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'
    optimized_logger = create_optimized_logger(regular_logger)
    
    print("\nTesting with INFO level (DEBUG calls should be skipped):")
    
    import time
    
    # Measure time for regular logger (all calls executed)
    start = time.time()
    for i in range(1000):
        regular_logger.debug("Debug message", i=i)
        regular_logger.info("Info message", i=i)
    regular_time = time.time() - start
    
    # Measure time for optimized logger (DEBUG calls skipped)
    start = time.time()
    for i in range(1000):
        optimized_logger.debug("Debug message", i=i)
        optimized_logger.info("Info message", i=i)
    optimized_time = time.time() - start
    
    print(f"\nRegular logger time: {regular_time*1000:.2f}ms")
    print(f"Optimized logger time: {optimized_time*1000:.2f}ms")
    print(f"Speedup: {regular_time/optimized_time:.2f}x")


def test_ast_parsing():
    """Test AST parsing and optimization."""
    print("\n" + "=" * 70)
    print("Test 3: AST Parsing and Optimization")
    print("=" * 70)
    
    source = """
import logging

def process_data(data):
    logger = logging.getLogger(__name__)
    
    logger.debug(f"Processing {len(data)} items")
    logger.info("Starting processing")
    
    result = []
    for item in data:
        logger.debug(f"Processing item: {item}")
        result.append(item * 2)
    
    logger.info(f"Processed {len(result)} items")
    logger.warning("This is a warning")
    
    return result
"""
    
    print("\nOriginal AST:")
    tree = ast.parse(source)
    print(ast.dump(tree, indent=2)[:500] + "...")
    
    # Optimize with INFO level
    os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'
    optimized_tree, removed = optimize_ast(tree)
    
    print(f"\nOptimized AST (removed {removed} DEBUG calls):")
    print(ast.unparse(optimized_tree))


def benchmark_optimization():
    """Benchmark the performance improvement."""
    print("\n" + "=" * 70)
    print("Test 4: Performance Benchmark")
    print("=" * 70)
    
    import structlog
    import time
    
    # Setup
    structlog.configure(
        processors=[structlog.processors.JSONRenderer()],
        logger_factory=structlog.PrintLoggerFactory()
    )
    regular_logger = structlog.get_logger()
    
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'  # Only WARNING and above
    optimized_logger = create_optimized_logger(regular_logger)
    
    num_iterations = 10000
    
    # Test regular logger
    start = time.time()
    for i in range(num_iterations):
        regular_logger.debug("Debug message", i=i)
        regular_logger.info("Info message", i=i)
        regular_logger.warning("Warning message", i=i)
    regular_time = time.time() - start
    
    # Test optimized logger
    start = time.time()
    for i in range(num_iterations):
        optimized_logger.debug("Debug message", i=i)
        optimized_logger.info("Info message", i=i)
        optimized_logger.warning("Warning message", i=i)
    optimized_time = time.time() - start
    
    print(f"\nIterations: {num_iterations}")
    print(f"Log level: WARNING (DEBUG and INFO should be skipped)")
    print(f"\nRegular logger: {regular_time*1000:.2f}ms")
    print(f"Optimized logger: {optimized_time*1000:.2f}ms")
    print(f"Speedup: {regular_time/optimized_time:.2f}x")
    print(f"Time saved: {(regular_time - optimized_time)*1000:.2f}ms")


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("AST Logging Optimizer Tests")
    print("=" * 70)
    
    try:
        test_source_optimization()
        test_runtime_optimization()
        test_ast_parsing()
        benchmark_optimization()
        
        print("\n" + "=" * 70)
        print("✅ All tests completed!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()




