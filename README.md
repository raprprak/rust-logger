# rotoger

A Python logging library with rotating file support in both **sync** and **async** versions.

## Features

- 🔄 Automatic log file rotation based on size and/or time
- 📊 JSON structured logging via `structlog`
- ⚡ Async version with non-blocking queue-based logging
- 🔒 Thread-safe singleton pattern
- 📅 Process and date-specific log files
- ⚙️ Configurable via environment variables

## Installation

```bash
pip install rotoger
```

## Usage

### Synchronous Version

```python
from rotoger import Rotoger

# Get logger instance (singleton)
logger = Rotoger().get_logger()

# Log messages
logger.info("Application started", user="admin", action="login")
logger.error("Error occurred", error="Connection timeout")
```

### Asynchronous Version

The async version uses a queue-based approach to prevent blocking the event loop:

```python
import asyncio
from rotoger import AsyncRotoger

async def main():
    # Initialize async logger
    async_rotoger = AsyncRotoger()
    await async_rotoger.initialize()
    
    logger = async_rotoger.get_logger()
    
    # Log messages (non-blocking)
    logger.info("Async operation started", task="fetch_data")
    logger.info("Processing complete", items=100)
    
    # Gracefully shutdown and flush logs
    await async_rotoger.shutdown()

asyncio.run(main())
```

#### Using Async Context Manager

```python
import asyncio
from rotoger import AsyncRotoger

async def main():
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Message logged", status="success")
        # Automatically flushes on exit

asyncio.run(main())
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ROTOGER_LOG_PATH` | `"."` | Directory for log files |
| `ROTOGER_LOG_MAX_BYTES` | `10485760` | Max file size before rotation (10 MB). Set to 0 to disable size-based rotation |
| `ROTOGER_LOG_BACKUP_COUNT` | `5` | Number of backup files to keep |
| `ROTOGER_ROTATE_INTERVAL_SECONDS` | `None` | Time-based rotation interval in seconds. Rotation occurs when this time elapses. Set to disable time-based rotation |
| `ROTOGER_QUEUE_SIZE` | `1000` | Queue size for async logger |
| `ROTOGER_FLUSH_INTERVAL` | `1.0` | Flush interval in seconds for async logger (0 = flush immediately) |

### Example Configuration

```bash
export ROTOGER_LOG_PATH="./logs"
export ROTOGER_LOG_MAX_BYTES=10485760  # 10 MB
export ROTOGER_LOG_BACKUP_COUNT=5
export ROTOGER_ROTATE_INTERVAL_SECONDS=3600  # Rotate every hour
export ROTOGER_QUEUE_SIZE=1000
export ROTOGER_FLUSH_INTERVAL=1.0  # Flush every 1 second
```

### Rotation Behavior

Rotoger supports both **size-based** and **time-based** rotation:

- **Size-based rotation**: Rotates when log file exceeds `ROTOGER_LOG_MAX_BYTES`
- **Time-based rotation**: Rotates when `ROTOGER_ROTATE_INTERVAL_SECONDS` elapses since file creation
- **Combined**: If both are set, rotation occurs when **either** condition is met
- **Examples**:
  - `ROTOGER_ROTATE_INTERVAL_SECONDS=3600` - Rotate every hour
  - `ROTOGER_ROTATE_INTERVAL_SECONDS=86400` - Rotate daily
  - `ROTOGER_ROTATE_INTERVAL_SECONDS=300` - Rotate every 5 minutes

## Log Format

Logs are written in JSON format with ISO timestamps:

```json
{"event": "Application started", "user": "admin", "action": "login", "level": "info", "timestamp": "2024-12-05T12:30:00.123456Z"}
```

## Log Files

Log files are named: `YYYYMMDD_<PID>.log`

Example: `20241205_12345.log`

When rotation occurs, files are renamed:
- `20241205_12345.log.1` (most recent backup)
- `20241205_12345.log.2`
- `20241205_12345.log.3`
- etc.

## Why Async?

The async version prevents blocking the event loop during file I/O operations:

- **Sync version**: Each log call blocks until data is written to disk
- **Async version**: Log calls add messages to a queue instantly, background task handles disk I/O

This is crucial for high-performance async applications where blocking the event loop can significantly degrade performance.

## License

MIT
