# Rotoger Examples

This directory contains practical examples of using Rotoger in different scenarios.

## Examples

### 1. `basic_usage.py`
Basic usage examples covering:
- Synchronous logging
- Asynchronous logging
- Structured logging
- Exception logging
- Context variables
- High throughput scenarios

**Run:**
```bash
python examples/basic_usage.py
```

### 2. `web_app_example.py`
FastAPI web application example showing:
- Application-wide logger initialization
- Request logging middleware
- Context variables for request scoping
- Error logging

**Run:**
```bash
python examples/web_app_example.py
# Then visit http://localhost:8000
```

### 3. `background_tasks_example.py`
Background task processing example showing:
- Queue processing with logging
- Error handling and logging
- Context variables for task scoping

**Run:**
```bash
python examples/background_tasks_example.py
```

## Usage Patterns

### Pattern 1: Application-Wide Logger

```python
from rotoger import AsyncRotoger

# Global instance
rotoger = AsyncRotoger()

async def startup():
    await rotoger.initialize()

async def shutdown():
    await rotoger.shutdown()

# Use throughout application
logger = rotoger.get_logger()
logger.info("Message")
```

### Pattern 2: Per-Request Logger

```python
async def handle_request(request):
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Processing request")
```

### Pattern 3: Per-Task Logger

```python
async def process_task(task_id):
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Task started", task_id=task_id)
```

## Best Practices

1. **Use context managers** for automatic cleanup
2. **Set context variables** for request/task scoping
3. **Use structured logging** with keyword arguments
4. **Set appropriate log levels** for your environment
5. **Always shutdown** async loggers properly
