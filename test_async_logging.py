#!/usr/bin/env python3
"""
Comprehensive test script for async logging.

This script demonstrates:
1. Non-blocking async logging while waiting for user input
2. Concurrent log operations
3. Performance under load
4. Graceful shutdown with queue flushing
"""

import asyncio
import sys
import time
from pathlib import Path

# Add src to path for local testing
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from aioconsole import ainput
except ImportError:
    print("Warning: aioconsole not installed. Install it with: pip install aioconsole")
    print("Falling back to blocking input (this will block the event loop)")
    async def ainput(prompt=""):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, input, prompt)

from rotoger import AsyncRotoger


async def event_loop_monitor(duration: float = 30.0):
    """Monitor event loop responsiveness to detect blocking."""
    start_time = time.time()
    check_interval = 0.1  # Check every 100ms
    last_check = time.time()
    max_delay = 0.0
    delay_count = 0
    
    print("\n[Event Loop Monitor] Started - checking for blocking operations...")
    
    while (time.time() - start_time) < duration:
        await asyncio.sleep(check_interval)
        current_time = time.time()
        actual_delay = current_time - last_check - check_interval
        
        if actual_delay > 0.05:  # More than 50ms delay indicates blocking
            delay_count += 1
            if actual_delay > max_delay:
                max_delay = actual_delay
            print(f"⚠️  Event loop delay detected: {actual_delay*1000:.2f}ms")
        
        last_check = current_time
    
    print(f"\n[Event Loop Monitor] Results:")
    print(f"  - Max delay: {max_delay*1000:.2f}ms")
    print(f"  - Delay events: {delay_count}")
    if max_delay < 0.01:
        print("  ✅ Event loop is NOT blocked - logging is truly async!")
    elif max_delay < 0.1:
        print("  ⚠️  Minor delays detected - acceptable for async operations")
    else:
        print("  ❌ Significant delays detected - event loop may be blocked!")


async def background_logging_task(logger, task_id: int, duration: float = 5.0):
    """Background task that continuously logs messages."""
    start_time = time.time()
    count = 0
    
    while (time.time() - start_time) < duration:
        logger.info(
            f"Background task {task_id} message",
            task_id=task_id,
            message_number=count,
            timestamp=time.time()
        )
        count += 1
        await asyncio.sleep(0.1)  # Log every 100ms
    
    logger.info(
        f"Background task {task_id} completed",
        task_id=task_id,
        total_messages=count
    )
    return count


async def burst_logging(logger, burst_size: int = 100):
    """Send a burst of log messages rapidly."""
    logger.info("Starting burst logging", burst_size=burst_size)
    start_time = time.time()
    
    for i in range(burst_size):
        logger.info(
            "Burst message",
            sequence=i,
            timestamp=time.time()
        )
    
    elapsed = time.time() - start_time
    logger.info(
        "Burst logging completed",
        burst_size=burst_size,
        elapsed_seconds=elapsed,
        messages_per_second=burst_size / elapsed if elapsed > 0 else 0
    )


async def test_rotation(logger, target_size: int = 1024):
    """Test log rotation by writing enough data to trigger rotation."""
    logger.info("Testing log rotation", target_size=target_size)
    
    # Write a large message repeatedly to trigger rotation
    large_message = "X" * 100  # 100 bytes per message
    messages_needed = (target_size // len(large_message)) + 10
    
    for i in range(messages_needed):
        logger.info(
            "Rotation test message",
            sequence=i,
            data=large_message,
            message_size=len(large_message)
        )
        await asyncio.sleep(0.01)  # Small delay to allow processing
    
    logger.info("Rotation test completed", messages_sent=messages_needed)


async def interactive_logging_demo():
    """Main interactive demo that waits for user input while logging."""
    print("=" * 70)
    print("Async Logging Test - Interactive Mode")
    print("=" * 70)
    print("\nThis demo shows async logging working while waiting for user input.")
    print("Logs are written in the background without blocking the event loop.\n")
    
    # Initialize async logger
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        logger.info("Test session started", mode="interactive")
        
        # Start background logging tasks
        print("Starting 3 background logging tasks...")
        tasks = [
            asyncio.create_task(background_logging_task(logger, i, duration=30.0))
            for i in range(3)
        ]
        
        logger.info("Background tasks started", task_count=3)
        
        # Start event loop monitor
        monitor_task = asyncio.create_task(event_loop_monitor(duration=30.0))
        
        print("\nBackground tasks are running and logging messages.")
        print("Event loop monitor is active - checking for blocking operations.")
        print("You can now interact with the program - logging continues in the background!\n")
        
        try:
            while True:
                print("\n" + "-" * 70)
                print("Options:")
                print("  1. Send a custom log message")
                print("  2. Trigger burst logging (100 messages)")
                print("  3. Test log rotation")
                print("  4. Show statistics")
                print("  5. Exit and flush logs")
                print("-" * 70)
                
                # Use aioconsole for non-blocking async input
                user_input = await ainput("\nEnter your choice (1-5): ")
                
                choice = user_input.strip()
                
                if choice == "1":
                    message = await ainput("Enter your log message: ")
                    logger.info(
                        "User log message",
                        message=message,
                        timestamp=time.time()
                    )
                    print(f"✓ Logged: {message}")
                
                elif choice == "2":
                    print("Triggering burst logging (100 messages)...")
                    await burst_logging(logger, burst_size=100)
                    print("✓ Burst logging completed")
                
                elif choice == "3":
                    print("Testing log rotation...")
                    await test_rotation(logger, target_size=1024)
                    print("✓ Rotation test completed")
                
                elif choice == "4":
                    # Check task status
                    completed = sum(1 for t in tasks if t.done())
                    running = len(tasks) - completed
                    logger.info(
                        "Statistics requested",
                        background_tasks_running=running,
                        background_tasks_completed=completed,
                        total_tasks=len(tasks)
                    )
                    print(f"\nBackground Tasks: {running} running, {completed} completed")
                    print("Check log files for detailed statistics.")
                
                elif choice == "5":
                    logger.info("User requested shutdown", timestamp=time.time())
                    print("\nShutting down...")
                    print("Waiting for background tasks to complete...")
                    
                    # Cancel monitor and background tasks
                    monitor_task.cancel()
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    
                    # Wait for tasks to finish (with timeout)
                    try:
                        await asyncio.wait_for(
                            asyncio.gather(*tasks, monitor_task, return_exceptions=True),
                            timeout=5.0
                        )
                    except asyncio.TimeoutError:
                        print("Some tasks didn't complete in time, proceeding with shutdown...")
                    except Exception:
                        pass  # Monitor task may be cancelled
                    
                    logger.info("Test session ended", mode="interactive")
                    print("✓ All logs flushed. Check the log files!")
                    break
                
                else:
                    print(f"Invalid choice: {choice}")
                    logger.warning("Invalid user choice", choice=choice)
        
        except KeyboardInterrupt:
            print("\n\nInterrupted by user (Ctrl+C)")
            logger.warning("Test interrupted by user", signal="SIGINT")
            
            # Cancel monitor and background tasks
            monitor_task.cancel()
            for task in tasks:
                if not task.done():
                    task.cancel()
            
            # Wait briefly for cleanup
            try:
                await asyncio.wait_for(
                    asyncio.gather(*tasks, monitor_task, return_exceptions=True),
                    timeout=2.0
                )
            except (asyncio.TimeoutError, Exception):
                pass
            
            logger.info("Test session ended", mode="interrupted")


async def performance_test():
    """Performance test that measures logging throughput."""
    print("\n" + "=" * 70)
    print("Performance Test")
    print("=" * 70)
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        test_sizes = [100, 500, 1000, 5000]
        
        for size in test_sizes:
            print(f"\nTesting with {size} messages...")
            start_time = time.time()
            
            # Send messages as fast as possible
            for i in range(size):
                logger.info(
                    "Performance test message",
                    sequence=i,
                    test_size=size
                )
            
            # Wait a bit for queue to process
            await asyncio.sleep(1.0)
            
            elapsed = time.time() - start_time
            throughput = size / elapsed if elapsed > 0 else 0
            
            logger.info(
                "Performance test completed",
                test_size=size,
                elapsed_seconds=elapsed,
                messages_per_second=throughput
            )
            
            print(f"  Elapsed: {elapsed:.2f}s")
            print(f"  Throughput: {throughput:.0f} messages/sec")


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "performance":
            asyncio.run(performance_test())
        elif mode == "interactive":
            asyncio.run(interactive_logging_demo())
        else:
            print(f"Unknown mode: {mode}")
            print("Usage: python test_async_logging.py [interactive|performance]")
    else:
        # Default to interactive mode
        asyncio.run(interactive_logging_demo())


if __name__ == "__main__":
    main()

