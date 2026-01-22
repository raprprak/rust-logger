#!/usr/bin/env python3
"""
Basic usage examples for Rotoger logger.
"""

from rotoger import Rotoger, AsyncRotoger
import asyncio


def example_sync_basic():
    """Basic synchronous logging example."""
    print("\n=== Synchronous Basic Usage ===")
    
    logger = Rotoger().get_logger()
    
    logger.info("Application started", version="1.0.0")
    logger.info("User logged in", user_id=123, username="john")
    logger.warning("High memory usage", usage_mb=512)
    logger.error("Connection failed", host="example.com", error="timeout")


def example_sync_structured():
    """Structured logging example."""
    print("\n=== Synchronous Structured Logging ===")
    
    logger = Rotoger().get_logger()
    
    # Structured logging with multiple fields
    logger.info(
        "Order processed",
        order_id=12345,
        customer_id=67890,
        amount=99.99,
        currency="USD",
        status="completed"
    )


def example_sync_exception():
    """Exception logging example."""
    print("\n=== Synchronous Exception Logging ===")
    
    logger = Rotoger().get_logger()
    
    try:
        result = 10 / 0
    except ZeroDivisionError as e:
        logger.error(
            "Division by zero",
            numerator=10,
            denominator=0,
            exc_info=True  # Includes full traceback
        )


async def example_async_basic():
    """Basic asynchronous logging example."""
    print("\n=== Asynchronous Basic Usage ===")
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        logger.info("Async operation started", task="fetch_data")
        logger.info("Processing batch", items=50, batch_id="abc123")
        
        # Simulate async work
        await asyncio.sleep(0.1)
        
        logger.info("Async operation completed", duration_ms=100)


async def example_async_context_manager():
    """Async context manager example."""
    print("\n=== Async Context Manager ===")
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        logger.info("Using context manager", status="active")
        logger.info("Automatic cleanup", feature="enabled")
        # Context manager automatically calls shutdown on exit


async def example_async_manual():
    """Manual async initialization example."""
    print("\n=== Manual Async Initialization ===")
    
    rotoger = AsyncRotoger()
    await rotoger.initialize()
    
    try:
        logger = rotoger.get_logger()
        logger.info("Manual initialization", mode="explicit")
        logger.info("Must call shutdown", important=True)
    finally:
        await rotoger.shutdown()  # Important!


async def example_async_high_throughput():
    """High throughput async logging example."""
    print("\n=== High Throughput Async Logging ===")
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Log many messages rapidly (non-blocking)
        for i in range(1000):
            logger.info("High throughput message", sequence=i)
            # No blocking - returns immediately
        
        # Do other work while logs are written in background
        await asyncio.sleep(0.1)
        
        logger.info("All messages queued", total=1000)


def example_context_variables():
    """Context variables example."""
    print("\n=== Context Variables ===")
    
    import structlog
    from rotoger import Rotoger
    
    logger = Rotoger().get_logger()
    
    # Set context that applies to all subsequent logs
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id="req-123",
        user_id=456,
        session_id="sess-789"
    )
    
    # All these logs include request_id, user_id, session_id
    logger.info("Processing request")
    logger.info("Validating input")
    logger.info("Request completed")
    
    # Clear context
    structlog.contextvars.clear_contextvars()
    logger.info("After context cleared")  # No context variables


async def example_async_concurrent():
    """Concurrent async logging example."""
    print("\n=== Concurrent Async Logging ===")
    
    async def worker(worker_id, num_items):
        async with AsyncRotoger() as rotoger:
            logger = rotoger.get_logger()
            
            logger.info("Worker started", worker_id=worker_id)
            
            for i in range(num_items):
                logger.info(
                    "Processing item",
                    worker_id=worker_id,
                    item_id=i
                )
                await asyncio.sleep(0.01)
            
            logger.info("Worker completed", worker_id=worker_id)
    
    # Run multiple workers concurrently
    tasks = [worker(i, 10) for i in range(5)]
    await asyncio.gather(*tasks)


def main():
    """Run all examples."""
    print("=" * 70)
    print("Rotoger Usage Examples")
    print("=" * 70)
    
    # Sync examples
    example_sync_basic()
    example_sync_structured()
    example_sync_exception()
    example_context_variables()
    
    # Async examples
    asyncio.run(example_async_basic())
    asyncio.run(example_async_context_manager())
    asyncio.run(example_async_manual())
    asyncio.run(example_async_high_throughput())
    asyncio.run(example_async_concurrent())
    
    print("\n" + "=" * 70)
    print("✅ All examples completed!")
    print("=" * 70)
    print("\nCheck log files for output.")


if __name__ == "__main__":
    main()
