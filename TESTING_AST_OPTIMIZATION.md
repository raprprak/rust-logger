# Testing AST Logging Optimization

This guide explains how to test the AST logging optimization feature in rotoger.

## Quick Start

Run the comprehensive test suite:

```bash
python test_ast_optimization.py
```

This will run all tests and show:
- Runtime optimization working
- Performance improvements
- AST source code optimization
- Integration with AsyncRotoger

## Test Methods

### 1. Runtime Optimization Test

Tests that logging calls are skipped based on log level:

```bash
# Set log level
export ROTOGER_LOG_LEVEL=WARNING

# Run test
python test_ast_optimization.py
```

**What it tests:**
- DEBUG and INFO calls are skipped when level is WARNING
- Only WARNING and ERROR calls are executed
- Verifies by checking log files

### 2. Performance Benchmark

Measures the speedup from optimization:

```bash
export ROTOGER_LOG_LEVEL=WARNING
python test_ast_optimization.py
```

**Expected results:**
- Optimized version should be 2-10x faster
- Time saved depends on number of skipped calls

### 3. AST Source Code Optimization

Tests compile-time optimization:

```python
from rotoger.ast_optimizer import optimize_source

source = """
def my_function():
    logger.debug("Debug")
    logger.info("Info")
    return 1
"""

optimized, removed = optimize_source(source, min_level=logging.WARNING)
# DEBUG and INFO calls removed from AST
```

### 4. Integration Test

Tests with real AsyncRotoger:

```python
import os
os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'

from rotoger import AsyncRotoger

async def test():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # This will be skipped (DEBUG < INFO)
        logger.debug("Expensive computation")
        
        # This will execute
        logger.info("Info message")
```

## Manual Testing

### Test 1: Verify Log Level Filtering

```python
import os
import asyncio
from rotoger import AsyncRotoger

async def test():
    # Set to WARNING level
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # These should be skipped
        logger.debug("Debug message")
        logger.info("Info message")
        
        # These should execute
        logger.warning("Warning message")
        logger.error("Error message")
        
        await asyncio.sleep(1)  # Let logs process
    
    # Check log file - should only have WARNING and ERROR

asyncio.run(test())
```

### Test 2: Performance Comparison

```python
import os
import asyncio
import time
from rotoger import AsyncRotoger

async def benchmark():
    num_iterations = 10000
    
    # Without optimization (DEBUG level)
    os.environ['ROTOGER_LOG_LEVEL'] = 'DEBUG'
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        start = time.time()
        for i in range(num_iterations):
            logger.debug("Message", i=i)
        time_debug = time.time() - start
    
    # With optimization (WARNING level)
    os.environ['ROTOGER_LOG_LEVEL'] = 'WARNING'
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        start = time.time()
        for i in range(num_iterations):
            logger.debug("Message", i=i)  # Should be skipped
        time_warning = time.time() - start
    
    print(f"DEBUG level: {time_debug*1000:.2f}ms")
    print(f"WARNING level: {time_warning*1000:.2f}ms")
    print(f"Speedup: {time_debug/time_warning:.2f}x")

asyncio.run(benchmark())
```

### Test 3: Verify Log File Contents

```python
import os
import asyncio
from pathlib import Path
from rotoger import AsyncRotoger

async def test():
    os.environ['ROTOGER_LOG_LEVEL'] = 'INFO'
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        logger.debug("Debug 1")
        logger.debug("Debug 2")
        logger.info("Info 1")
        logger.warning("Warning 1")
        
        await asyncio.sleep(1)
    
    # Check log file
    log_dir = Path(os.environ.get("ROTOGER_LOG_PATH", "."))
    log_files = list(log_dir.glob("*.log"))
    if log_files:
        latest = max(log_files, key=lambda p: p.stat().st_mtime)
        with open(latest) as f:
            content = f.read()
            print("DEBUG messages:", content.count('"level": "debug"'))
            print("INFO messages:", content.count('"level": "info"'))
            print("WARNING messages:", content.count('"level": "warning"'))
            # Should show: 0 DEBUG, 1 INFO, 1 WARNING

asyncio.run(test())
```

## Expected Results

### With ROTOGER_LOG_LEVEL=INFO (default):
- ✅ DEBUG calls: **Skipped** (fast, no I/O)
- ✅ INFO calls: **Executed**
- ✅ WARNING calls: **Executed**
- ✅ ERROR calls: **Executed**

### With ROTOGER_LOG_LEVEL=WARNING:
- ✅ DEBUG calls: **Skipped**
- ✅ INFO calls: **Skipped**
- ✅ WARNING calls: **Executed**
- ✅ ERROR calls: **Executed**

### Performance:
- Skipped calls should be **10-100x faster** than executed calls
- No queue operations for skipped calls
- No file I/O for skipped calls

## Troubleshooting

### Optimization not working?

1. **Check environment variable:**
   ```bash
   echo $ROTOGER_LOG_LEVEL
   ```

2. **Verify log level:**
   ```python
   from rotoger.ast_optimizer import get_min_log_level
   print(get_min_log_level())  # Should match your setting
   ```

3. **Check log file:**
   - Look for messages that should be skipped
   - If they appear, optimization isn't working

### Performance not improving?

1. **Check if calls are actually being skipped:**
   - Use test script to verify
   - Check log file contents

2. **Verify log level setting:**
   - Make sure ROTOGER_LOG_LEVEL is set correctly
   - Check that it's set before creating logger

3. **Test with more iterations:**
   - Small numbers may not show difference
   - Try 10,000+ iterations

## Advanced Testing

### Test AST Optimization Directly

```python
from rotoger.ast_optimizer import optimize_source, optimize_ast
import ast

source = """
def test():
    logger.debug("Debug")
    logger.info("Info")
    return 1
"""

# Optimize source
optimized_source, removed = optimize_source(source, min_level=logging.WARNING)
print(f"Removed {removed} calls")
print(optimized_source)

# Or optimize AST directly
tree = ast.parse(source)
optimized_tree, removed = optimize_ast(tree, min_level=logging.WARNING)
print(f"Removed {removed} calls from AST")
```

### Test OptimizedLogger Wrapper

```python
from rotoger.ast_optimizer import create_optimized_logger
import structlog

logger = structlog.get_logger()
optimized = create_optimized_logger(logger, min_level=logging.WARNING)

# These will be skipped
optimized.debug("Debug")
optimized.info("Info")

# These will execute
optimized.warning("Warning")
optimized.error("Error")
```

## Summary

The optimization works at **runtime** by checking log level before:
- Queuing messages (async)
- Executing expensive operations
- Writing to files

This provides significant performance improvements when log level is higher than DEBUG, especially in production where DEBUG messages are typically disabled.




