# Comprehensive Usage Guide for Rotoger

This guide provides detailed instructions on how to use Rotoger in your Python applications.

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Synchronous Logging](#synchronous-logging)
4. [Asynchronous Logging](#asynchronous-logging)
5. [Configuration](#configuration)
6. [Advanced Features](#advanced-features)
7. [Best Practices](#best-practices)
8. [Examples](#examples)
9. [Troubleshooting](#troubleshooting)

---

## Installation

### Basic Installation

```bash
pip install rotoger
```

### Development Installation

```bash
git clone <repository-url>
cd rotoger
pip install -e .
```

### With Rust Backend (Optional, for better performance)

```bash
cd rust-logger
./build_python313.sh  # For Python 3.13
# or
./build.sh  # For Python 3.12 or earlier
```

---

## Quick Start

### Synchronous Logging

```python
from rotoger import Rotoger

# Get logger instance (singleton)
logger = Rotoger().get_logger()

# Log messages
logger.info("Application started", user="admin", action="login")
logger.error("Connection failed", host="example.com", error="timeout")
```

### Asynchronous Logging

```python
import asyncio
from rotoger import AsyncRotoger

async def main():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Async operation started", task="fetch_data")
        logger.info("Processing complete", items=100)

asyncio.run(main())
```

---

## Synchronous Logging

### Basic Usage

```python
from rotoger import Rotoger

# Initialize logger (singleton pattern)
logger = Rotoger().get_logger()

# Log at different levels
logger.debug("Debug message", key="value")
logger.info("Info message", key="value")
logger.warning("Warning message", key="value")
logger.error("Error message", key="value")
logger.critical("Critical message", key="value")
```

### Structured Logging

Rotoger uses `structlog` for structured logging. All keyword arguments become log fields:

```python
logger.info(
    "User logged in",
    user_id=12345,
    username="john_doe",
    ip_address="192.168.1.1",
    timestamp="2024-12-05T10:30:00Z"
)
```

**Output (JSON format):**
```json
{
  "event": "User logged in",
  "user_id": 12345,
  "username": "john_doe",
  "ip_address": "192.168.1.1",
  "timestamp": "2024-12-05T10:30:00Z",
  "level": "info",
  "timestamp": "2024-12-05T10:30:00.123456Z"
}
```

### Exception Logging

```python
try:
    result = risky_operation()
except Exception as e:
    logger.error(
        "Operation failed",
        operation="risky_operation",
        error=str(e),
        exc_info=True  # Includes full traceback
    )
```

### Context Variables

Use context variables for request-scoped logging:

```python
import structlog

# Set context that applies to all subsequent logs
structlog.contextvars.clear_contextvars()
structlog.contextvars.bind_contextvars(
    request_id="req-123",
    user_id=456,
    session_id="sess-789"
)

logger.info("Processing request")  # Includes request_id, user_id, session_id
logger.info("Another log")  # Also includes context
```

---

## Asynchronous Logging

### Method 1: Context Manager (Recommended)

```python
import asyncio
from rotoger import AsyncRotoger

async def main():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Log messages (non-blocking)
        logger.info("Task started", task_id=1)
        logger.info("Processing data", items=100)
        
        # Do other async work
        await asyncio.sleep(1)
        
        logger.info("Task completed", duration_ms=1000)
    
    # Logger automatically shuts down and flushes on exit

asyncio.run(main())
```

### Method 2: Manual Initialization

```python
import asyncio
from rotoger import AsyncRotoger

async def main():
    # Initialize
    rotoger = AsyncRotoger()
    await rotoger.initialize()
    
    logger = rotoger.get_logger()
    
    # Use logger
    logger.info("Message 1")
    logger.info("Message 2")
    
    # Shutdown (important: flushes queue)
    await rotoger.shutdown()

asyncio.run(main())
```

### Method 3: Application-Wide Logger

```python
import asyncio
from rotoger import AsyncRotoger

# Global logger instance
rotoger = None
logger = None

async def init_logging():
    global rotoger, logger
    rotoger = AsyncRotoger()
    await rotoger.initialize()
    logger = rotoger.get_logger()

async def cleanup_logging():
    global rotoger
    if rotoger:
        await rotoger.shutdown()

async def main():
    await init_logging()
    
    try:
        # Your application code
        logger.info("Application started")
        # ... rest of your code
    finally:
        await cleanup_logging()

asyncio.run(main())
```

### Non-Blocking Behavior

The async logger uses a queue-based approach. Log calls return immediately:

```python
async def high_performance_task():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # These calls are non-blocking - they return instantly
        for i in range(10000):
            logger.info("High throughput logging", sequence=i)
            # No blocking - event loop continues immediately
        
        # Do other work while logs are written in background
        await process_data()
```

---

## Configuration

### Environment Variables

Rotoger is configured via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `ROTOGER_LOG_PATH` | `"."` | Directory for log files |
| `ROTOGER_LOG_MAX_BYTES` | `10485760` | Max file size before rotation (10 MB). Set to 0 to disable size-based rotation |
| `ROTOGER_LOG_BACKUP_COUNT` | `5` | Number of backup files to keep |
| `ROTOGER_ROTATE_INTERVAL_SECONDS` | `None` | Time-based rotation interval in seconds. Set to disable time-based rotation |
| `ROTOGER_QUEUE_SIZE` | `1000` | Queue size for async logger |
| `ROTOGER_FLUSH_INTERVAL` | `1.0` | Flush interval in seconds for async logger (0 = flush immediately) |
| `ROTOGER_LOG_LEVEL` | `INFO` | Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL) |

### Setting Environment Variables

**Linux/macOS:**
```bash
export ROTOGER_LOG_PATH="./logs"
export ROTOGER_LOG_MAX_BYTES=10485760
export ROTOGER_LOG_BACKUP_COUNT=5
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600
export ROTOGER_QUEUE_SIZE=1000
export ROTOGER_FLUSH_INTERVAL=1.0
export ROTOGER_LOG_LEVEL=INFO
```

**Windows:**
```cmd
set ROTOGER_LOG_PATH=.\logs
set ROTOGER_LOG_MAX_BYTES=10485760
set ROTOGER_LOG_BACKUP_COUNT=5
set ROTOGER_ROTATE_INTERVAL_SECONDS=3600
set ROTOGER_QUEUE_SIZE=1000
set ROTOGER_FLUSH_INTERVAL=1.0
set ROTOGER_LOG_LEVEL=INFO
```

**In Python:**
```python
import os

os.environ["ROTOGER_LOG_PATH"] = "./logs"
os.environ["ROTOGER_LOG_MAX_BYTES"] = "10485760"
os.environ["ROTOGER_LOG_BACKUP_COUNT"] = "5"
os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "3600"
os.environ["ROTOGER_QUEUE_SIZE"] = "1000"
os.environ["ROTOGER_FLUSH_INTERVAL"] = "1.0"
os.environ["ROTOGER_LOG_LEVEL"] = "INFO"
```

### Configuration Examples

**Production Configuration:**
```bash
export ROTOGER_LOG_PATH="/var/log/myapp"
export ROTOGER_LOG_MAX_BYTES=52428800  # 50 MB
export ROTOGER_LOG_BACKUP_COUNT=10
export ROTOGER_ROTATE_INTERVAL_SECONDS=86400  # Daily rotation
export ROTOGER_QUEUE_SIZE=5000
export ROTOGER_FLUSH_INTERVAL=5.0
export ROTOGER_LOG_LEVEL=WARNING  # Only warnings and above
```

**Development Configuration:**
```bash
export ROTOGER_LOG_PATH="./logs"
export ROTOGER_LOG_MAX_BYTES=1048576  # 1 MB
export ROTOGER_LOG_BACKUP_COUNT=3
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600  # Hourly rotation
export ROTOGER_QUEUE_SIZE=1000
export ROTOGER_FLUSH_INTERVAL=1.0
export ROTOGER_LOG_LEVEL=DEBUG  # All logs
```

---

## Advanced Features

### Log Rotation

Rotoger supports both size-based and time-based rotation:

**Size-Based Rotation:**
```bash
export ROTOGER_LOG_MAX_BYTES=10485760  # 10 MB
# Rotation occurs when file exceeds 10 MB
```

**Time-Based Rotation:**
```bash
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600  # 1 hour
# Rotation occurs every hour
```

**Combined (Either condition triggers rotation):**
```bash
export ROTOGER_LOG_MAX_BYTES=10485760  # 10 MB
export ROTOGER_ROTATE_INTERVAL_SECONDS=86400  # 24 hours
# Rotates when file exceeds 10 MB OR 24 hours elapse
```

**Rotation Examples:**
- `ROTOGER_ROTATE_INTERVAL_SECONDS=3600` - Rotate every hour
- `ROTOGER_ROTATE_INTERVAL_SECONDS=86400` - Rotate daily
- `ROTOGER_ROTATE_INTERVAL_SECONDS=300` - Rotate every 5 minutes

### Log Level Optimization

Set `ROTOGER_LOG_LEVEL` to skip lower-level logs at runtime:

```python
import os

# Skip DEBUG logs (only INFO and above)
os.environ["ROTOGER_LOG_LEVEL"] = "INFO"

# Skip DEBUG and INFO (only WARNING and above)
os.environ["ROTOGER_LOG_LEVEL"] = "WARNING"

# Log everything
os.environ["ROTOGER_LOG_LEVEL"] = "DEBUG"
```

This provides performance benefits - skipped logs are checked instantly without queuing.

### Context Variables

Use context variables for request-scoped information:

```python
import structlog
from rotoger import AsyncRotoger

async def handle_request(request_id, user_id):
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Set context for this request
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            user_id=user_id
        )
        
        # All logs in this scope include request_id and user_id
        logger.info("Processing request")
        logger.info("Fetching data")
        logger.info("Request completed")

# Usage
await handle_request("req-123", 456)
```

### Exception Logging

```python
try:
    result = divide(10, 0)
except ZeroDivisionError as e:
    logger.error(
        "Division failed",
        numerator=10,
        denominator=0,
        exc_info=True  # Includes full traceback
    )
```

---

## Best Practices

### 1. Use Async Logger for Async Applications

```python
# ✅ Good: Use async logger in async code
async def async_function():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Message")

# ❌ Bad: Don't use sync logger in async code
async def async_function():
    logger = Rotoger().get_logger()  # Blocks event loop!
    logger.info("Message")
```

### 2. Always Shutdown Async Logger

```python
# ✅ Good: Context manager handles shutdown
async with AsyncRotoger() as rotoger:
    logger = rotoger.get_logger()
    logger.info("Message")

# ✅ Good: Manual shutdown
rotoger = AsyncRotoger()
await rotoger.initialize()
logger = rotoger.get_logger()
# ... use logger
await rotoger.shutdown()  # Important!

# ❌ Bad: Forgetting to shutdown
rotoger = AsyncRotoger()
await rotoger.initialize()
logger = rotoger.get_logger()
# Missing shutdown - logs may not be flushed!
```

### 3. Use Structured Logging

```python
# ✅ Good: Structured logging
logger.info(
    "User action",
    user_id=123,
    action="login",
    ip="192.168.1.1"
)

# ❌ Bad: String formatting
logger.info(f"User {user_id} performed {action} from {ip}")
```

### 4. Set Appropriate Log Levels

```python
# ✅ Good: Appropriate levels
logger.debug("Detailed debug info", data=large_object)
logger.info("Normal operation", status="success")
logger.warning("Unusual condition", condition="high_load")
logger.error("Error occurred", error=str(e))

# ❌ Bad: Everything at INFO
logger.info("Debug message")  # Should be DEBUG
logger.info("Error occurred")  # Should be ERROR
```

### 5. Use Context Variables for Request Scoping

```python
# ✅ Good: Context variables
structlog.contextvars.bind_contextvars(request_id="req-123")
logger.info("Processing")  # Includes request_id

# ❌ Bad: Passing same data repeatedly
logger.info("Processing", request_id="req-123")
logger.info("Validating", request_id="req-123")
logger.info("Complete", request_id="req-123")
```

### 6. Configure for Environment

```python
import os

# Production
if os.getenv("ENV") == "production":
    os.environ["ROTOGER_LOG_LEVEL"] = "WARNING"
    os.environ["ROTOGER_LOG_PATH"] = "/var/log/app"
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "86400"  # Daily

# Development
else:
    os.environ["ROTOGER_LOG_LEVEL"] = "DEBUG"
    os.environ["ROTOGER_LOG_PATH"] = "./logs"
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "3600"  # Hourly
```

---

## Examples

### Example 1: Web Application

```python
from fastapi import FastAPI, Request
from rotoger import AsyncRotoger
import structlog

app = FastAPI()
rotoger = AsyncRotoger()

@app.on_event("startup")
async def startup():
    await rotoger.initialize()

@app.on_event("shutdown")
async def shutdown():
    await rotoger.shutdown()

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    logger = rotoger.get_logger()
    
    # Set request context
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request.headers.get("X-Request-ID"),
        method=request.method,
        path=request.url.path
    )
    
    logger.info("Request started")
    
    response = await call_next(request)
    
    logger.info(
        "Request completed",
        status_code=response.status_code,
        duration_ms=0  # Calculate actual duration
    )
    
    return response

@app.get("/users/{user_id}")
async def get_user(user_id: int):
    logger = rotoger.get_logger()
    logger.info("Fetching user", user_id=user_id)
    # ... fetch user logic
    return {"user_id": user_id}
```

### Example 2: Background Task Processing

```python
import asyncio
from rotoger import AsyncRotoger

async def process_items(items):
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        logger.info("Processing started", item_count=len(items))
        
        for i, item in enumerate(items):
            try:
                result = await process_item(item)
                logger.info(
                    "Item processed",
                    item_id=item.id,
                    sequence=i,
                    status="success"
                )
            except Exception as e:
                logger.error(
                    "Item processing failed",
                    item_id=item.id,
                    sequence=i,
                    error=str(e),
                    exc_info=True
                )
        
        logger.info("Processing completed", total=len(items))

async def process_item(item):
    # Your processing logic
    await asyncio.sleep(0.1)
    return {"processed": True}
```

### Example 3: Long-Running Service

```python
import asyncio
import signal
from rotoger import AsyncRotoger

class Service:
    def __init__(self):
        self.rotoger = AsyncRotoger()
        self.logger = None
        self.running = False
    
    async def start(self):
        await self.rotoger.initialize()
        self.logger = self.rotoger.get_logger()
        self.running = True
        
        self.logger.info("Service started", pid=os.getpid())
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._handle_signal)
        signal.signal(signal.SIGINT, self._handle_signal)
        
        # Main loop
        while self.running:
            await self._do_work()
            await asyncio.sleep(1)
    
    async def _do_work(self):
        self.logger.info("Doing work", iteration=self.iteration)
        # Your work here
        await asyncio.sleep(0.1)
    
    def _handle_signal(self, signum, frame):
        self.logger.warning("Received signal", signal=signum)
        self.running = False
    
    async def stop(self):
        self.logger.info("Service stopping")
        await self.rotoger.shutdown()

# Run service
async def main():
    service = Service()
    try:
        await service.start()
    finally:
        await service.stop()

asyncio.run(main())
```

### Example 4: CLI Application

```python
from rotoger import Rotoger
import sys

def main():
    # Setup logging
    logger = Rotoger().get_logger()
    
    logger.info("CLI application started", args=sys.argv[1:])
    
    try:
        # Your CLI logic
        result = process_arguments(sys.argv[1:])
        logger.info("Command completed", result=result)
        return 0
    except Exception as e:
        logger.error(
            "Command failed",
            error=str(e),
            exc_info=True
        )
        return 1

if __name__ == "__main__":
    sys.exit(main())
```

### Example 5: High-Performance Async Application

```python
import asyncio
from rotoger import AsyncRotoger

async def high_throughput_worker(worker_id, num_items):
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        logger.info("Worker started", worker_id=worker_id)
        
        for i in range(num_items):
            # Log without blocking
            logger.info(
                "Processing item",
                worker_id=worker_id,
                item_id=i,
                total=num_items
            )
            
            # Do actual work
            await process_item(i)
        
        logger.info("Worker completed", worker_id=worker_id, items=num_items)

async def process_item(item_id):
    # Simulate work
    await asyncio.sleep(0.001)

async def main():
    # Run multiple workers concurrently
    tasks = [
        high_throughput_worker(i, 10000)
        for i in range(10)
    ]
    
    await asyncio.gather(*tasks)

asyncio.run(main())
```

---

## Troubleshooting

### Issue: Logs Not Appearing

**Check:**
1. Log level setting:
   ```python
   import os
   print(os.getenv("ROTOGER_LOG_LEVEL"))  # Should match your log calls
   ```

2. Log file location:
   ```python
   import os
   log_path = os.getenv("ROTOGER_LOG_PATH", ".")
   print(f"Logs should be in: {log_path}")
   ```

3. File permissions:
   ```bash
   ls -la <log_directory>
   # Ensure write permissions
   ```

### Issue: Async Logger Not Flushing

**Solution:** Always call `shutdown()`:
```python
# ✅ Good
async with AsyncRotoger() as rotoger:
    logger = rotoger.get_logger()
    logger.info("Message")
# Automatically flushes

# ✅ Good
rotoger = AsyncRotoger()
await rotoger.initialize()
logger = rotoger.get_logger()
logger.info("Message")
await rotoger.shutdown()  # Important!
```

### Issue: High Memory Usage

**Solutions:**
1. Reduce queue size:
   ```bash
   export ROTOGER_QUEUE_SIZE=500
   ```

2. Increase flush frequency:
   ```bash
   export ROTOGER_FLUSH_INTERVAL=0.5  # Flush every 0.5 seconds
   ```

3. Set higher log level:
   ```bash
   export ROTOGER_LOG_LEVEL=WARNING  # Skip DEBUG and INFO
   ```

### Issue: Event Loop Blocking

**Check if using sync logger in async code:**
```python
# ❌ Bad: Blocks event loop
async def async_function():
    logger = Rotoger().get_logger()  # Synchronous!
    logger.info("Message")

# ✅ Good: Non-blocking
async def async_function():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Message")
```

### Issue: Log Rotation Not Working

**Check:**
1. File size limit:
   ```bash
   export ROTOGER_LOG_MAX_BYTES=1048576  # 1 MB for testing
   ```

2. Time interval:
   ```bash
   export ROTOGER_ROTATE_INTERVAL_SECONDS=60  # 1 minute for testing
   ```

3. File permissions for rotation

### Issue: Performance Issues

**Optimizations:**
1. Use async logger for async applications
2. Set appropriate log level (skip DEBUG in production)
3. Increase queue size if needed
4. Consider Rust backend for maximum performance

---

## Migration Guide

### From Standard Logging

```python
# Before (standard logging)
import logging
logger = logging.getLogger(__name__)
logger.info("Message")

# After (Rotoger sync)
from rotoger import Rotoger
logger = Rotoger().get_logger()
logger.info("Message")
```

### From Async Application

```python
# Before (blocking)
import logging
logger = logging.getLogger(__name__)
logger.info("Message")  # Blocks!

# After (non-blocking)
from rotoger import AsyncRotoger
async with AsyncRotoger() as rotoger:
    logger = rotoger.get_logger()
    logger.info("Message")  # Non-blocking!
```

---

## API Reference

### Rotoger (Sync)

```python
from rotoger import Rotoger

# Get logger (singleton)
logger = Rotoger().get_logger()

# Log methods
logger.debug(message, **kwargs)
logger.info(message, **kwargs)
logger.warning(message, **kwargs)
logger.error(message, **kwargs)
logger.critical(message, **kwargs)
```

### AsyncRotoger (Async)

```python
from rotoger import AsyncRotoger

# Context manager (recommended)
async with AsyncRotoger() as rotoger:
    logger = rotoger.get_logger()
    logger.info("Message")

# Manual initialization
rotoger = AsyncRotoger()
await rotoger.initialize()
logger = rotoger.get_logger()
# ... use logger
await rotoger.shutdown()
```

---

## Additional Resources

- **README.md**: Overview and quick start
- **TESTING_ASYNC_LOGGING.md**: Testing async logging
- **TESTING_EVENT_LOOP.md**: Event loop blocking tests
- **RUST_IMPLEMENTATION.md**: Rust backend documentation
- **QUICK_START_RUST.md**: Rust backend quick start

---

## Support

For issues, questions, or contributions, please refer to the project repository.
