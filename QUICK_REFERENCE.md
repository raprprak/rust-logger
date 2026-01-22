# Rotoger Quick Reference

Quick reference guide for common usage patterns.

## Import

```python
from rotoger import Rotoger, AsyncRotoger
```

## Synchronous Logging

```python
# Get logger (singleton)
logger = Rotoger().get_logger()

# Log messages
logger.debug("Debug message", key="value")
logger.info("Info message", key="value")
logger.warning("Warning message", key="value")
logger.error("Error message", key="value")
logger.critical("Critical message", key="value")
```

## Asynchronous Logging

### Context Manager (Recommended)

```python
async with AsyncRotoger() as rotoger:
    logger = rotoger.get_logger()
    logger.info("Message")
# Automatically shuts down
```

### Manual Initialization

```python
rotoger = AsyncRotoger()
await rotoger.initialize()
logger = rotoger.get_logger()
logger.info("Message")
await rotoger.shutdown()  # Important!
```

## Configuration

```bash
# Log directory
export ROTOGER_LOG_PATH="./logs"

# File size limit (10 MB)
export ROTOGER_LOG_MAX_BYTES=10485760

# Backup files to keep
export ROTOGER_LOG_BACKUP_COUNT=5

# Time-based rotation (1 hour)
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600

# Queue size (async)
export ROTOGER_QUEUE_SIZE=1000

# Flush interval (1 second)
export ROTOGER_FLUSH_INTERVAL=1.0

# Log level (INFO, WARNING, ERROR, etc.)
export ROTOGER_LOG_LEVEL=INFO
```

## Structured Logging

```python
logger.info(
    "Event description",
    field1="value1",
    field2=123,
    field3=True
)
```

## Context Variables

```python
import structlog

# Set context
structlog.contextvars.bind_contextvars(
    request_id="req-123",
    user_id=456
)

# All subsequent logs include context
logger.info("Message")  # Includes request_id, user_id

# Clear context
structlog.contextvars.clear_contextvars()
```

## Exception Logging

```python
try:
    risky_operation()
except Exception as e:
    logger.error(
        "Operation failed",
        error=str(e),
        exc_info=True  # Includes traceback
    )
```

## Common Patterns

### Application-Wide Logger

```python
rotoger = AsyncRotoger()

async def startup():
    await rotoger.initialize()

async def shutdown():
    await rotoger.shutdown()

# Use throughout app
logger = rotoger.get_logger()
```

### Per-Request Logger

```python
async def handle_request():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Processing request")
```

### High Throughput

```python
async with AsyncRotoger() as rotoger:
    logger = rotoger.get_logger()
    for i in range(10000):
        logger.info("Message", sequence=i)  # Non-blocking!
```

## Log Levels

- `DEBUG` (10): Detailed debug information
- `INFO` (20): General informational messages
- `WARNING` (30): Warning messages
- `ERROR` (40): Error messages
- `CRITICAL` (50): Critical error messages

## Rotation Examples

```bash
# Rotate every hour
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600

# Rotate daily
export ROTOGER_ROTATE_INTERVAL_SECONDS=86400

# Rotate every 5 minutes
export ROTOGER_ROTATE_INTERVAL_SECONDS=300

# Only size-based rotation
export ROTOGER_LOG_MAX_BYTES=10485760
# Don't set ROTOGER_ROTATE_INTERVAL_SECONDS

# Only time-based rotation
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600
export ROTOGER_LOG_MAX_BYTES=0
```

## File Naming

- Format: `YYYYMMDD_<PID>.log`
- Example: `20241205_12345.log`
- Rotated: `20241205_12345.log.1`, `.2`, `.3`, etc.

## Best Practices

1. ✅ Use async logger in async code
2. ✅ Always shutdown async logger
3. ✅ Use structured logging (keyword args)
4. ✅ Set appropriate log levels
5. ✅ Use context variables for scoping
6. ❌ Don't use sync logger in async code
7. ❌ Don't forget to shutdown async logger

## Troubleshooting

**Logs not appearing?**
- Check `ROTOGER_LOG_LEVEL`
- Check `ROTOGER_LOG_PATH`
- Check file permissions

**Event loop blocking?**
- Use `AsyncRotoger` not `Rotoger`
- Verify async logger is initialized

**High memory usage?**
- Reduce `ROTOGER_QUEUE_SIZE`
- Increase `ROTOGER_FLUSH_INTERVAL`
- Set higher `ROTOGER_LOG_LEVEL`
