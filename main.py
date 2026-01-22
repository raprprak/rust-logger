import asyncio
import sys

from rotoger import Rotoger, AsyncRotoger


def demo_sync():
    """Demonstrate synchronous logging."""
    print("\n=== Synchronous Logging Demo ===")
    
    logger = Rotoger().get_logger()
    
    logger.info("Application started", version="1.0.0")
    logger.info("Processing data", records=100, status="success")
    logger.warning("High memory usage", usage_mb=512)
    logger.error("Connection failed", host="example.com", error="timeout")
    
    print("✓ Sync logs written")


async def demo_async():
    """Demonstrate asynchronous logging."""
    print("\n=== Asynchronous Logging Demo ===")
    
    # Method 1: Manual initialization
    async_rotoger = AsyncRotoger()
    await async_rotoger.initialize()
    
    logger = async_rotoger.get_logger()
    
    logger.info("Async operation started", task="fetch_data")
    logger.info("Processing async batch", items=50, batch_id="abc123")
    
    # Simulate async work
    await asyncio.sleep(0.1)
    
    logger.info("Async operation completed", duration_ms=100)
    
    # Graceful shutdown
    await async_rotoger.shutdown()
    
    print("✓ Async logs written and flushed")


async def demo_async_context_manager():
    """Demonstrate async context manager usage."""
    print("\n=== Async Context Manager Demo ===")
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        logger.info("Using context manager", status="active")
        logger.info("Automatic cleanup", feature="enabled")
        # Context manager automatically calls shutdown on exit
    
    print("✓ Context manager logs written and auto-flushed")


def main():
    """Run all demos."""
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "sync":
            demo_sync()
        elif mode == "async":
            asyncio.run(demo_async())
        elif mode == "context":
            asyncio.run(demo_async_context_manager())
        else:
            print(f"Unknown mode: {mode}")
            print("Usage: python main.py [sync|async|context]")
    else:
        # Run all demos
        demo_sync()
        asyncio.run(demo_async())
        asyncio.run(demo_async_context_manager())
        print("\n✅ All demos completed! Check the log files.")


if __name__ == "__main__":
    main()
